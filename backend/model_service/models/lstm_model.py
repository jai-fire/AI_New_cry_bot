from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.optimizers import Adam
from sklearn.model_selection import train_test_split
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Tuple
import tensorflow as tf

from backend.model_service.models.base_model import BaseModel

class LSTMModel(BaseModel):
    def __init__(self, seq_len: int = 20, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.seq_len = seq_len
        self.num_features = None # Will be set during training

    def train(self, X: pd.DataFrame, y: pd.Series):
        X_scaled = self.preprocess_data(X, fit=True) # Preprocess and fit scaler
        self.num_features = X_scaled.shape[1] # Set num_features based on scaled data
        
        features_for_seq = X_scaled # Features are already scaled
        targets_for_seq = y.values # Ensure y is a numpy array

        # Create sequences such that each sequence `X_seq[i]` maps to target `y_seq[i]`
        # where `y_seq[i]` is the target for the data point *following* the last element in `X_seq[i]`
        X_sequences = []
        y_labels = []
        for i in range(len(features_for_seq) - self.seq_len):
            X_sequences.append(features_for_seq[i : (i + self.seq_len)])
            # The target for this sequence (features up to i+seq_len-1) is y at index i+seq_len
            # Assuming y is already aligned correctly in train_pipeline (target for X[i] is next candle)
            # So y_labels[i] is the target for the sequence ending at X_sequences[i][-1]
            y_labels.append(targets_for_seq[i + self.seq_len]) # Target for the candle *after* the sequence

        X_seq = np.array(X_sequences)
        y_aligned = np.array(y_labels)
        
        if X_seq.shape[0] == 0 or y_aligned.shape[0] == 0:
            raise ValueError(f"Insufficient data to create sequences for LSTM. X_seq shape: {X_seq.shape}, y_aligned shape: {y_aligned.shape}")

        self.model = Sequential([
            LSTM(64, activation='relu', input_shape=(self.seq_len, self.num_features), return_sequences=True), # Increased units
            Dropout(0.3), # Increased dropout
            LSTM(32, activation='relu'), # Reduced units in second layer
            Dropout(0.3),
            Dense(1, activation='sigmoid') # For binary classification (0 or 1 for up/down)
        ])

        self.model.compile(optimizer=Adam(learning_rate=0.001), loss='binary_crossentropy', metrics=['accuracy'])
        
        # Use a small validation set if enough data
        if len(X_seq) > 200: # Adjusted threshold for splitting
            X_train, X_val, y_train, y_val = train_test_split(X_seq, y_aligned, test_size=0.15, random_state=42) # Increased test size
            self.model.fit(X_train, y_train, epochs=30, batch_size=64, validation_data=(X_val, y_val), verbose=0) # Increased epochs/batch_size
        else:
            self.model.fit(X_seq, y_aligned, epochs=30, batch_size=32, verbose=0)

    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        if self.model is None or self.num_features is None:
            return None

        # Ensure X_latest has enough data points to form a sequence
        if len(X_latest) < self.seq_len: # Need at least `seq_len` previous points for one sequence
            return None # Not enough history provided for a sequence prediction

        X_scaled = self.preprocess_data(X_latest, fit=False) # Use already fitted scaler
        
        # Take the last `self.seq_len` data points to form the input sequence
        X_input = X_scaled[-self.seq_len:].reshape(1, self.seq_len, self.num_features) # Reshape for LSTM: (1, seq_len, num_features)
        
        raw_prediction = self.model.predict(X_input, verbose=0)[0][0] # Output is a single probability of '1' (up)
        
        return self.postprocess_predictions(raw_prediction)
