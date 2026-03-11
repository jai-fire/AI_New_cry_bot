import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta
import pytz

from backend.shared.utils import setup_logging, get_config, get_utc_now, TIME_FRAMES
from backend.shared.db_manager import DBManager
from backend.shared.binance_client import BinanceClientWrapper
from backend.data_service.coin_scanner import CoinScanner
from backend.data_service.market_data_collector import MarketDataCollector
from backend.data_service.feature_engineer import FeatureEngineer

logger = setup_logging('data_service_main.py')
config = get_config()

class DataService:
    def __init__(self):
        self.db_manager = DBManager()
        self.binance_client = BinanceClientWrapper()
        self.coin_scanner = CoinScanner(self.binance_client, self.db_manager)
        self.market_data_collector = MarketDataCollector(self.binance_client, self.db_manager)
        self.feature_engineer = FeatureEngineer(self.db_manager) # FeatureEngineer now uses BinanceClientWrapper for balance_ratio
        self.scheduler = AsyncIOScheduler(timezone=config['TIMEZONE'])
        self.active_symbols = set() # Symbols for which we are actively collecting data

    async def _update_active_symbols(self):
        logger.info("Updating active trading symbols...")
        new_symbols = await self.coin_scanner.scan_and_store_pairs()
        if new_symbols:
            # Add any new symbols to the active set
            added_symbols = set()
            for symbol in new_symbols:
                if symbol not in self.active_symbols:
                    logger.info(f"New active symbol detected: {symbol}. Initializing data collection.")
                    # For each new symbol, start historical data collection for all intervals
                    for interval in TIME_FRAMES:
                        await self.market_data_collector.fetch_and_store_historical_klines(symbol, interval, lookback_days=7)
                        # Also add it to the live stream if desired for real-time features
                        # await self.market_data_collector.start_kline_websocket(symbol, interval)
                    added_symbols.add(symbol)
            self.active_symbols.update(added_symbols) # Update the set

            # Remove symbols that are no longer active
            removed_symbols = self.active_symbols - set(new_symbols)
            for symbol in removed_symbols:
                logger.info(f"Symbol {symbol} is no longer active. Removing from active symbols list.")
                self.active_symbols.remove(symbol)
        else:
            logger.warning("No active USDT pairs found from Binance. Retaining current active symbols if any.")

    async def _collect_and_process_recent_data(self):
        logger.info(f"Collecting and processing recent data for {len(self.active_symbols)} symbols...")
        if not self.active_symbols:
            await self._update_active_symbols() # Ensure symbols are populated
            if not self.active_symbols: return # If still no symbols, nothing to do

        tasks = []
        for symbol in list(self.active_symbols):
            for interval in TIME_FRAMES: # Process for all defined timeframes
                # Collect recent klines for each symbol-interval
                tasks.append(self.market_data_collector.fetch_and_store_recent_klines(symbol, interval, limit=100)) # Fetch enough for features
        
        await asyncio.gather(*tasks)

        # After collecting data, re-fetch from DB and engineer features
        feature_tasks = []
        for symbol in list(self.active_symbols):
            for interval in TIME_FRAMES:
                feature_tasks.append(self.feature_engineer.compute_and_store_features(symbol, interval, lookback_minutes=config['DATA_COLLECTION_INTERVAL_MINUTES']*2)) # Pass more lookback for feature calc
        await asyncio.gather(*feature_tasks)
        logger.info("Finished collecting and processing recent data.")

    async def start(self):
        logger.info("Data Service starting...")
        await self.binance_client.initialize()
        await self.db_manager._init_pool() # Ensure pool is initialized

        # Initial data load and symbol scan
        await self._update_active_symbols()
        await self._collect_and_process_recent_data()

        # Schedule periodic tasks
        self.scheduler.add_job(
            self._update_active_symbols,
            'interval',
            minutes=config['COIN_SCANNER_INTERVAL_MINUTES'],
            next_run_time=get_utc_now() + timedelta(minutes=config['COIN_SCANNER_INTERVAL_MINUTES'])
        )
        self.scheduler.add_job(
            self._collect_and_process_recent_data,
            'interval',
            minutes=config['DATA_COLLECTION_INTERVAL_MINUTES'],
            next_run_time=get_utc_now() + timedelta(minutes=config['DATA_COLLECTION_INTERVAL_MINUTES'])
        )

        self.scheduler.start()
        logger.info("Data Service started with scheduled tasks.")

        try:
            # Keep the main thread alive to allow scheduler to run
            while True:
                await asyncio.sleep(3600) # Sleep for an hour, or indefinitely
        except (asyncio.CancelledError, KeyboardInterrupt):
            logger.info("Data Service stopping...")
            self.scheduler.shutdown()
            await self.binance_client.close()
            await self.db_manager.close_pool()

async def main():
    data_service = DataService()
    await data_service.start()

if __name__ == "__main__":
    asyncio.run(main())
