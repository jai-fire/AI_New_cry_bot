"""
Advanced Attention-based Models for Time Series Prediction
Includes: Self-Attention, Multi-Head Attention, Temporal Attention
"""
import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from typing import Optional, Dict, Any, List
from .base_model import BaseModel
import logging

logger = logging.getLogger(__name__)


class SelfAttentionLayer(layers.Layer):
    """Self-attention mechanism for time series"""
    
    def __init__(self, d_model: int, **kwargs):
        super().__init__(**kwargs)
        self.d_model = d_model
        self.query_dense = layers.Dense(d_model)
        self.key_dense = layers.Dense(d_model)
        self.value_dense = layers.Dense(d_model)
        
    def call(self, inputs):
        query = self.query_dense(inputs)
        key = self.key_dense(inputs)
        value = self.value_dense(inputs)
        
        # Scaled dot-product attention
        matmul_qk = tf.matmul(query, key, transpose_b=True)
        dk = tf.cast(tf.shape(key)[-1], tf.float32)
        scaled_attention_logits = matmul_qk / tf.math.sqrt(dk)
        
        attention_weights = tf.nn.softmax(scaled_attention_logits, axis=-1)
        output = tf.matmul(attention_weights, value)
        
        return output, attention_weights


class TemporalAttentionModel(BaseModel):
    """Temporal Attention Network for price prediction"""
    
    def __init__(self, seq_len: int = 30, d_model: int = 64, num_heads: int = 4, 
                 scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler, feature_columns)
        self.seq_len = seq_len
        self.d_model = d_model
        self.num_heads = num_heads
        self.model = None
        
    def train(self, X: pd.DataFrame, y: pd.Series):
        """Train temporal attention model"""
        try:
            X_scaled = self.preprocess_data(X, fit=True)
            
            if len(X_scaled) < self.seq_len + 1:
                logger.warning(f"Not enough data for training. Need at least {self.seq_len + 1} samples")
                return
            
            # Create sequences
            X_seq, y_seq = [], []
            for i in range(len(X_scaled) - self.seq_len):
                X_seq.append(X_scaled[i:i + self.seq_len])
                y_seq.append(y.iloc[i + self.seq_len])
            
            X_seq = np.array(X_seq)
            y_seq = np.array(y_seq)
            
            n_features = X_seq.shape[2]
            
            # Build model with multi-head attention
            inputs = keras.Input(shape=(self.seq_len, n_features))
            
            # Multi-head attention
            attention_output = layers.MultiHeadAttention(
                num_heads=self.num_heads, 
                key_dim=self.d_model
            )(inputs, inputs)
            
            attention_output = layers.LayerNormalization(epsilon=1e-6)(attention_output)
            attention_output = layers.Dropout(0.2)(attention_output)
            
            # Feed-forward network
            ffn = layers.Dense(self.d_model * 2, activation='relu')(attention_output)
            ffn = layers.Dropout(0.2)(ffn)
            ffn = layers.Dense(self.d_model)(ffn)
            ffn = layers.LayerNormalization(epsilon=1e-6)(ffn)
            
            # Global pooling and output
            pooled = layers.GlobalAveragePooling1D()(ffn)
            dense1 = layers.Dense(64, activation='relu')(pooled)
            dense1 = layers.Dropout(0.3)(dense1)
            dense2 = layers.Dense(32, activation='relu')(dense1)
            outputs = layers.Dense(1, activation='linear')(dense2)
            
            self.model = keras.Model(inputs=inputs, outputs=outputs)
            self.model.compile(optimizer='adam', loss='mse', metrics=['mae'])
            
            # Train with early stopping
            early_stop = keras.callbacks.EarlyStopping(monitor='loss', patience=10, restore_best_weights=True)
            self.model.fit(X_seq, y_seq, epochs=100, batch_size=32, verbose=0, callbacks=[early_stop])
            
            logger.info("Temporal Attention model trained successfully")
            
        except Exception as e:
            logger.error(f"Error training Temporal Attention model: {e}")
            
    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        """Make prediction using temporal attention"""
        try:
            if self.model is None:
                return None
            
            X_scaled = self.preprocess_data(X_latest, fit=False)
            
            if len(X_scaled) < self.seq_len:
                return None
            
            X_seq = X_scaled[-self.seq_len:].reshape(1, self.seq_len, -1)
            prediction = self.model.predict(X_seq, verbose=0)[0][0]
            
            return {
                'expected_return': float(prediction),
                'probability_up': float(1 / (1 + np.exp(-prediction))),
                'probability_down': float(1 / (1 + np.exp(prediction))),
                'signal': 'BUY' if prediction > 0.002 else ('SELL' if prediction < -0.002 else 'HOLD')
            }
            
        except Exception as e:
            logger.error(f"Error in Temporal Attention prediction: {e}")
            return None


