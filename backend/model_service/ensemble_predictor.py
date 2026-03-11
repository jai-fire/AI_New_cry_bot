import asyncio
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import numpy as np

from backend.shared.utils import setup_logging, get_utc_now
from backend.shared.db_manager import DBManager
from backend.shared.models import ModelPrediction, ModelWeight

logger = setup_logging('ensemble_predictor.py')

class EnsemblePredictor:
    def __init__(self, db_manager: DBManager):
        self.db_manager = db_manager
        self.model_weights: Dict[str, float] = self._get_default_weights()

    def _get_default_weights(self) -> Dict[str, float]:
        # Example weighting, should be optimized over time
        return {
            'LSTMModel': 0.10,
            'GRUModel': 0.08,
            'XGBoostModel': 0.08,
            'LightGBMModel': 0.08,
            'RandomForestModel': 0.07,
            'TransformerModel': 0.07,
            'CatBoostModel': 0.06,
            'ExtraTreesModel': 0.05,
            'TemporalCNNModel': 0.07,
            'AutoencoderModel': 0.03, # Slightly increased weight for anomaly signal
            'ARIMAModel': 0.02, # Increased weight slightly
            'GARCHModel': 0.02, # Increased weight slightly
            'KalmanFilterModel': 0.02, # Increased weight slightly
            'LogisticRegressionModel': 0.02,
            'SVMModel': 0.02,
            'NaiveBayesModel': 0.02,
            'PPOAgent': 0.05,
            'DQN_Agent': 0.03,
            'A2CAgent': 0.04,
            'NeuralNetworkEnsembleModel': 0.10 # Higher weight for the meta-model
        }
    
    async def load_and_update_weights(self):
        db_weights = await self.db_manager.get_model_weights()
        if db_weights:
            logger.debug(f"Loaded {len(db_weights)} model weights from DB.")
            for w in db_weights:
                self.model_weights[w['model_name']] = float(w['weight'])
        
        # Ensure all default models have a weight, adding new ones if needed
        for model_name, default_weight in self._get_default_weights().items():
            if model_name not in self.model_weights:
                self.model_weights[model_name] = default_weight
                await self.db_manager.upsert_model_weight(
                    ModelWeight(model_name=model_name, weight=default_weight, last_updated=get_utc_now())
                )

        # Normalize weights to sum to 1.0
        total_weight = sum(self.model_weights.values())
        
        if total_weight == 0:
            logger.warning("All model weights are zero or invalid, cannot form ensemble. Resetting to defaults.")
            self.model_weights = self._get_default_weights()
            total_weight = sum(self.model_weights.values())
        
        if total_weight != 0: # Ensure we don't divide by zero
            self.model_weights = {k: v / total_weight for k, v in self.model_weights.items()}
        else:
            logger.error("After resetting, total model weight is still zero. Ensemble prediction will be random.")
            # As a last resort, set equal weights if no other option
            num_models = len(self._get_default_weights())
            if num_models > 0:
                self.model_weights = {k: 1.0 / num_models for k in self._get_default_weights()}
            else:
                self.model_weights = {} # Empty if no models at all

        logger.debug(f"Final normalized ensemble weights: {self.model_weights}")

    async def make_ensemble_prediction(self, symbol: str, interval: str) -> Optional[ModelPrediction]:
        logger.info(f"Making ensemble prediction for {symbol}-{interval}...")
        await self.load_and_update_weights() # Ensure weights are up-to-date

        # Fetch latest predictions for all models for this symbol-interval from the last hour
        latest_predictions = await self.db_manager.get_latest_predictions_for_symbol(symbol, interval) # This fetches the latest unique per model_name
        if not latest_predictions:
            logger.warning(f"No recent individual model predictions found for {symbol}-{interval}. Skipping ensemble.")
            return None

        df_predictions = pd.DataFrame(latest_predictions)
        df_predictions['probability_up'] = pd.to_numeric(df_predictions['probability_up'], errors='coerce')
        df_predictions['probability_down'] = pd.to_numeric(df_predictions['probability_down'], errors='coerce')
        df_predictions['expected_return'] = pd.to_numeric(df_predictions['expected_return'], errors='coerce')
        df_predictions['anomaly_score'] = pd.to_numeric(df_predictions['anomaly_score'], errors='coerce').fillna(0)
        df_predictions = df_predictions.dropna(subset=['probability_up', 'probability_down'], how='all') # Drop if ALL probs are NaN

        if df_predictions.empty:
            logger.warning(f"No valid numerical predictions after cleanup for {symbol}-{interval}. Skipping ensemble.")
            return None

        weighted_prob_up = 0.0
        weighted_prob_down = 0.0
        weighted_expected_return = 0.0
        total_contributing_weight = 0.0 # Sum of weights of models that actually provided predictions

        for model_name, weight in self.model_weights.items():
            model_preds = df_predictions[df_predictions['model_name'] == model_name]
            if not model_preds.empty: # Only include models that have made a recent prediction
                latest_pred = model_preds.iloc[0] 
                
                # Ensure numeric values, fall back to 0.5 for probabilities if NaN, and 0 for expected_return
                prob_up = latest_pred['probability_up'] if pd.notna(latest_pred['probability_up']) else 0.5
                prob_down = latest_pred['probability_down'] if pd.notna(latest_pred['probability_down']) else 0.5
                expected_return = latest_pred['expected_return'] if pd.notna(latest_pred['expected_return']) else 0.0

                weighted_prob_up += weight * prob_up
                weighted_prob_down += weight * prob_down
                weighted_expected_return += weight * expected_return
                total_contributing_weight += weight
        
        if total_contributing_weight == 0: 
            logger.warning(f"Total contributing weight is zero for {symbol}-{interval}. Cannot make ensemble prediction (no models provided valid output). This might indicate a problem with model predictions.")
            return None

        # Normalize by total_contributing_weight to reflect only models that actually contributed
        if total_contributing_weight > 0: 
            final_prob_up = weighted_prob_up / total_contributing_weight
            final_prob_down = weighted_prob_down / total_contributing_weight
            final_expected_return = weighted_expected_return / total_contributing_weight
        else: # Fallback to neutral if somehow normalized sum is 0 (should not happen after initial check)
            final_prob_up = 0.5
            final_prob_down = 0.5
            final_expected_return = 0.0

        # Ensure probabilities sum to 1 (approximately)
        total_final_prob = final_prob_up + final_prob_down
        if total_final_prob > 0: 
            final_prob_up /= total_final_prob
            final_prob_down /= total_final_prob
        else:
            final_prob_up = 0.5
            final_prob_down = 0.5

        # Ensemble Decision Rules
        # Adjust thresholds for stronger signals and incorporate expected_return
        signal = 'HOLD'
        # Use a confidence threshold that combines probability and expected return
        # Example: if prob_up is high AND expected return is positive
        if final_prob_up > 0.60 and final_expected_return > 0.001: # 60% confidence and 0.1% expected return
            signal = 'BUY'
        elif final_prob_down > 0.60 and final_expected_return < -0.001: # 60% confidence and -0.1% expected return
            signal = 'SELL'

        ensemble_prediction = ModelPrediction(
            symbol=symbol,
            interval=interval,
            timestamp=df_predictions['timestamp'].max(), # Use the latest timestamp from underlying predictions
            model_name='Ensemble',
            probability_up=final_prob_up,
            probability_down=final_prob_down,
            expected_return=final_expected_return,
            signal=signal
        )
        await self.db_manager.insert_model_prediction(ensemble_prediction)
        logger.info(f"Stored Ensemble prediction for {symbol}-{interval}. Signal: {signal}, Prob Up: {final_prob_up:.2f}, Exp Return: {final_expected_return:.4f}")
        return ensemble_prediction

    async def optimize_weights(self):
        logger.info("Optimizing ensemble weights (placeholder). A production system would implement dynamic weight optimization based on performance metrics.")
        # In a real implementation, this would involve:
        # 1. Fetching historical predictions and actual outcomes (true labels) for a backtesting period.
        # 2. Calculating performance metrics (e.g., accuracy, PnL) for each individual model and the current ensemble.
        # 3. Using an optimization algorithm (e.g., Genetic Algorithms, Bayesian Optimization, or a simple Sharpe-ratio based approach)
        #    to find new weights that maximize a performance metric (e.g., ensemble PnL, Sharpe Ratio, accuracy).
        # 4. Updating the `model_weights` table in the DB with the new optimized weights.
        # 5. Reloading these weights into `self.model_weights` for future ensemble predictions.
        pass
