import asyncio
import os
from typing import Dict, Any, List, Optional
import pandas as pd
from datetime import datetime, timedelta
import joblib
import tensorflow as tf

from backend.shared.utils import setup_logging
from backend.shared.db_manager import DBManager
from backend.shared.models import ModelPrediction, FeatureData
from backend.model_service.models import get_all_model_classes, BaseModel, RLAgent, ARIMAModel, GARCHModel, KalmanFilterModel # Import specific models

logger = setup_logging('model_manager.py')

class ModelManager:
    def __init__(self, db_manager: DBManager):
        self.db_manager = db_manager
        self.models_dir = "./models"
        os.makedirs(self.models_dir, exist_ok=True)
        self.loaded_models: Dict[str, Dict[str, BaseModel]] = {} # {symbol_interval: {model_name: model_instance}}
        self.symbol_interval_scalers: Dict[str, Any] = {} # {symbol_interval: scaler_instance}
        self.symbol_interval_feature_columns: Dict[str, List[str]] = {} # {symbol_interval: list_of_features}

    def _get_model_path(self, symbol: str, interval: str, model_name: str, ext: str) -> str:
        return os.path.join(self.models_dir, f"{symbol}_{interval}_{model_name}{ext}")

    def _get_scaler_path(self, symbol: str, interval: str) -> str:
        return os.path.join(self.models_dir, f"{symbol}_{interval}_scaler.pkl")
    
    def _get_feature_columns_path(self, symbol: str, interval: str) -> str:
        return os.path.join(self.models_dir, f"{symbol}_{interval}_feature_columns.pkl")

    async def train_model(self, model_instance: BaseModel, symbol: str, interval: str, X: pd.DataFrame, y: pd.Series):
        model_name = model_instance.__class__.__name__
        logger.info(f"Training {model_name} for {symbol}-{interval}...")

        key = f"{symbol}_{interval}"
        # Store feature columns only for models that use `preprocess_data` on generic features.
        # RLAgent and Statistical models might handle 'close' or their target differently.
        if isinstance(model_instance, (RLAgent, GARCHModel, ARIMAModel, KalmanFilterModel)):
            # For RL, `feature_columns` for scaling exclude 'close'.
            # For GARCH, it might not use generic features for scaling.
            # For ARIMA/Kalman, if exog variables are used, their column names need to be stored.
            # Let's ensure the `feature_columns` in `model_instance` are correctly set from `train_pipeline`.
            if not model_instance.feature_columns and 'close' in X.columns:
                model_instance.feature_columns = [col for col in X.columns if col not in ['close']]
            elif not model_instance.feature_columns:
                model_instance.feature_columns = X.columns.tolist()
        else:
            # For standard ML/DL classifiers, 'close' is removed before `train_model` call in `train_pipeline`
            model_instance.feature_columns = X.columns.tolist()

        # Update global `symbol_interval_feature_columns` for later prediction/loading
        self.symbol_interval_feature_columns[key] = model_instance.feature_columns
        joblib.dump(model_instance.feature_columns, self._get_feature_columns_path(symbol, interval))
        logger.debug(f"Saved feature columns for {symbol}-{interval} to {self._get_feature_columns_path(symbol, interval)}")

        try:
            # Train the model. `model_instance.train` handles its own preprocessing/scaling.
            model_instance.train(X, y)
        except ValueError as e:
            logger.error(f"Skipping training {model_name} for {symbol}-{interval} due to data error: {e}")
            return # Do not save if training failed

        # Store the fitted scaler if the model uses one
        if model_instance.scaler and hasattr(model_instance.scaler, 'mean_'): # Check if scaler was fitted
            self.symbol_interval_scalers[key] = model_instance.scaler # Store the fitted scaler
            joblib.dump(model_instance.scaler, self._get_scaler_path(symbol, interval))
            logger.debug(f"Saved scaler for {symbol}-{interval} to {self._get_scaler_path(symbol, interval)}")
        else:
            logger.debug(f"Scaler for {model_name} for {symbol}-{interval} was not fitted or not applicable, not saving.")

        # Save the trained model
        if model_instance.model is not None:
            if hasattr(model_instance.model, 'save'): # For Keras/TF models
                model_instance.model.save(self._get_model_path(symbol, interval, model_name, '.h5'))
            elif hasattr(model_instance.model, 'save_model'): # For stable-baselines3 RL agents
                model_instance.model.save(self._get_model_path(symbol, interval, model_name, '.zip'))
            else:
                joblib.dump(model_instance.model, self._get_model_path(symbol, interval, model_name, '.pkl'))
            logger.info(f"Trained and saved {model_name} for {symbol}-{interval}.")

            # Store the model instance in memory
            if key not in self.loaded_models:
                self.loaded_models[key] = {}
            self.loaded_models[key][model_name] = model_instance
        else:
            logger.warning(f"Model {model_name} for {symbol}-{interval} did not train successfully, not saving.")

    async def load_model(self, symbol: str, interval: str, model_class: type(BaseModel)) -> Optional[BaseModel]:
        model_name = model_class.__name__
        key = f"{symbol}_{interval}"

        # Check if already loaded
        if key in self.loaded_models and model_name in self.loaded_models[key]:
            logger.debug(f"Model {model_name} for {symbol}-{interval} already in memory.")
            return self.loaded_models[key][model_name]

        # Load scaler and feature columns first
        scaler_path = self._get_scaler_path(symbol, interval)
        feature_columns_path = self._get_feature_columns_path(symbol, interval)

        scaler = None
        if os.path.exists(scaler_path):
            try:
                scaler = joblib.load(scaler_path)
                self.symbol_interval_scalers[key] = scaler
                logger.debug(f"Loaded scaler for {symbol}-{interval}.")
            except Exception as e:
                logger.error(f"Failed to load scaler for {symbol}-{interval}: {e}")
                return None
        else:
            logger.warning(f"Scaler not found for {symbol}-{interval}. Cannot load model {model_name} for scaling.")
            # return None # Allow models to potentially work without scaler if they don't use it
        
        feature_columns = []
        if os.path.exists(feature_columns_path):
            try:
                feature_columns = joblib.load(feature_columns_path)
                self.symbol_interval_feature_columns[key] = feature_columns
                logger.debug(f"Loaded feature columns for {symbol}-{interval}: {feature_columns}.")
            except Exception as e:
                logger.error(f"Failed to load feature columns for {symbol}-{interval}: {e}")
                return None
        else:
            logger.warning(f"Feature columns not found for {symbol}-{interval}. Cannot load model {model_name}.")
            return None # Feature columns are critical for consistent data structure

        # Initialize model instance with loaded scaler and feature columns
        model_instance = model_class(scaler=scaler, feature_columns=feature_columns)

        # Load model weights/architecture
        model_path_pkl = self._get_model_path(symbol, interval, model_name, '.pkl')
        model_path_h5 = self._get_model_path(symbol, interval, model_name, '.h5')
        model_path_zip = self._get_model_path(symbol, interval, model_name, '.zip')

        if os.path.exists(model_path_h5):
            try:
                model_instance.model = tf.keras.models.load_model(model_path_h5)
                logger.info(f"Loaded TF/Keras model {model_name} for {symbol}-{interval} from {model_path_h5}.")
            except Exception as e:
                logger.error(f"Failed to load TF/Keras model {model_name} from {model_path_h5}: {e}")
                return None
        elif os.path.exists(model_path_pkl):
            try:
                model_instance.model = joblib.load(model_path_pkl)
                logger.info(f"Loaded scikit-learn/other model {model_name} for {symbol}-{interval} from {model_path_pkl}.")
            except Exception as e:
                logger.error(f"Failed to load model {model_name} from {model_path_pkl}: {e}")
                return None
        elif os.path.exists(model_path_zip) and isinstance(model_instance, RLAgent):
            try:
                # For RL agents, we need to re-create a dummy env for loading the model
                # The actual data in this dummy env doesn't matter for load, only its spec.
                # We need to ensure the observation space shape is correct.
                # This is complex because the environment depends on the `X_latest` structure.
                # RLAgent's `predict` method now handles the loading logic, including dummy env creation.
                # So, here, we just load the agent base, its `predict` method will handle model.load().
                logger.info(f"RL Agent {model_name} loaded (model instance created). Model loading deferred to predict method.")
            except Exception as e:
                logger.error(f"Failed to load RL agent {model_name} from {model_path_zip}: {e}")
                return None
        else:
            logger.warning(f"Model {model_name} not found for {symbol}-{interval} at {model_path_pkl}, {model_path_h5} or {model_path_zip}.")
            return None
        
        if key not in self.loaded_models:
            self.loaded_models[key] = {}
        self.loaded_models[key][model_name] = model_instance
        return model_instance

    async def make_prediction(self, model_instance: BaseModel, symbol: str, interval: str, X_latest: pd.DataFrame) -> Optional[ModelPrediction]:
        model_name = model_instance.__class__.__name__
        if model_instance.model is None and not isinstance(model_instance, RLAgent): # RL Agents load model in predict
            logger.warning(f"Model {model_name} for {symbol}-{interval} is not loaded or trained. Skipping prediction.")
            return None
        
        try:
            key = f"{symbol}_{interval}"
            # Ensure the model instance has the correct feature_columns and scaler for prediction
            model_instance.feature_columns = self.symbol_interval_feature_columns.get(key, model_instance.feature_columns)
            model_instance.scaler = self.symbol_interval_scalers.get(key, model_instance.scaler)

            # Some models need 'close' in X (e.g., RL, GARCH). Others will drop it in preprocess_data.
            # Pass the full X_latest here, and each model's predict/preprocess_data will handle it.
            preds_dict = model_instance.predict(X_latest) 
            
            if preds_dict is None: 
                logger.warning(f"Model {model_name} returned no predictions for {symbol}-{interval}. Skipping storing.")
                return None

            prediction = ModelPrediction(
                symbol=symbol,
                interval=interval,
                timestamp=X_latest.index[-1].to_pydatetime(), # Use the timestamp of the latest feature row
                model_name=model_name,
                probability_up=preds_dict.get('probability_up'),
                probability_down=preds_dict.get('probability_down'),
                expected_return=preds_dict.get('expected_return'),
                signal=preds_dict.get('signal'), # RL models can directly provide a signal
                anomaly_score=preds_dict.get('anomaly_score') # For Autoencoder
            )
            await self.db_manager.insert_model_prediction(prediction)
            logger.debug(f"Stored prediction from {model_name} for {symbol}-{interval} at {prediction.timestamp}. Signal: {prediction.signal}")
            return prediction
        except Exception as e:
            logger.error(f"Error making prediction with {model_name} for {symbol}-{interval}: {e}")
            return None

    async def make_predictions_for_latest_data(self, symbol: str, interval: str):
        logger.info(f"Making predictions for {symbol}-{interval} using all available models...")

        # Fetch enough data for sequence models (e.g., LSTM, GRU, Transformer, TemporalCNN) which require seq_len
        # Assuming max seq_len is around 20 for these models. Fetch a bit more to ensure continuity.
        # RL models might also have a window size.
        max_seq_len = 20 # Can be made dynamic by querying models
        required_lookback_minutes = max(max_seq_len, 20) # Max seq_len for DL models + some buffer
        feature_data = await self.db_manager.get_features(symbol, interval, datetime.now() - timedelta(minutes=required_lookback_minutes * 2), datetime.now()) # Fetch more for buffer

        if not feature_data:
            logger.warning(f"No recent feature data available for {symbol}-{interval} for prediction. Skipping.")
            return
        
        df_features = pd.DataFrame(feature_data)
        df_features['timestamp'] = pd.to_datetime(df_features['timestamp'], utc=True)
        df_features = df_features.set_index('timestamp').sort_index()
        
        key = f"{symbol}_{interval}"
        # Load feature columns if not already set or updated in `train_model`
        if key not in self.symbol_interval_feature_columns:
            feature_columns_path = self._get_feature_columns_path(symbol, interval)
            if os.path.exists(feature_columns_path):
                self.symbol_interval_feature_columns[key] = joblib.load(feature_columns_path)
            else:
                # If no saved feature columns, infer from the available features (excluding metadata)
                self.symbol_interval_feature_columns[key] = [col for col in df_features.columns if col not in ['symbol', 'interval']]

        if not self.symbol_interval_feature_columns.get(key):
             logger.error(f"Could not determine feature columns for {symbol}-{interval}. Cannot make predictions.")
             return
        
        # Prepare X_latest for prediction. This will include 'close' for RL/GARCH models and be filtered by BaseModel for others.
        # Ensure 'close' column is present by fetching from market data if not in features (though it should be from train_pipeline)
        # For prediction, we need the *latest N* feature rows that align with the required sequence length.
        # This X_latest_full_df will be passed to `model_instance.predict`.
        # `X_latest` should be the raw features, the model's `preprocess_data` handles scaling and selection.
        X_latest_full_df = df_features[self.symbol_interval_feature_columns[key] + ['close']].copy() # Include close for models that need it
        # Drop any rows with NaN in critical columns if they appeared after filtering
        X_latest_full_df = X_latest_full_df.dropna()
        if X_latest_full_df.empty: 
            logger.warning(f"No valid feature data for prediction after cleanup for {symbol}-{interval}.")
            return

        prediction_tasks = []
        for model_class in get_all_model_classes():
            model_instance = await self.load_model(symbol, interval, model_class)
            if model_instance:
                # Pass the full DataFrame; model.predict will handle slicing for sequence models and feature selection
                prediction_tasks.append(self.make_prediction(model_instance, symbol, interval, X_latest_full_df))
        
        await asyncio.gather(*prediction_tasks)
        logger.info(f"All predictions made for {symbol}-{interval}.")
