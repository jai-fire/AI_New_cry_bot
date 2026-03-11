import asyncio
import pandas as pd
import numpy as np
import ta
from datetime import datetime, timedelta
from typing import List, Dict, Optional

from backend.shared.utils import setup_logging, get_config, get_utc_now
from backend.shared.db_manager import DBManager
from backend.shared.models import FeatureData
from backend.shared.binance_client import BinanceClientWrapper

logger = setup_logging('feature_engineer.py')
config = get_config()

class FeatureEngineer:
    def __init__(self, db_manager: DBManager):
        self.db_manager = db_manager
        self.binance_client = BinanceClientWrapper() # Use directly for balance

    async def _get_total_usd_equity(self) -> float:
        balances = await self.binance_client.get_account_balance()
        total_usdt_value = 0.0
        if not balances: return 0.0

        for balance in balances:
            asset = balance['asset']
            free = float(balance['free'])
            locked = float(balance['locked'])
            total = free + locked

            if total > 0:
                if asset == 'USDT':
                    total_usdt_value += total
                else:
                    symbol = f"{asset}USDT"
                    price = await self.binance_client.get_current_price(symbol)
                    if price:
                        total_usdt_value += total * price
                    else:
                        logger.warning(f"Could not get price for {symbol} to calculate total equity for balance ratio.")
        return total_usdt_value

    async def _get_data_for_features(self, symbol: str, interval: str) -> pd.DataFrame:
        # Lookback more aggressively for features that need long history (e.g., EMA200)
        # A '1m' interval might need 200 minutes for EMA200, which is 3.3 hours.
        # A '1h' interval might need 200 hours, which is ~8 days.
        # Max needed lookback is often 200 periods for EMA200.
        # Ensure `interval_in_minutes` is correctly inferred or defined
        interval_map = {
            '1m': 1, '5m': 5, '15m': 15, '30m': 30, '1h': 60, '2h': 120,
            '4h': 240, '6h': 360, '8h': 480, '12h': 720, '1d': 1440
        }
        interval_in_minutes = interval_map.get(interval, 60) # Default to 60 mins if unknown
        
        # Need enough data for 200-period indicators. Fetch 250 periods as a buffer.
        required_periods = 250
        required_lookback_time = timedelta(minutes=required_periods * interval_in_minutes)

        end_time = get_utc_now()
        start_time = end_time - required_lookback_time
        
        raw_data = await self.db_manager.get_market_data(symbol, interval, start_time, end_time)
        if not raw_data:
            logger.warning(f"No market data found for {symbol}-{interval} in the last {required_lookback_time} for feature engineering.")
            return pd.DataFrame()

        df = pd.DataFrame(raw_data)
        df['open_time'] = pd.to_datetime(df['open_time'], utc=True)
        df = df.set_index('open_time').sort_index()
        df['close'] = pd.to_numeric(df['close'])
        df['high'] = pd.to_numeric(df['high'])
        df['low'] = pd.to_numeric(df['low'])
        df['open'] = pd.to_numeric(df['open'])
        df['volume'] = pd.to_numeric(df['volume'])
        df['quote_asset_volume'] = pd.to_numeric(df['quote_asset_volume'])
        df['taker_buy_base_asset_volume'] = pd.to_numeric(df['taker_buy_base_asset_volume'])
        df['taker_buy_quote_asset_volume'] = pd.to_numeric(df['taker_buy_quote_asset_volume'])

        return df

    def _compute_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        # RSI
        df['rsi'] = ta.momentum.RSIIndicator(df['close'], window=14).rsi()

        # MACD
        macd = ta.trend.MACD(df['close'])
        df['macdh'] = macd.macd_diff()
        df['macds'] = macd.macd_signal()
        df['macdi'] = macd.macd()

        # EMA
        df['ema20'] = ta.trend.EMAIndicator(df['close'], window=20).ema_indicator()
        df['ema50'] = ta.trend.EMAIndicator(df['close'], window=50).ema_indicator()
        df['ema200'] = ta.trend.EMAIndicator(df['close'], window=200).ema_indicator()

        # Bollinger Bands
        bb = ta.volatility.BollingerBands(df['close'])
        df['bb_high'] = bb.bollinger_hband()
        df['bb_low'] = bb.bollinger_lband()
        df['bb_mid'] = bb.bollinger_mavg()

        # ATR
        df['atr'] = ta.volatility.AverageTrueRange(df['high'], df['low'], df['close'], window=14).average_true_range()

        # VWAP (Volume Weighted Average Price) - requires resampling for '1d' or larger intervals or specific logic
        # This cumulative VWAP is over the entire fetched DataFrame.
        # For a true periodic VWAP (e.g., daily VWAP), it would require resetting the cumsum at the start of each period.
        # For intraday charts, this rolling calculation is an acceptable approximation.
        df['vwap'] = (df['volume'] * (df['high'] + df['low'] + df['close']) / 3).cumsum() / df['volume'].cumsum()
        df['vwap'] = df['vwap'].fillna(method='ffill') # Fill initial NaNs for VWAP

        return df

    def _compute_volatility_features(self, df: pd.DataFrame) -> pd.DataFrame:
        # Rolling Volatility (e.g., 20-period standard deviation of log returns)
        df['log_return'] = np.log(df['close'] / df['close'].shift(1))
        df['rolling_volatility'] = df['log_return'].rolling(window=20).std()
        df = df.drop(columns=['log_return'])

        # Momentum (e.g., 10-period price change)
        df['momentum'] = df['close'].diff(periods=10)

        # Volume Spikes (e.g., current volume significantly higher than rolling average)
        df['rolling_avg_volume'] = df['volume'].rolling(window=20).mean()
        df['volume_spike_indicator'] = (df['volume'] > df['rolling_avg_volume'] * 1.5).astype(int) # 50% higher than avg

        return df

    def _compute_market_structure_features(self, df: pd.DataFrame) -> pd.DataFrame:
        # Order book imbalance, bid/ask spread, liquidity depth are typically derived from live order book data,
        # not just OHLCV. The current implementation uses proxies based on OHLCV and trade volumes.
        # For production-grade accuracy, a dedicated order book snapshot/stream collector is needed.

        # Proxy for order book imbalance (based on taker buy/sell volume from klines)
        # Note: 'taker_buy_quote_asset_volume' is for 'buy' trades, total quote volume is total trade value.
        # So (quote_asset_volume - taker_buy_quote_asset_volume) is taker sell quote asset volume.
        df['order_book_imbalance'] = (df['taker_buy_quote_asset_volume'] - (df['quote_asset_volume'] - df['taker_buy_quote_asset_volume']))
        df['order_book_imbalance'] = df['order_book_imbalance'] / df['quote_asset_volume'].replace(0, np.nan)
        df['order_book_imbalance'] = df['order_book_imbalance'].fillna(0)

        # Proxy for Bid/Ask spread (using High-Low as an approximation of range, not actual spread)
        df['bid_ask_spread'] = (df['high'] - df['low']) / df['close'].replace(0, np.nan)
        df['bid_ask_spread'] = df['bid_ask_spread'].rolling(window=5).mean().fillna(0)

        # Proxy for Liquidity depth (using volume relative to price range, very rough)
        # Higher volume, tighter spread (low bid_ask_spread) implies deeper liquidity
        # Ensure no division by zero or infinites
        df['liquidity_depth'] = df['volume'] / (df['bid_ask_spread'] * df['close']).replace(0, np.nan).fillna(1e-9) # Avoid division by zero
        df['liquidity_depth'] = df['liquidity_depth'].replace([np.inf, -np.inf], np.nan).fillna(0)

        return df

    async def compute_and_store_features(self, symbol: str, interval: str):
        logger.info(f"Computing features for {symbol}-{interval}...")
        df = await self._get_data_for_features(symbol, interval) # Uses required_periods internally
        
        # Minimum 200 data points (for EMA200) required to compute all features without NaNs at start.
        if df.empty or len(df) < 200:
            logger.warning(f"Insufficient data for {symbol}-{interval} to compute all features. Requires at least 200 data points. Found {len(df)}.")
            return

        df = self._compute_technical_indicators(df)
        df = self._compute_volatility_features(df)
        df = self._compute_market_structure_features(df)

        # Add current portfolio balance ratio as a feature
        total_equity = await self._get_total_usd_equity()
        initial_capital = float(config.get('INITIAL_TRADING_CAPITAL', 1000.0)) # Get from config or dedicated portfolio manager
        balance_ratio = total_equity / initial_capital if initial_capital > 0 else 1.0
        df['balance_ratio'] = balance_ratio

        # Drop rows with NaN values created by rolling window calculations at the start
        df = df.dropna()
        
        if df.empty:
            logger.warning(f"No valid features could be computed for {symbol}-{interval} after dropping NaNs.")
            return

        # Get the latest timestamp of features already stored to only insert newer ones
        latest_db_feature_timestamp = await self.db_manager.get_latest_feature_timestamp(symbol, interval)

        feature_data_list: List[FeatureData] = []
        for index, row in df.iterrows():
            timestamp = index.to_pydatetime()
            # Only insert data newer than what's already in DB, considering updates handled by ON CONFLICT
            if latest_db_feature_timestamp and timestamp <= latest_db_feature_timestamp:
                # This means we might be updating existing entries or just skipping old ones.
                # bulk_insert_features handles ON CONFLICT for updates, so no strict need to filter here.
                pass # Let the bulk_insert handle it to allow for updates to existing rows
            
            feature_data_list.append(FeatureData(
                symbol=symbol,
                interval=interval,
                timestamp=timestamp,
                rsi=row.get('rsi'),
                macdh=row.get('macdh'),
                macds=row.get('macds'),
                macdi=row.get('macdi'),
                ema20=row.get('ema20'),
                ema50=row.get('ema50'),
                ema200=row.get('ema200'),
                bb_high=row.get('bb_high'),
                bb_low=row.get('bb_low'),
                bb_mid=row.get('bb_mid'),
                atr=row.get('atr'),
                vwap=row.get('vwap'),
                rolling_volatility=row.get('rolling_volatility'),
                momentum=row.get('momentum'),
                volume_spike_indicator=row.get('volume_spike_indicator'),
                order_book_imbalance=row.get('order_book_imbalance'),
                bid_ask_spread=row.get('bid_ask_spread'),
                liquidity_depth=row.get('liquidity_depth'),
                balance_ratio=row.get('balance_ratio')
            ))
        
        if feature_data_list:
            await self.db_manager.bulk_insert_features(feature_data_list)
            logger.info(f"Stored {len(feature_data_list)} new/updated features for {symbol}-{interval}.")
        else:
            logger.info(f"No new features to store for {symbol}-{interval}.")
