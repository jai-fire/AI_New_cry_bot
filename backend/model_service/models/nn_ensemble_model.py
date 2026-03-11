from tensorflow.keras.models import Sequential, Model
from tensorflow.keras.layers import Dense, Input, Dropout
from tensorflow.keras.optimizers import Adam
from sklearn.model_selection import train_test_split
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Tuple
import tensorflow as tf

from backend.model_service.models.base_model import BaseModel

class NeuralNetworkEnsembleModel(BaseModel):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.input_dim = None # Will be set during training

    def train(self, X: pd.DataFrame, y: pd.Series):
        # For this meta-model, X *should ideally* represent the *predictions* from other models,
        # not raw features. This means the `train_pipeline` would need to be adapted
        # to provide these predictions as features, or this model trains on historical predictions
        # fetched from the DB.
        # This current implementation simplifies by training on the same raw features as other models.
        # For a more advanced system, implement a data preparation step to feed historical predictions as input.
        # E.g., X could be: [model1_prob_up, model1_expected_return, ..., modelN_prob_up, ...]

        print("\nWARNING: NeuralNetworkEnsembleModel is currently training on raw features. For a true meta-ensemble, \n         it should be trained on the *predictions* of other models. This would require a dedicated \n         data preparation step to feed historical predictions as input.\n")

        # Ensure 'close' is dropped from X if present, as it's not a direct feature for this NN ensemble
        if 'close' in X.columns:
            X_processed_for_nn = X.drop(columns=['close'])
        else:
            X_processed_for_nn = X.copy()

        X_scaled = self.preprocess_data(X_processed_for_nn, fit=True) # Preprocess and fit scaler
        self.input_dim = X_scaled.shape[1]

        # Simple feed-forward neural network for ensemble
        self.model = Sequential([
            Input(shape=(self.input_dim,)),
            Dense(256, activation='relu'), # Increased units
            Dropout(0.4), # Increased dropout
            Dense(128, activation='relu'), # Increased units
            Dropout(0.4),
            Dense(64, activation='relu'),
            Dense(1, activation='sigmoid') # Binary classification for up/down
        ])

        self.model.compile(optimizer=Adam(learning_rate=0.0005), loss='binary_crossentropy', metrics=['accuracy']) # Adjusted learning rate

        if len(X_scaled) > 200: # Adjusted threshold for splitting
            X_train, X_val, y_train, y_val = train_test_split(X_scaled, y, test_size=0.15, random_state=42)
            self.model.fit(X_train, y_train, epochs=40, batch_size=128, validation_data=(X_val, y_val), verbose=0) # Increased epochs/batch_size
        else:
            self.model.fit(X_scaled, y, epochs=40, batch_size=64, verbose=0) 

    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        if self.model is None or self.input_dim is None:
            return None

        if X_latest.empty: return None
        
        # For meta-ensemble, X_latest should be one row of combined predictions from other models.
        # With current simplified training, it expects raw features.
        # So, we filter X_latest to match the features used in training, dropping 'close' if present.
        if 'close' in X_latest.columns: # Ensure 'close' is not passed to preprocess_data for this model
            X_latest_filtered = X_latest.drop(columns=['close'])
        else:
            X_latest_filtered = X_latest.copy()

        X_scaled = self.preprocess_data(X_latest_filtered, fit=False) 
        
        # The prediction takes the last scaled row. Reshape for single prediction.
        raw_prediction = self.model.predict(X_scaled[-1:].reshape(1, -1), verbose=0)[0][0] 
        
        return self.postprocess_predictions(raw_prediction)
