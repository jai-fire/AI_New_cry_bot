from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, Dense, Dropout, LayerNormalization
from tensorflow.keras.layers import MultiHeadAttention, GlobalAveragePooling1D 
from tensorflow.keras.optimizers import Adam
from sklearn.model_selection import train_test_split
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Tuple
import tensorflow as tf

from backend.model_service.models.base_model import BaseModel

# Helper function for Transformer Block
def transformer_block(inputs, head_size, num_heads, ff_dim, dropout=0.2):
    # Attention and Normalization
    x = LayerNormalization(epsilon=1e-6)(inputs)
    x = MultiHeadAttention(key_dim=head_size, num_heads=num_heads, dropout=dropout)(x, x)
    x = Dropout(dropout)(x)
    res = x + inputs # Add skip connection

    # Feed Forward Part
    x = LayerNormalization(epsilon=1e-6)(res)
    x = Dense(ff_dim, activation="relu")(x)
    x = Dropout(dropout)(x)
    x = Dense(inputs.shape[-1])(x) # Output must match input shape for skip connection for residual connection
    return x + res

class TransformerModel(BaseModel):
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
            raise ValueError(f"Insufficient data to create sequences for Transformer. X_seq shape: {X_seq.shape}, y_aligned shape: {y_aligned.shape}")

        # Transformer model architecture
        inputs = Input(shape=(self.seq_len, self.num_features))
        x = inputs

        # Two transformer blocks for more depth
        x = transformer_block(x, head_size=256, num_heads=8, ff_dim=512, dropout=0.3) # Increased head_size, num_heads, ff_dim, dropout
        x = transformer_block(x, head_size=256, num_heads=8, ff_dim=512, dropout=0.3)

        x = GlobalAveragePooling1D()(x) 
        x = Dropout(0.5)(x) # Increased dropout
        x = Dense(64, activation="relu")(x) # Increased units
        x = Dropout(0.5)(x)
        outputs = Dense(1, activation="sigmoid")(x) # Binary classification

        self.model = Model(inputs=inputs, outputs=outputs)
        self.model.compile(optimizer=Adam(learning_rate=0.0005), loss='binary_crossentropy', metrics=['accuracy']) # Adjusted learning rate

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
