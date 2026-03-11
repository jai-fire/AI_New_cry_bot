from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv1D, MaxPooling1D, Flatten, Dense, Dropout
from tensorflow.keras.optimizers import Adam
from sklearn.model_selection import train_test_split
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Tuple
import tensorflow as tf

from backend.model_service.models.base_model import BaseModel

class TemporalCNNModel(BaseModel):
    def __init__(self, seq_len: int = 20, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.seq_len = seq_len
        self.num_features = None # Will be set during training

    def train(self, X: pd.DataFrame, y: pd.Series):
        X_scaled = self.preprocess_data(X, fit=True)
        self.num_features = X_scaled.shape[1]
        
        features_for_seq = X_scaled
        targets_for_seq = y.values

        X_sequences = []
        y_labels = []
        for i in range(len(features_for_seq) - self.seq_len):
            X_sequences.append(features_for_seq[i : (i + self.seq_len)])
            y_labels.append(targets_for_seq[i + self.seq_len]) # Target for the candle *after* the sequence

        X_seq = np.array(X_sequences)
        y_aligned = np.array(y_labels)
        
        if X_seq.shape[0] == 0 or y_aligned.shape[0] == 0:
            raise ValueError(f"Insufficient data to create sequences for TemporalCNN. X_seq shape: {X_seq.shape}, y_aligned shape: {y_aligned.shape}")

        self.model = Sequential([
            Conv1D(filters=128, kernel_size=3, activation='relu', input_shape=(self.seq_len, self.num_features)), # Increased filters
            MaxPooling1D(pool_size=2),
            Dropout(0.3), # Increased dropout
            Conv1D(filters=64, kernel_size=3, activation='relu'), # Reduced filters
            MaxPooling1D(pool_size=2),
            Dropout(0.3),
            Flatten(),
            Dense(100, activation='relu'),
            Dense(1, activation='sigmoid') # Binary classification
        ])

        self.model.compile(optimizer=Adam(learning_rate=0.001), loss='binary_crossentropy', metrics=['accuracy'])

        if len(X_seq) > 200:
            X_train, X_val, y_train, y_val = train_test_split(X_seq, y_aligned, test_size=0.15, random_state=42)
            self.model.fit(X_train, y_train, epochs=30, batch_size=64, validation_data=(X_val, y_val), verbose=0)
        else:
            self.model.fit(X_seq, y_aligned, epochs=30, batch_size=32, verbose=0)

    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        if self.model is None or self.num_features is None:
            return None

        if len(X_latest) < self.seq_len:
            return None
        
        X_scaled = self.preprocess_data(X_latest, fit=False)
        
        X_input = X_scaled[-self.seq_len:].reshape(1, self.seq_len, self.num_features)
        
        raw_prediction = self.model.predict(X_input, verbose=0)[0][0]
        
        return self.postprocess_predictions(raw_prediction)
