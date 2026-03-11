"""
Hybrid Model combining multiple architectures for maximum accuracy
Combines Deep Learning + Tree-based + Statistical models
"""
import numpy as np
import pandas as pd
from typing import Optional, Dict, Any, List
from .base_model import BaseModel
import logging

logger = logging.getLogger(__name__)


class HybridEnsembleModel(BaseModel):
    """
    Hybrid ensemble combining:
    - Deep Learning (LSTM, Attention)
    - Tree-based (XGBoost, LightGBM)
    - Statistical (ARIMA, GARCH)
    - Classical ML (SVM, Random Forest)
    """
    
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler, feature_columns)
        self.sub_models = {}
        self.model_weights = {}
        self.confidence_scores = {}
        
    def train(self, X: pd.DataFrame, y: pd.Series):
        """Train all sub-models"""
        try:
            X_scaled = self.preprocess_data(X, fit=True)
            
            # Import all model types
            from .lstm_model import LSTMModel
            from .gru_model import GRUModel
            from .transformer_model import TransformerModel
            from .attention_model import TemporalAttentionModel, WaveNetModel
            from .tree_models import XGBoostModel, LightGBMModel, CatBoostModel, RandomForestModel
            from .statistical_models import ARIMAModel, GARCHModel
            from .classification_models import SVMModel
            
            # Initialize sub-models
            models_to_train = [
                ('lstm', LSTMModel(seq_len=30, scaler=self.scaler, feature_columns=self.feature_columns)),
                ('gru', GRUModel(seq_len=30, scaler=self.scaler, feature_columns=self.feature_columns)),
                ('transformer', TransformerModel(seq_len=30, scaler=self.scaler, feature_columns=self.feature_columns)),
                ('attention', TemporalAttentionModel(seq_len=30, scaler=self.scaler, feature_columns=self.feature_columns)),
                ('wavenet', WaveNetModel(seq_len=30, scaler=self.scaler, feature_columns=self.feature_columns)),
                ('xgboost', XGBoostModel(scaler=self.scaler, feature_columns=self.feature_columns)),
                ('lightgbm', LightGBMModel(scaler=self.scaler, feature_columns=self.feature_columns)),
                ('catboost', CatBoostModel(scaler=self.scaler, feature_columns=self.feature_columns)),
                ('random_forest', RandomForestModel(scaler=self.scaler, feature_columns=self.feature_columns)),
                ('svm', SVMModel(scaler=self.scaler, feature_columns=self.feature_columns)),
            ]
            
            # Train each model
            for model_name, model in models_to_train:
                try:
                    logger.info(f"Training {model_name}...")
                    model.train(X, y)
                    self.sub_models[model_name] = model
                    logger.info(f"{model_name} trained successfully")
                except Exception as e:
                    logger.warning(f"Failed to train {model_name}: {e}")
            
            # Initialize weights (will be optimized)
            n_models = len(self.sub_models)
            for model_name in self.sub_models:
                self.model_weights[model_name] = 1.0 / n_models
            
            logger.info(f"Hybrid model trained with {len(self.sub_models)} sub-models")
            
        except Exception as e:
            logger.error(f"Error training hybrid model: {e}")
    
    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        """Make ensemble prediction from all sub-models"""
        try:
            if not self.sub_models:
                return None
            
            predictions = {}
            confidences = {}
            
            # Get predictions from all sub-models
            for model_name, model in self.sub_models.items():
                try:
                    pred = model.predict(X_latest)
                    if pred:
                        predictions[model_name] = pred
                        # Calculate confidence based on probability spread
                        prob_up = pred.get('probability_up', 0.5)
                        prob_down = pred.get('probability_down', 0.5)
                        confidence = abs(prob_up - prob_down)
                        confidences[model_name] = confidence
                except Exception as e:
                    logger.warning(f"Prediction failed for {model_name}: {e}")
            
            if not predictions:
                return None
            
            # Weighted ensemble
            weighted_return = 0.0
            weighted_prob_up = 0.0
            weighted_prob_down = 0.0
            total_weight = 0.0
            
            for model_name, pred in predictions.items():
                weight = self.model_weights.get(model_name, 1.0 / len(predictions))
                weighted_return += pred.get('expected_return', 0) * weight
                weighted_prob_up += pred.get('probability_up', 0.5) * weight
                weighted_prob_down += pred.get('probability_down', 0.5) * weight
                total_weight += weight
            
            # Normalize
            if total_weight > 0:
                weighted_return /= total_weight
                weighted_prob_up /= total_weight
                weighted_prob_down /= total_weight
            
            # Calculate ensemble confidence
            ensemble_confidence = np.mean(list(confidences.values())) if confidences else 0.5
            
            # Determine signal
            if weighted_prob_up > 0.55 and ensemble_confidence > 0.1:
                signal = 'BUY'
            elif weighted_prob_down > 0.55 and ensemble_confidence > 0.1:
                signal = 'SELL'
            else:
                signal = 'HOLD'
            
            return {
                'expected_return': float(weighted_return),
                'probability_up': float(weighted_prob_up),
                'probability_down': float(weighted_prob_down),
                'signal': signal,
                'confidence': float(ensemble_confidence),
                'num_models': len(predictions),
                'model_predictions': predictions
            }
            
        except Exception as e:
            logger.error(f"Error in hybrid prediction: {e}")
            return None
    
    def optimize_weights(self, X: pd.DataFrame, y: pd.Series, validation_split: float = 0.2):
        """Optimize model weights using validation data"""
        try:
            from scipy.optimize import minimize
            
            n_samples = len(X)
            split_idx = int(n_samples * (1 - validation_split))
            
            X_train, X_val = X.iloc[:split_idx], X.iloc[split_idx:]
            y_train, y_val = y.iloc[:split_idx], y.iloc[split_idx:]
            
            def objective(weights):
                """Objective function to minimize"""
                self.model_weights = {name: w for name, w in zip(self.sub_models.keys(), weights)}
                
                errors = []
                for idx in range(len(X_val)):
                    pred = self.predict(X_val.iloc[idx:idx+1])
                    if pred:
                        actual = y_val.iloc[idx]
                        predicted = pred['expected_return']
                        errors.append((actual - predicted) ** 2)
                
                return np.mean(errors) if errors else 1e6
            
            # Initial weights
            initial_weights = np.array(list(self.model_weights.values()))
            
            # Optimize
            result = minimize(
                objective,
                initial_weights,
                method='SLSQP',
                bounds=[(0, 1) for _ in initial_weights],
                constraints={'type': 'eq', 'fun': lambda w: np.sum(w) - 1}
            )
            
            if result.success:
                self.model_weights = {name: w for name, w in zip(self.sub_models.keys(), result.x)}
                logger.info(f"Weights optimized. MSE: {result.fun:.6f}")
            
        except Exception as e:
            logger.error(f"Error optimizing weights: {e}")