class WaveNetModel(BaseModel):
    """WaveNet-inspired model with dilated causal convolutions"""
    
    def __init__(self, seq_len: int = 30, num_filters: int = 32, 
                 scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler, feature_columns)
        self.seq_len = seq_len
        self.num_filters = num_filters
        self.model = None
        
    def train(self, X: pd.DataFrame, y: pd.Series):
        """Train WaveNet model"""
        try:
            X_scaled = self.preprocess_data(X, fit=True)
            
            if len(X_scaled) < self.seq_len + 1:
                return
            
            X_seq, y_seq = [], []
            for i in range(len(X_scaled) - self.seq_len):
                X_seq.append(X_scaled[i:i + self.seq_len])
                y_seq.append(y.iloc[i + self.seq_len])
            
            X_seq = np.array(X_seq)
            y_seq = np.array(y_seq)
            n_features = X_seq.shape[2]
            
            # Build WaveNet architecture
            inputs = keras.Input(shape=(self.seq_len, n_features))
            x = inputs
            
            # Dilated causal convolutions
            for dilation_rate in [1, 2, 4, 8, 16]:
                conv = layers.Conv1D(
                    filters=self.num_filters,
                    kernel_size=2,
                    dilation_rate=dilation_rate,
                    padding='causal',
                    activation='relu'
                )(x)
                x = layers.Add()([x, layers.Conv1D(n_features, 1)(conv)])
            
            x = layers.GlobalAveragePooling1D()(x)
            x = layers.Dense(64, activation='relu')(x)
            x = layers.Dropout(0.3)(x)
            outputs = layers.Dense(1, activation='linear')(x)
            
            self.model = keras.Model(inputs=inputs, outputs=outputs)
            self.model.compile(optimizer='adam', loss='mse', metrics=['mae'])
            
            early_stop = keras.callbacks.EarlyStopping(monitor='loss', patience=10, restore_best_weights=True)
            self.model.fit(X_seq, y_seq, epochs=100, batch_size=32, verbose=0, callbacks=[early_stop])
            
            logger.info("WaveNet model trained successfully")
            
        except Exception as e:
            logger.error(f"Error training WaveNet model: {e}")
            
    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        """Make prediction using WaveNet"""
        try:
            if self.model is None:
                return None
            
            X_scaled = self.preprocess_data(X_latest, fit=False)
            
            if len(X_scaled) < self.seq_len:
                return None
            
            X_seq = X_scaled[-self.seq_len:].reshape(1, self.seq_len, -1)
            prediction = self.model.predict(X_seq, verbose=0)[0][0]
            
            return {
                'expected_return': float(prediction),
                'probability_up': float(1 / (1 + np.exp(-prediction))),
                'probability_down': float(1 / (1 + np.exp(prediction))),
                'signal': 'BUY' if prediction > 0.002 else ('SELL' if prediction < -0.002 else 'HOLD')
            }
            
        except Exception as e:
            logger.error(f"Error in WaveNet prediction: {e}")
            return None
