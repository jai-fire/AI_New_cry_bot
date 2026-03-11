import asyncio
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Tuple

from backend.shared.utils import setup_logging
from backend.shared.db_manager import DBManager
from backend.model_service.model_manager import ModelManager
from backend.model_service.models import get_all_model_classes, RLAgent, ARIMAModel, GARCHModel, KalmanFilterModel # Import specific models for type checking

logger = setup_logging('train_pipeline.py')

class TrainingPipeline:
    def __init__(self, db_manager: DBManager, model_manager: ModelManager):
        self.db_manager = db_manager
        self.model_manager = model_manager
        self.training_lookback_days = 90 # Increased lookback for better model training (e.g., 90 days)

    async def _prepare_data_for_training(self, symbol: str, interval: str) -> Tuple[pd.DataFrame, pd.Series, pd.Series]:
        # This function now returns X, y (binary target) and raw_close_prices (for GARCH/ARIMA etc)
        end_time = datetime.now()
        start_time = end_time - timedelta(days=self.training_lookback_days)

        features_raw = await self.db_manager.get_features(symbol, interval, start_time, end_time)
        if not features_raw: 
            logger.warning(f"No feature data found for {symbol}-{interval} for training. Lookback: {self.training_lookback_days} days.")
            return pd.DataFrame(), pd.Series(), pd.Series()

        df_features = pd.DataFrame(features_raw)
        df_features['timestamp'] = pd.to_datetime(df_features['timestamp'], utc=True)
        df_features = df_features.set_index('timestamp').sort_index()
        df_features = df_features.dropna() # Drop any rows with NaN features

        if df_features.empty or len(df_features) < 200: # Minimum data points for meaningful training (increased for deep models)
            logger.warning(f"Insufficient clean feature data for {symbol}-{interval} for training. Found {len(df_features)} rows.")
            return pd.DataFrame(), pd.Series(), pd.Series()
        
        # Retrieve market data to create the target variable (next candle's direction)
        # Fetch slightly more market data to ensure alignment after feature filtering
        market_data_raw = await self.db_manager.get_market_data(symbol, interval, start_time, end_time)
        if not market_data_raw:
            logger.warning(f"No market data found for {symbol}-{interval} to create target variable.")
            return pd.DataFrame(), pd.Series(), pd.Series()

        df_market = pd.DataFrame(market_data_raw)
        df_market['open_time'] = pd.to_datetime(df_market['open_time'], utc=True)
        df_market = df_market.set_index('open_time').sort_index()
        df_market['close'] = pd.to_numeric(df_market['close'])
        
        # Align features and market data by timestamp. Use 'asof' merge for aligning feature timestamp to closest previous market data.
        # This ensures features observed *before or at* `open_time` are used to predict the outcome of that candle or the next.
        df_combined = pd.merge_asof(df_features, df_market[['close']], left_index=True, right_index=True, direction='backward')
        df_combined = df_combined.dropna() # Drop rows where no market data could be aligned

        # Create a simple target: 1 if next close price is higher than current close, 0 otherwise.
        # We need `df_market`'s `close` values shifted to represent the *future* close price relative to the feature's timestamp.
        df_combined['future_close'] = df_combined['close'].shift(-1)
        df_combined['target'] = (df_combined['future_close'] > df_combined['close']).astype(int) # Target for binary classification
        df_combined = df_combined.dropna() # Drop the last row with NaN in future_close/target

        if df_combined.empty:
            logger.warning(f"Combined data for {symbol}-{interval} is empty after target creation.")
            return pd.DataFrame(), pd.Series(), pd.Series()

        # Exclude metadata columns and the 'future_close' that was used to create the target from features (X)
        feature_columns_for_ml = [col for col in df_features.columns if col not in ['symbol', 'interval', 'timestamp']]
        
        # X_df: Features for ML/DL models. For RL models, 'close' price is also a critical input.
        # So, X_df includes the raw 'close' price. BaseModel.preprocess_data will handle if 'close' needs to be removed before scaling.
        X_df = df_combined[feature_columns_for_ml + ['close']].copy() 
        y = df_combined['target']
        raw_close_prices = df_combined['close'] # This is the 'close' price aligned with features for statistical models

        # It's crucial that X, y, and raw_close_prices are perfectly aligned in time.
        
        # Set feature columns in model_manager for consistent preprocessing and loading.
        # IMPORTANT: feature_columns stored here should NOT include 'close' as 'close' is used by RL env internally,
        # but it's not a *feature* to be scaled for most models. BaseModel's preprocess_data will filter this.
        self.model_manager.symbol_interval_feature_columns[f"{symbol}_{interval}"] = feature_columns_for_ml

        logger.info(f"Prepared {len(X_df)} samples for training {symbol}-{interval}. Features: {len(X_df.columns)} (including close). Target samples: {len(y)}.")
        return X_df, y, raw_close_prices

    async def run_training(self, symbol: str, interval: str):
        logger.info(f"Initiating training pipeline for {symbol}-{interval}...")
        X, y, raw_close_prices = await self._prepare_data_for_training(symbol, interval)

        if X.empty or y.empty or raw_close_prices.empty:
            logger.warning(f"Skipping training for {symbol}-{interval} due to insufficient data.")
            return

        training_tasks = []
        for model_class in get_all_model_classes():
            model_instance = model_class() # Create a new instance for training
            
            # Adapt data passing based on model type requirements
            if isinstance(model_instance, RLAgent):
                # RLAgent expects X to contain 'close' for its environment
                training_tasks.append(self.model_manager.train_model(model_instance, symbol, interval, X, y))
            elif isinstance(model_instance, GARCHModel):
                # GARCH needs raw close prices to calculate returns for training
                # It ignores the binary 'y' in its train method, but preprocess_data expects X
                # We pass X_df here, and GARCHModel's train method will extract 'close' for returns.
                training_tasks.append(self.model_manager.train_model(model_instance, symbol, interval, X[['close']], y)) # Pass only close for GARCH to compute returns
            elif isinstance(model_instance, (ARIMAModel, KalmanFilterModel)):
                # ARIMA/Kalman filter models usually operate on a single time series (e.g., price or a specific feature)
                # For now, let's have them try to model the raw close prices or a feature, if not the binary target.
                # Given `y` is a binary target (0/1), passing it directly to ARIMA/Kalman is less conventional.
                # Let's pass the raw_close_prices as the primary series for these models, and X as exogenous.
                # Their `train` methods need to be adapted to pick the target series from X or the passed `y`.
                training_tasks.append(self.model_manager.train_model(model_instance, symbol, interval, X, raw_close_prices)) # Pass X as exog, raw_close_prices as target
            else:
                # Other ML/DL models (classification) use X without 'close' (handled by BaseModel) and binary y
                training_tasks.append(self.model_manager.train_model(model_instance, symbol, interval, X.drop(columns=['close']), y))
        
        await asyncio.gather(*training_tasks)
        logger.info(f"Training pipeline completed for {symbol}-{interval}.")
