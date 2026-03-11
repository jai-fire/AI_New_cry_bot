import asyncio
from datetime import datetime, timedelta
import pandas as pd
import pytz

from backend.shared.utils import setup_logging, to_utc_datetime
from backend.shared.db_manager import DBManager
from backend.shared.binance_client import BinanceClientWrapper
from backend.shared.models import MarketData

logger = setup_logging('market_data_collector.py')

class MarketDataCollector:
    def __init__(self, binance_client: BinanceClientWrapper, db_manager: DBManager):
        self.binance_client = binance_client
        self.db_manager = db_manager
        self.kline_sockets = {}

    async def fetch_and_store_historical_klines(self, symbol: str, interval: str, lookback_days: int = 365):
        logger.info(f"Fetching historical {interval} klines for {symbol}...")
        
        # Determine the latest data point we already have in the DB
        latest_db_timestamp = await self.db_manager.get_latest_market_data_timestamp(symbol, interval)
        
        start_time_str = None
        if latest_db_timestamp:
            # Fetch data from the latest known point onwards, plus a buffer
            start_time = latest_db_timestamp - timedelta(minutes=5) # Overlap a bit to ensure no gaps/updates
            start_time_str = f"{start_time.strftime('%Y-%m-%d %H:%M:%S')} UTC"
        else:
            # If no data, fetch from a specified lookback period
            start_time = datetime.now(pytz.utc) - timedelta(days=lookback_days)
            start_time_str = f"{start_time.strftime('%Y-%m-%d %H:%M:%S')} UTC"
            
        klines = await self.binance_client.get_historical_klines(symbol, interval, start_time_str)
        
        if klines:
            # Filter out already existing (or older than latest_db_timestamp) data if performing update
            if latest_db_timestamp:
                klines = [k for k in klines if k.open_time > latest_db_timestamp]
            if klines:
                await self.db_manager.bulk_insert_market_data(klines)
                logger.info(f"Stored {len(klines)} new historical {interval} klines for {symbol}.")
            else:
                logger.info(f"No new historical {interval} klines to store for {symbol}.")
        else:
            logger.warning(f"No historical {interval} klines fetched for {symbol}.")

    async def fetch_and_store_recent_klines(self, symbol: str, interval: str, limit: int = 500):
        logger.debug(f"Fetching recent {interval} klines for {symbol} (limit: {limit})...")
        klines = await self.binance_client.get_recent_klines(symbol, interval, limit)
        if klines:
            await self.db_manager.bulk_insert_market_data(klines) # bulk_insert handles conflicts
            logger.debug(f"Stored {len(klines)} recent {interval} klines for {symbol}.")
        else:
            logger.warning(f"No recent {interval} klines fetched for {symbol}.")

    async def _process_kline_message(self, msg):
        # Example msg format: {'e': 'kline', 'E': 1678886400000, 's': 'BTCUSDT', 'k': {'t': 1678886400000, ...}}
        if msg['e'] == 'kline' and msg['k']['x']:
            k = msg['k']
            kline = MarketData(
                symbol=msg['s'],
                interval=k['i'],
                open_time=to_utc_datetime(k['t']),
                open=float(k['o']),
                high=float(k['h']),
                low=float(k['l']),
                close=float(k['c']),
                volume=float(k['v']),
                close_time=to_utc_datetime(k['T']),
                quote_asset_volume=float(k['q']),
                number_of_trades=int(k['n']),
                taker_buy_base_asset_volume=float(k['V']),
                taker_buy_quote_asset_volume=float(k['Q'])
            )
            await self.db_manager.insert_market_data(kline) # insert_market_data handles upsert
            logger.debug(f"Live kline received and stored for {kline.symbol} {kline.interval} at {kline.open_time}")

    async def start_kline_websocket(self, symbol: str, interval: str):
        key = f"{symbol}_{interval}"
        if key not in self.kline_sockets:
            logger.info(f"Starting kline websocket for {symbol} {interval}")
            socket_key = await self.binance_client.start_kline_websocket(symbol, interval, self._process_kline_message)
            self.kline_sockets[key] = socket_key

    async def stop_all_kline_websockets(self):
        for key, socket_key in self.kline_sockets.items():
            await self.binance_client.stop_socket(socket_key)
            logger.info(f"Stopped kline websocket for {key}")
        self.kline_sockets.clear()
