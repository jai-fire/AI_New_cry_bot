import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta
import pytz
import os

from backend.shared.utils import setup_logging, get_config, get_utc_now, TIME_FRAMES
from backend.shared.db_manager import DBManager
from backend.model_service.train_pipeline import TrainingPipeline
from backend.model_service.model_manager import ModelManager
from backend.model_service.ensemble_predictor import EnsemblePredictor

logger = setup_logging('model_service_main.py')
config = get_config()

class ModelService:
    def __init__(self):
        self.db_manager = DBManager()
        self.model_manager = ModelManager(self.db_manager) # Pass db_manager for fetching features
        self.training_pipeline = TrainingPipeline(self.db_manager, self.model_manager)
        self.ensemble_predictor = EnsemblePredictor(self.db_manager)
        self.scheduler = AsyncIOScheduler(timezone=config['TIMEZONE'])
        self.active_symbols = set() # Needs to be populated, e.g., from DB or data_service

        # Ensure the models directory exists
        self.models_dir = "models"
        if not os.path.exists(self.models_dir):
            os.makedirs(self.models_dir)

    async def _update_active_symbols_from_db(self):
        # Fetch all unique symbols from market_data table
        try:
            async with self.db_manager._pool.acquire() as conn:
                symbols = await conn.fetch("SELECT DISTINCT symbol FROM market_data WHERE open_time > NOW() - INTERVAL '1 day'")
            self.active_symbols = {s['symbol'] for s in symbols}
            logger.info(f"Updated active symbols from DB: {len(self.active_symbols)} symbols.")
        except Exception as e:
            logger.error(f"Failed to update active symbols from DB: {e}")

    async def _run_continuous_training_and_prediction(self):
        logger.info("Starting continuous training and prediction cycle...")
        if not self.active_symbols:
            await self._update_active_symbols_from_db()
            if not self.active_symbols:
                logger.warning("No active symbols available for training and prediction.")
                return

        tasks = []
        for symbol in list(self.active_symbols):
            for interval in TIME_FRAMES:
                # Train/Retrain models
                tasks.append(self.training_pipeline.run_training(symbol, interval))
        
        await asyncio.gather(*tasks)
        logger.info("Finished training/retraining models.")

        # After training, load models and make predictions for all symbols/intervals
        prediction_tasks = []
        for symbol in list(self.active_symbols):
            for interval in TIME_FRAMES:
                prediction_tasks.append(self.model_manager.make_predictions_for_latest_data(symbol, interval))
        
        await asyncio.gather(*prediction_tasks)
        logger.info("Finished making individual model predictions.")

        # Run ensemble prediction
        ensemble_tasks = []
        for symbol in list(self.active_symbols):
            for interval in TIME_FRAMES:
                ensemble_tasks.append(self.ensemble_predictor.make_ensemble_prediction(symbol, interval))
        await asyncio.gather(*ensemble_tasks)
        logger.info("Finished ensemble predictions.")

    async def start(self):
        logger.info("Model Service starting...")
        await self.db_manager._init_pool() # Ensure pool is initialized

        # Initial model training and prediction
        await self._run_continuous_training_and_prediction()

        # Schedule continuous training and prediction pipeline
        self.scheduler.add_job(
            self._run_continuous_training_and_prediction,
            'interval',
            hours=config['MODEL_RETRAIN_INTERVAL_HOURS'],
            next_run_time=get_utc_now() + timedelta(hours=config['MODEL_RETRAIN_INTERVAL_HOURS'])
        )
        self.scheduler.add_job(
            self._update_active_symbols_from_db,
            'interval',
            minutes=config['COIN_SCANNER_INTERVAL_MINUTES'], # Sync with data service scanner
            next_run_time=get_utc_now() + timedelta(minutes=config['COIN_SCANNER_INTERVAL_MINUTES'] / 2) # Slightly offset
        )

        self.scheduler.start()
        logger.info("Model Service started with scheduled tasks.")

        try:
            while True:
                await asyncio.sleep(3600) # Sleep for an hour, or indefinitely
        except (asyncio.CancelledError, KeyboardInterrupt):
            logger.info("Model Service stopping...")
            self.scheduler.shutdown()
            await self.db_manager.close_pool()

async def main():
    model_service = ModelService()
    await model_service.start()

if __name__ == "__main__":
    asyncio.run(main())
