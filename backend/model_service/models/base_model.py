from abc import ABC, abstractmethod
import pandas as pd
from sklearn.preprocessing import StandardScaler
from typing import Any, Optional, Dict, List, Tuple
import numpy as np

class BaseModel(ABC):
    def __init__(self, scaler: Optional[StandardScaler] = None, feature_columns: Optional[List[str]] = None):
        self.model = None
        self.scaler = scaler or StandardScaler()
        self.feature_columns = feature_columns if feature_columns is not None else []

    @abstractmethod
    def train(self, X: pd.DataFrame, y: pd.Series):
        pass

    @abstractmethod
    def predict(self, X: pd.DataFrame) -> Optional[Dict[str, Any]]:
        # Should return a dictionary like {'probability_up': ..., 'probability_down': ..., 'expected_return': ...}
        pass

    def preprocess_data(self, X: pd.DataFrame, fit: bool = True) -> Any:
        # Ensure X only contains the expected feature columns for *this* model's scaling, or infer if not set.
        # `X` here might contain 'close' which should be excluded from general scaling unless intended.
        
        if not self.feature_columns:
            # If feature_columns not set, attempt to infer from X (excluding common non-features)
            inferred_features = [col for col in X.columns if col not in ['symbol', 'interval', 'timestamp', 'close']]
            if inferred_features:
                self.feature_columns = inferred_features
            else:
                # Fallback: if no clear features, use all numeric columns (but this can be dangerous)
                self.feature_columns = X.select_dtypes(include=np.number).columns.tolist()

        # Filter columns. If a feature column is missing, it will be filled with NaN later.
        X_filtered = X.reindex(columns=self.feature_columns, fill_value=np.nan)

        # Handle NaN values within the filtered DataFrame before scaling
        # Imputation strategy: forward-fill then back-fill (if any NaNs remain at the start), fallback to 0.
        X_filtered = X_filtered.fillna(method='ffill').fillna(method='bfill').fillna(0)

        if X_filtered.empty: 
            raise ValueError("Preprocessed DataFrame is empty after NaN handling.")

        if fit:
            # Fit scaler only during training (initial call)
            X_scaled = self.scaler.fit_transform(X_filtered)
        else:
            # Transform using already fitted scaler during prediction
            if self.scaler is None or not hasattr(self.scaler, 'transform'): 
                # If scaler is not fitted, it means it's a new model/symbol, or an issue. Log and continue without scaling.
                # This allows models that don't strictly need scaling to proceed, or to re-init scaler if necessary.
                # For production, this should ideally be an error or trigger retraining.
                # For now, it's a warning and passes unscaled data if scaler is absent/bad.
                if not hasattr(self.scaler, 'transform'):
                     self.scaler = StandardScaler() # Re-initialize if not a proper scaler object
                # If still not fitted, return unscaled data
                if not hasattr(self.scaler, 'mean_') or self.scaler.mean_ is None:
                    print(f"Warning: Scaler not fitted for prediction. Returning unscaled data for {self.__class__.__name__}.")
                    return X_filtered.values # Return raw values if scaler not ready
                X_scaled = self.scaler.transform(X_filtered)

        return X_scaled # Returns numpy array or similar, depending on model requirements

    def postprocess_predictions(self, raw_predictions: Any) -> Dict[str, Any]:
        # Default post-processing, can be overridden by specific models
        prob_up = None
        prob_down = None
        expected_return = None
        signal = None
        anomaly_score = None

        if isinstance(raw_predictions, dict):
            # If model already returns a dict in the desired format, extract and return
            prob_up = raw_predictions.get('probability_up')
            prob_down = raw_predictions.get('probability_down')
            expected_return = raw_predictions.get('expected_return')
            signal = raw_predictions.get('signal')
            anomaly_score = raw_predictions.get('anomaly_score')
        
        # For binary classification models (e.g., LogisticRegression, Tree models, DL models with sigmoid output)
        # raw_predictions is typically a single probability of class 1, or a 2-element array [prob_class_0, prob_class_1]
        if isinstance(raw_predictions, (list, tuple, np.ndarray)):
            if len(raw_predictions) == 2 or (isinstance(raw_predictions, np.ndarray) and raw_predictions.ndim == 1 and raw_predictions.size == 2):
                # Assume [prob_down, prob_up]
                if raw_predictions.ndim > 1: raw_predictions = raw_predictions.flatten()
                prob_down = float(np.clip(raw_predictions[0], 0, 1))
                prob_up = float(np.clip(raw_predictions[1], 0, 1))
            elif isinstance(raw_predictions, np.ndarray) and raw_predictions.ndim == 0: # Scalar numpy array
                prob_up = float(np.clip(raw_predictions.item(), 0, 1))
                prob_down = 1.0 - prob_up
            elif len(raw_predictions) == 1 and isinstance(raw_predictions[0], (float, int, np.float32, np.float64)):
                prob_up = float(np.clip(raw_predictions[0], 0, 1))
                prob_down = 1.0 - prob_up
        elif isinstance(raw_predictions, (float, int, np.float32, np.float64)): # Single probability of 'up'
            prob_up = float(np.clip(raw_predictions, 0, 1))
            prob_down = 1.0 - prob_up
        
        # Re-normalize if necessary due to floating point or model quirks
        if prob_up is not None and prob_down is not None:
            total_prob = prob_up + prob_down
            if total_prob > 0: 
                prob_up /= total_prob
                prob_down /= total_prob
            else:
                prob_up = 0.5
                prob_down = 0.5

            # Calculate expected return from probabilities if not directly provided
            if expected_return is None:
                expected_return = (prob_up - prob_down) * 0.01 # Simple proxy, assume 1% potential move

            # Generate signal if not directly provided
            if signal is None:
                if prob_up > 0.65: # Adjusted thresholds for more definitive signals
                    signal = 'BUY'
                elif prob_down > 0.65:
                    signal = 'SELL'
                else:
                    signal = 'HOLD'

        # For models like Autoencoder which might output an 'anomaly_score'
        if anomaly_score is None and isinstance(raw_predictions, dict) and 'anomaly_score' in raw_predictions:
            anomaly_score = raw_predictions['anomaly_score']
            # If anomaly_score is present, it might override/influence signal/probabilities
            # This logic can be more sophisticated: e.g. high anomaly_score could force a 'HOLD' or 'SELL'
            if prob_up is None and prob_down is None: # If no other probabilities, derive from anomaly
                prob_down = min(1.0, anomaly_score * 0.1) # Arbitrary scaling, higher anomaly = higher risk/down prob
                prob_up = 1.0 - prob_down
                if expected_return is None:
                    expected_return = (prob_up - prob_down) * 0.005
            if signal is None and anomaly_score > 0.05: # If anomaly is high, suggest SELL/HOLD
                signal = 'SELL'
            
        # Final fallback for signals if nothing else was set
        if signal is None: signal = 'HOLD'
        if prob_up is None: prob_up = 0.5
        if prob_down is None: prob_down = 0.5
        if expected_return is None: expected_return = 0.0

        return {
            'probability_up': prob_up,
            'probability_down': prob_down,
            'expected_return': expected_return,
            'signal': signal,
            'anomaly_score': anomaly_score
        }
