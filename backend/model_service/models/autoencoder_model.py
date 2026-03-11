from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, Dense
from tensorflow.keras.optimizers import Adam
from sklearn.model_selection import train_test_split
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Tuple
import tensorflow as tf

from backend.model_service.models.base_model import BaseModel

class AutoencoderModel(BaseModel):
    def __init__(self, encoding_dim: int = 32, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.encoding_dim = encoding_dim
        self.input_dim = None # Will be set during training

    def train(self, X: pd.DataFrame, y: pd.Series = None): # y is not used for unsupervised autoencoder
        X_scaled = self.preprocess_data(X, fit=True) # Preprocess and fit scaler
        self.input_dim = X_scaled.shape[1]

        input_layer = Input(shape=(self.input_dim,))
        encoder = Dense(self.encoding_dim, activation="relu")(input_layer)
        decoder = Dense(self.input_dim, activation='linear')(encoder) # Use 'linear' for reconstruction, not 'sigmoid'

        self.model = Model(inputs=input_layer, outputs=decoder)
        self.model.compile(optimizer=Adam(learning_rate=0.001), loss='mean_squared_error')

        # Train the autoencoder to reconstruct its input
        if len(X_scaled) > 100:
            X_train, X_val = train_test_split(X_scaled, test_size=0.15, random_state=42)
            self.model.fit(X_train, X_train, epochs=70, batch_size=64, validation_data=(X_val, X_val), verbose=0) # Increased epochs/batch_size
        else:
            self.model.fit(X_scaled, X_scaled, epochs=70, batch_size=32, verbose=0)

    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        if self.model is None or self.input_dim is None:
            return None

        if X_latest.empty: return None
        
        X_scaled = self.preprocess_data(X_latest, fit=False) # Preprocess using fitted scaler

        # Predict reconstruction of the latest data point
        reconstruction = self.model.predict(X_scaled[-1:].reshape(1, -1), verbose=0)[0] # Reshape for single prediction
        
        # Calculate reconstruction error (e.g., Mean Squared Error)
        reconstruction_error = np.mean(np.square(X_scaled[-1] - reconstruction))

        # Autoencoders are for anomaly detection or feature extraction.
        # Converting to 'probability_up/down' is indirect. 
        # A common approach is to use reconstruction error as an 'anomaly score'.
        # A high anomaly score might indicate an unusual market state, which could be 'down' if it implies risk.

        # Simple heuristic: higher error = higher probability of down trend / risk
        # Scale anomaly score. Max expected error could be tuned based on training set.
        # Let's assume a max 'normal' error around 0.1-0.2, above that is anomaly.
        max_expected_error = 0.2 # Tune this threshold based on training data performance
        prob_down = min(1.0, reconstruction_error / max_expected_error) # Scale to max 1.0
        prob_up = 1.0 - prob_down
        expected_return = (prob_up - prob_down) * 0.005 # Scaled return based on 'normality'

        return self.postprocess_predictions({
            'probability_up': prob_up,
            'probability_down': prob_down,
            'expected_return': expected_return,
            'anomaly_score': float(reconstruction_error) # Add anomaly score as extra info
        })
