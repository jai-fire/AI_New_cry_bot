import asyncpg
from typing import List, Dict, Any, Optional
from datetime import datetime
import asyncio
import json

from backend.shared.utils import setup_logging, get_config, format_datetime_for_db, to_jsonb, from_jsonb
from backend.shared.models import (
    MarketData, FeatureData, ModelPrediction, ModelWeight,
    Trade, PortfolioHistory, OpenPosition, SystemLog
)

logger = setup_logging('db_manager.py')
config = get_config()

class DBManager:
    _instance = None
    _pool = None
    _pool_lock = asyncio.Lock()

    async def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            async with cls._pool_lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    await cls._instance._init_pool()
        return cls._instance

    async def _init_pool(self):
        if self._pool is None:
            try:
                self._pool = await asyncpg.create_pool(
                    user=config["POSTGRES_USER"],
                    password=config["POSTGRES_PASSWORD"],
                    database=config["POSTGRES_DB"],
                    host=config["DB_HOST"],
                    port=config["DB_PORT"],
                    min_size=5,
                    max_size=20,
                    timeout=30,
                    statement_cache_size=100,
                    command_timeout=60 # seconds
                )
                logger.info(f"Database connection pool created for {config['DB_HOST']}:{config['DB_PORT']}/{config['POSTGRES_DB']}")
            except Exception as e:
                logger.critical(f"Failed to create database connection pool: {e}")
                raise

    async def close_pool(self):
        if self._pool:
            logger.info("Closing database connection pool...")
            await self._pool.close()
            self._pool = None
            DBManager._instance = None

    async def _execute(self, query: str, *args, fetch: bool = False, fetchrow: bool = False):
        async with self._pool.acquire() as conn:
            async with conn.transaction():
                try:
                    if fetchrow:
                        return await conn.fetchrow(query, *args)
                    elif fetch:
                        return await conn.fetch(query, *args)
                    else:
                        await conn.execute(query, *args)
                except Exception as e:
                    logger.error(f"DB query failed: {query} args: {args} - Error: {e}")
                    raise

    async def insert_market_data(self, data: MarketData):
        query = """
            INSERT INTO market_data (
                symbol, interval, open_time, open, high, low, close, volume, close_time,
                quote_asset_volume, number_of_trades, taker_buy_base_asset_volume, taker_buy_quote_asset_volume
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
            ON CONFLICT (symbol, interval, open_time) DO UPDATE SET
                open = EXCLUDED.open, high = EXCLUDED.high, low = EXCLUDED.low, close = EXCLUDED.close,
                volume = EXCLUDED.volume, close_time = EXCLUDED.close_time,
                quote_asset_volume = EXCLUDED.quote_asset_volume,
                number_of_trades = EXCLUDED.number_of_trades,
                taker_buy_base_asset_volume = EXCLUDED.taker_buy_base_asset_volume,
                taker_buy_quote_asset_volume = EXCLUDED.taker_buy_quote_asset_volume
        """
        await self._execute(query,
            data.symbol, data.interval, format_datetime_for_db(data.open_time), data.open, data.high, data.low, data.close,
            data.volume, format_datetime_for_db(data.close_time), data.quote_asset_volume, data.number_of_trades,
            data.taker_buy_base_asset_volume, data.taker_buy_quote_asset_volume
        )

    async def bulk_insert_market_data(self, data_list: List[MarketData]):
        if not data_list: return
        # Using executemany for UPSERT, which is safer than COPY for handling conflicts.
        query = """
            INSERT INTO market_data (
                symbol, interval, open_time, open, high, low, close, volume, close_time,
                quote_asset_volume, number_of_trades, taker_buy_base_asset_volume, taker_buy_quote_asset_volume
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
            ON CONFLICT (symbol, interval, open_time) DO UPDATE SET
                open = EXCLUDED.open, high = EXCLUDED.high, low = EXCLUDED.low, close = EXCLUDED.close,
                volume = EXCLUDED.volume, close_time = EXCLUDED.close_time,
                quote_asset_volume = EXCLUDED.quote_asset_volume,
                number_of_trades = EXCLUDED.number_of_trades,
                taker_buy_base_asset_volume = EXCLUDED.taker_buy_base_asset_volume,
                taker_buy_quote_asset_volume = EXCLUDED.taker_buy_quote_asset_volume
        """
        records = [
            (
                d.symbol, d.interval, format_datetime_for_db(d.open_time), d.open, d.high, d.low, d.close, d.volume, format_datetime_for_db(d.close_time),
                d.quote_asset_volume, d.number_of_trades, d.taker_buy_base_asset_volume, d.taker_buy_quote_asset_volume
            ) for d in data_list
        ]
        try:
            async with self._pool.acquire() as conn:
                await conn.executemany(query, records)
            logger.info(f"Bulk inserted/updated {len(data_list)} market data entries.")
        except Exception as e:
            logger.error(f"Error during bulk market data insert: {e}")
            raise

    async def get_market_data(self, symbol: str, interval: str, start_time: datetime, end_time: Optional[datetime] = None) -> List[Dict]:
        query = """
            SELECT * FROM market_data
            WHERE symbol = $1 AND interval = $2 AND open_time >= $3
            AND ($4 IS NULL OR open_time <= $4)
            ORDER BY open_time ASC
        """
        rows = await self._execute(query, symbol, interval, format_datetime_for_db(start_time), format_datetime_for_db(end_time), fetch=True)
        return [dict(row) for row in rows]

    async def get_latest_market_data_timestamp(self, symbol: str, interval: str) -> Optional[datetime]:
        query = "SELECT MAX(open_time) FROM market_data WHERE symbol = $1 AND interval = $2"
        result = await self._execute(query, symbol, interval, fetchrow=True)
        return result[0] if result and result[0] else None

    async def insert_features(self, data: FeatureData):
        query = """
            INSERT INTO features (
                symbol, interval, timestamp, rsi, macdh, macds, macdi, ema20, ema50, ema200,
                bb_high, bb_low, bb_mid, atr, vwap, rolling_volatility, momentum, volume_spike_indicator,
                order_book_imbalance, bid_ask_spread, liquidity_depth, balance_ratio
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20, $21, $22
            ) ON CONFLICT (symbol, interval, timestamp) DO UPDATE SET
                rsi = EXCLUDED.rsi, macdh = EXCLUDED.macdh, macds = EXCLUDED.macds, macdi = EXCLUDED.macdi,
                ema20 = EXCLUDED.ema20, ema50 = EXCLUDED.ema50, ema200 = EXCLUDED.ema200,
                bb_high = EXCLUDED.bb_high, bb_low = EXCLUDED.bb_low, bb_mid = EXCLUDED.bb_mid,
                atr = EXCLUDED.atr, vwap = EXCLUDED.vwap, rolling_volatility = EXCLUDED.rolling_volatility,
                momentum = EXCLUDED.momentum, volume_spike_indicator = EXCLUDED.volume_spike_indicator,
                order_book_imbalance = EXCLUDED.order_book_imbalance,
                bid_ask_spread = EXCLUDED.bid_ask_spread, liquidity_depth = EXCLUDED.liquidity_depth,
                balance_ratio = EXCLUDED.balance_ratio
        """
        await self._execute(query,
            data.symbol, data.interval, format_datetime_for_db(data.timestamp), data.rsi, data.macdh, data.macds, data.macdi,
            data.ema20, data.ema50, data.ema200, data.bb_high, data.bb_low, data.bb_mid, data.atr, data.vwap,
            data.rolling_volatility, data.momentum, data.volume_spike_indicator, data.order_book_imbalance,
            data.bid_ask_spread, data.liquidity_depth, data.balance_ratio
        )

    async def bulk_insert_features(self, data_list: List[FeatureData]):
        if not data_list: return
        query = """
            INSERT INTO features (
                symbol, interval, timestamp, rsi, macdh, macds, macdi, ema20, ema50, ema200,
                bb_high, bb_low, bb_mid, atr, vwap, rolling_volatility, momentum, volume_spike_indicator,
                order_book_imbalance, bid_ask_spread, liquidity_depth, balance_ratio
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20, $21, $22
            ) ON CONFLICT (symbol, interval, timestamp) DO UPDATE SET
                rsi = EXCLUDED.rsi, macdh = EXCLUDED.macdh, macds = EXCLUDED.macds, macdi = EXCLUDED.macdi,
                ema20 = EXCLUDED.ema20, ema50 = EXCLUDED.ema50, ema200 = EXCLUDED.ema200,
                bb_high = EXCLUDED.bb_high, bb_low = EXCLUDED.bb_low, bb_mid = EXCLUDED.bb_mid,
                atr = EXCLUDED.atr, vwap = EXCLUDED.vwap, rolling_volatility = EXCLUDED.rolling_volatility,
                momentum = EXCLUDED.momentum, volume_spike_indicator = EXCLUDED.volume_spike_indicator,
                order_book_imbalance = EXCLUDED.order_book_imbalance,
                bid_ask_spread = EXCLUDED.bid_ask_spread, liquidity_depth = EXCLUDED.liquidity_depth,
                balance_ratio = EXCLUDED.balance_ratio
        """
        records = [
            (d.symbol, d.interval, format_datetime_for_db(d.timestamp), d.rsi, d.macdh, d.macds, d.macdi,
             d.ema20, d.ema50, d.ema200, d.bb_high, d.bb_low, d.bb_mid, d.atr, d.vwap,
             d.rolling_volatility, d.momentum, d.volume_spike_indicator, d.order_book_imbalance,
             d.bid_ask_spread, d.liquidity_depth, d.balance_ratio) for d in data_list
        ]
        try:
            async with self._pool.acquire() as conn:
                await conn.executemany(query, records)
            logger.info(f"Bulk inserted/updated {len(data_list)} feature entries.")
        except Exception as e:
            logger.error(f"Error during bulk feature insert: {e}")
            raise

    async def get_features(self, symbol: str, interval: str, start_time: datetime, end_time: Optional[datetime] = None) -> List[Dict]:
        query = """
            SELECT *
            FROM features
            WHERE symbol = $1 AND interval = $2 AND timestamp >= $3
            AND ($4 IS NULL OR timestamp <= $4)
            ORDER BY timestamp ASC
        """
        rows = await self._execute(query, symbol, interval, format_datetime_for_db(start_time), format_datetime_for_db(end_time), fetch=True)
        return [dict(row) for row in rows]

    async def get_latest_feature_timestamp(self, symbol: str, interval: str) -> Optional[datetime]:
        query = "SELECT MAX(timestamp) FROM features WHERE symbol = $1 AND interval = $2"
        result = await self._execute(query, symbol, interval, fetchrow=True)
        return result[0] if result and result[0] else None

    async def insert_model_prediction(self, data: ModelPrediction):
        query = """
            INSERT INTO model_predictions (
                symbol, interval, timestamp, model_name, probability_up, probability_down, expected_return, signal, anomaly_score
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            ON CONFLICT (symbol, interval, timestamp, model_name) DO UPDATE SET
                probability_up = EXCLUDED.probability_up,
                probability_down = EXCLUDED.probability_down,
                expected_return = EXCLUDED.expected_return,
                signal = EXCLUDED.signal,
                anomaly_score = EXCLUDED.anomaly_score
        """
        await self._execute(query,
            data.symbol, data.interval, format_datetime_for_db(data.timestamp), data.model_name,
            data.probability_up, data.probability_down, data.expected_return, data.signal, data.anomaly_score
        )

    async def bulk_insert_model_predictions(self, data_list: List[ModelPrediction]):
        if not data_list: return
        query = """
            INSERT INTO model_predictions (
                symbol, interval, timestamp, model_name, probability_up, probability_down, expected_return, signal, anomaly_score
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            ON CONFLICT (symbol, interval, timestamp, model_name) DO UPDATE SET
                probability_up = EXCLUDED.probability_up,
                probability_down = EXCLUDED.probability_down,
                expected_return = EXCLUDED.expected_return,
                signal = EXCLUDED.signal,
                anomaly_score = EXCLUDED.anomaly_score
        """
        records = [
            (d.symbol, d.interval, format_datetime_for_db(d.timestamp), d.model_name,
             d.probability_up, d.probability_down, d.expected_return, d.signal, d.anomaly_score) for d in data_list
        ]
        try:
            async with self._pool.acquire() as conn:
                await conn.executemany(query, records)
            logger.info(f"Bulk inserted/updated {len(data_list)} model predictions.")
        except Exception as e:
            logger.error(f"Error during bulk model prediction insert: {e}")
            raise

    async def get_model_predictions(self, symbol: str, interval: str, start_time: datetime, end_time: Optional[datetime] = None) -> List[Dict]:
        query = """
            SELECT * FROM model_predictions
            WHERE symbol = $1 AND interval = $2 AND timestamp >= $3
            AND ($4 IS NULL OR timestamp <= $4)
            ORDER BY timestamp DESC
        """
        rows = await self._execute(query, symbol, interval, format_datetime_for_db(start_time), format_datetime_for_db(end_time), fetch=True)
        return [dict(row) for row in rows]

    async def get_latest_predictions_for_symbol(self, symbol: str, interval: str) -> List[Dict]:
        query = """
            SELECT DISTINCT ON (model_name) *
            FROM model_predictions
            WHERE symbol = $1 AND interval = $2
            ORDER BY model_name, timestamp DESC
        """
        rows = await self._execute(query, symbol, interval, fetch=True)
        return [dict(row) for row in rows]

    async def upsert_model_weight(self, data: ModelWeight):
        query = """
            INSERT INTO model_weights (model_name, weight, last_updated)
            VALUES ($1, $2, $3)
            ON CONFLICT (model_name) DO UPDATE SET
                weight = EXCLUDED.weight,
                last_updated = EXCLUDED.last_updated
        """
        await self._execute(query, data.model_name, data.weight, format_datetime_for_db(data.last_updated))

    async def get_model_weights(self) -> List[Dict]:
        query = "SELECT model_name, weight FROM model_weights ORDER BY model_name"
        rows = await self._execute(query, fetch=True)
        return [dict(row) for row in rows]

    async def insert_trade(self, data: Trade):
        query = """
            INSERT INTO trades (
                trade_id, symbol, order_type, side, price, quantity, executed_price, executed_qty, commission,
                commission_asset, status, timestamp, update_time, signal_source, strategy_params, stop_loss_price, take_profit_price, pnl_usd
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18)
            ON CONFLICT (trade_id) DO UPDATE SET
                executed_price = EXCLUDED.executed_price, executed_qty = EXCLUDED.executed_qty,
                commission = EXCLUDED.commission, commission_asset = EXCLUDED.commission_asset,
                status = EXCLUDED.status, update_time = EXCLUDED.update_time,
                pnl_usd = EXCLUDED.pnl_usd
        """
        await self._execute(query,
            data.trade_id, data.symbol, data.order_type, data.side, data.price, data.quantity, data.executed_price,
            data.executed_qty, data.commission, data.commission_asset, data.status, format_datetime_for_db(data.timestamp),
            format_datetime_for_db(data.update_time), data.signal_source, to_jsonb(data.strategy_params),
            data.stop_loss_price, data.take_profit_price, data.pnl_usd
        )

    async def get_trades(self, symbol: Optional[str] = None, status: Optional[str] = None, limit: int = 100) -> List[Dict]:
        base_query = "SELECT * FROM trades WHERE 1=1"
        params = []
        if symbol:
            base_query += f" AND symbol = ${len(params) + 1}"
            params.append(symbol)
        if status:
            base_query += f" AND status = ${len(params) + 1}"
            params.append(status)
        base_query += f" ORDER BY timestamp DESC LIMIT ${len(params) + 1}"
        params.append(limit)
        rows = await self._execute(base_query, *params, fetch=True)
        return [dict(row) for row in rows]

    async def insert_portfolio_history(self, data: PortfolioHistory):
        query = """
            INSERT INTO portfolio_history (timestamp, asset, free_balance, locked_balance, usd_value, total_usd_equity)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (timestamp, asset) DO UPDATE SET
                free_balance = EXCLUDED.free_balance,
                locked_balance = EXCLUDED.locked_balance,
                usd_value = EXCLUDED.usd_value,
                total_usd_equity = EXCLUDED.total_usd_equity
        """
        await self._execute(query,
            format_datetime_for_db(data.timestamp), data.asset, data.free_balance,
            data.locked_balance, data.usd_value, data.total_usd_equity
        )

    async def get_portfolio_history(self, asset: Optional[str] = None, limit: int = 100) -> List[Dict]:
        base_query = "SELECT * FROM portfolio_history WHERE 1=1"
        params = []
        if asset:
            base_query += f" AND asset = ${len(params) + 1}"
            params.append(asset)
        base_query += f" ORDER BY timestamp DESC LIMIT ${len(params) + 1}"
        params.append(limit)
        rows = await self._execute(base_query, *params, fetch=True)
        return [dict(row) for row in rows]

    async def upsert_open_position(self, data: OpenPosition):
        query = """
            INSERT INTO open_positions (
                symbol, entry_price, quantity, side, current_price, unrealized_pnl, stop_loss_price, take_profit_price, timestamp, trade_ids
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            ON CONFLICT (symbol) DO UPDATE SET
                entry_price = EXCLUDED.entry_price,
                quantity = EXCLUDED.quantity,
                side = EXCLUDED.side,
                current_price = EXCLUDED.current_price,
                unrealized_pnl = EXCLUDED.unrealized_pnl,
                stop_loss_price = EXCLUDED.stop_loss_price,
                take_profit_price = EXCLUDED.take_profit_price,
                timestamp = EXCLUDED.timestamp,
                trade_ids = EXCLUDED.trade_ids
        """
        await self._execute(query,
            data.symbol, data.entry_price, data.quantity, data.side, data.current_price, data.unrealized_pnl,
            data.stop_loss_price, data.take_profit_price, format_datetime_for_db(data.timestamp), to_jsonb(data.trade_ids)
        )

    async def delete_open_position(self, symbol: str):
        query = "DELETE FROM open_positions WHERE symbol = $1"
        await self._execute(query, symbol)

    async def get_open_positions(self) -> List[Dict]:
        query = "SELECT * FROM open_positions ORDER BY timestamp DESC"
        rows = await self._execute(query, fetch=True)
        return [dict(row) for row in rows]

    async def get_open_position(self, symbol: str) -> Optional[Dict]:
        query = "SELECT * FROM open_positions WHERE symbol = $1"
        row = await self._execute(query, symbol, fetchrow=True)
        return dict(row) if row else None

    async def insert_system_log(self, log: SystemLog):
        query = """
            INSERT INTO system_logs (timestamp, service_name, level, message, details)
            VALUES ($1, $2, $3, $4, $5)
        """
        await self._execute(query,
            format_datetime_for_db(log.timestamp), log.service_name, log.level, log.message, to_jsonb(log.details)
        )

    async def get_system_logs(self, service_name: Optional[str] = None, level: Optional[str] = None, limit: int = 100) -> List[Dict]:
        base_query = "SELECT * FROM system_logs WHERE 1=1"
        params = []
        if service_name:
            base_query += f" AND service_name = ${len(params) + 1}"
            params.append(service_name)
        if level:
            base_query += f" AND level = ${len(params) + 1}"
            params.append(level)
        base_query += f" ORDER BY timestamp DESC LIMIT ${len(params) + 1}"
        params.append(limit)
        rows = await self._execute(base_query, *params, fetch=True)
        return [dict(row) for row in rows]
