"""
Advanced Ensemble with Stacking, Blending, and Meta-Learning
Maximizes prediction accuracy through sophisticated ensemble techniques
"""
import numpy as np
import pandas as pd
from typing import Optional, Dict, Any, List, Tuple
from sklearn.model_selection import cross_val_score
from sklearn.linear_model import Ridge
import logging

logger = logging.getLogger(__name__)


class StackingEnsemble:
    """Stacking ensemble - trains meta-model on base model predictions"""
    
    def __init__(self, base_models: Dict[str, Any], meta_model=None):
        self.base_models = base_models
        self.meta_model = meta_model or Ridge(alpha=1.0)
        self.meta_model_trained = False
        
    def fit(self, X: pd.DataFrame, y: pd.Series, validation_split: float = 0.2):
        """Train stacking ensemble"""
        try:
            n_samples = len(X)
            split_idx = int(n_samples * (1 - validation_split))
            
            X_train, X_val = X.iloc[:split_idx], X.iloc[split_idx:]
            y_train, y_val = y.iloc[:split_idx], y.iloc[split_idx:]
            
            # Train base models and generate meta-features
            meta_features_train = []
            meta_features_val = []
            
            for model_name, model in self.base_models.items():
                try:
                    logger.info(f"Training base model: {model_name}")
                    model.train(X_train, y_train)
                    
                    # Generate meta-features
                    train_preds = []
                    for idx in range(len(X_train)):
                        pred = model.predict(X_train.iloc[idx:idx+1])
                        if pred:
                            train_preds.append(pred.get('expected_return', 0))
                        else:
                            train_preds.append(0)
                    
                    val_preds = []
                    for idx in range(len(X_val)):
                        pred = model.predict(X_val.iloc[idx:idx+1])
                        if pred:
                            val_preds.append(pred.get('expected_return', 0))
                        else:
                            val_preds.append(0)
                    
                    meta_features_train.append(train_preds)
                    meta_features_val.append(val_preds)
                    
                except Exception as e:
                    logger.warning(f"Failed to train {model_name}: {e}")
            
            if not meta_features_train:
                logger.error("No base models trained successfully")
                return
            
            # Train meta-model
            X_meta_train = np.array(meta_features_train).T
            X_meta_val = np.array(meta_features_val).T
            
            self.meta_model.fit(X_meta_train, y_train)
            self.meta_model_trained = True
            
            # Evaluate
            score = self.meta_model.score(X_meta_val, y_val)
            logger.info(f"Stacking ensemble trained. Validation R²: {score:.4f}")
            
        except Exception as e:
            logger.error(f"Error training stacking ensemble: {e}")
    
    def predict(self, X: pd.DataFrame) -> Optional[Dict[str, Any]]:
        """Make prediction using stacking"""
        try:
            if not self.meta_model_trained:
                return None
            
            meta_features = []
            
            for model in self.base_models.values():
                pred = model.predict(X)
                if pred:
                    meta_features.append(pred.get('expected_return', 0))
                else:
                    meta_features.append(0)
            
            X_meta = np.array(meta_features).reshape(1, -1)
            prediction = self.meta_model.predict(X_meta)[0]
            
            return {
                'expected_return': float(prediction),
                'probability_up': float(1 / (1 + np.exp(-prediction))),
                'probability_down': float(1 / (1 + np.exp(prediction))),
                'signal': 'BUY' if prediction > 0.002 else ('SELL' if prediction < -0.002 else 'HOLD')
            }
            
        except Exception as e:
            logger.error(f"Error in stacking prediction: {e}")
            return None


class BlendingEnsemble:
    """Blending ensemble - simpler alternative to stacking"""
    
    def __init__(self, base_models: Dict[str, Any], weights: Optional[Dict[str, float]] = None):
        self.base_models = base_models
        self.weights = weights or {name: 1.0 / len(base_models) for name in base_models}
        
    def fit(self, X: pd.DataFrame, y: pd.Series):
        """Train base models"""
        try:
            for model_name, model in self.base_models.items():
                logger.info(f"Training base model: {model_name}")
                model.train(X, y)
                
        except Exception as e:
            logger.error(f"Error training blending ensemble: {e}")
    
    def predict(self, X: pd.DataFrame) -> Optional[Dict[str, Any]]:
        """Make blended prediction"""
        try:
            predictions = []
            total_weight = 0
            
            for model_name, model in self.base_models.items():
                pred = model.predict(X)
                if pred:
                    weight = self.weights.get(model_name, 1.0 / len(self.base_models))
                    predictions.append((pred, weight))
                    total_weight += weight
            
            if not predictions:
                return None
            
            # Weighted average
            weighted_return = sum(p[0].get('expected_return', 0) * p[1] for p in predictions) / total_weight
            weighted_prob_up = sum(p[0].get('probability_up', 0.5) * p[1] for p in predictions) / total_weight
            weighted_prob_down = sum(p[0].get('probability_down', 0.5) * p[1] for p in predictions) / total_weight
            
            return {
                'expected_return': float(weighted_return),
                'probability_up': float(weighted_prob_up),
                'probability_down': float(weighted_prob_down),
                'signal': 'BUY' if weighted_prob_up > 0.55 else ('SELL' if weighted_prob_down > 0.55 else 'HOLD')
            }
            
        except Exception as e:
            logger.error(f"Error in blending prediction: {e}")
            return None


class VotingEnsemble:
    """Voting ensemble - majority voting on signals"""
    
    def __init__(self, base_models: Dict[str, Any]):
        self.base_models = base_models
        
    def fit(self, X: pd.DataFrame, y: pd.Series):
        """Train base models"""
        try:
            for model_name, model in self.base_models.items():
                logger.info(f"Training base model: {model_name}")
                model.train(X, y)
                
        except Exception as e:
            logger.error(f"Error training voting ensemble: {e}")
    
    def predict(self, X: pd.DataFrame) -> Optional[Dict[str, Any]]:
        """Make prediction by voting"""
        try:
            signals = {'BUY': 0, 'SELL': 0, 'HOLD': 0}
            confidences = []
            
            for model in self.base_models.values():
                pred = model.predict(X)
                if pred:
                    signal = pred.get('signal', 'HOLD')
                    signals[signal] += 1
                    
                    # Calculate confidence
                    prob_up = pred.get('probability_up', 0.5)
                    prob_down = pred.get('probability_down', 0.5)
                    confidence = abs(prob_up - prob_down)
                    confidences.append(confidence)
            
            # Majority vote
            final_signal = max(signals, key=signals.get)
            avg_confidence = np.mean(confidences) if confidences else 0.5
            
            return {
                'expected_return': 0.0,
                'probability_up': 0.5 if final_signal == 'HOLD' else (0.7 if final_signal == 'BUY' else 0.3),
                'probability_down': 0.5 if final_signal == 'HOLD' else (0.3 if final_signal == 'BUY' else 0.7),
                'signal': final_signal,
                'confidence': float(avg_confidence),
                'votes': signals
            }
            
        except Exception as e:
            logger.error(f"Error in voting prediction: {e}")
            return None


class MetaLearningEnsemble:
    """Meta-learning ensemble - learns to select best models per context"""
    
    def __init__(self, base_models: Dict[str, Any], context_models: Optional[Dict[str, Any]] = None):
        self.base_models = base_models
        self.context_models = context_models or {}
        self.model_performance = {name: [] for name in base_models}
        
    def fit(self, X: pd.DataFrame, y: pd.Series, validation_split: float = 0.2):
        """Train base models and learn meta-parameters"""
        try:
            n_samples = len(X)
            split_idx = int(n_samples * (1 - validation_split))
            
            X_train, X_val = X.iloc[:split_idx], X.iloc[split_idx:]
            y_train, y_val = y.iloc[:split_idx], y.iloc[split_idx:]
            
            # Train base models
            for model_name, model in self.base_models.items():
                logger.info(f"Training base model: {model_name}")
                model.train(X_train, y_train)
                
                # Evaluate on validation set
                errors = []
                for idx in range(len(X_val)):
                    pred = model.predict(X_val.iloc[idx:idx+1])
                    if pred:
                        actual = y_val.iloc[idx]
                        predicted = pred.get('expected_return', 0)
                        error = abs(actual - predicted)
                        errors.append(error)
                
                avg_error = np.mean(errors) if errors else 1e6
                self.model_performance[model_name] = errors
                logger.info(f"{model_name} validation error: {avg_error:.6f}")
            
        except Exception as e:
            logger.error(f"Error training meta-learning ensemble: {e}")
    
    def predict(self, X: pd.DataFrame, context: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """Make prediction using meta-learned model selection"""
        try:
            # Get predictions from all models
            predictions = {}
            for model_name, model in self.base_models.items():
                pred = model.predict(X)
                if pred:
                    predictions[model_name] = pred
            
            if not predictions:
                return None
            
            # Select best models based on context and historical performance
            model_scores = {}
            for model_name, pred in predictions.items():
                # Base score from confidence
                confidence = abs(pred.get('probability_up', 0.5) - pred.get('probability_down', 0.5))
                
                # Adjust based on historical performance
                if self.model_performance[model_name]:
                    avg_error = np.mean(self.model_performance[model_name])
                    performance_score = 1.0 / (1.0 + avg_error)
                else:
                    performance_score = 0.5
                
                model_scores[model_name] = confidence * performance_score
            
            # Weighted ensemble using learned scores
            total_score = sum(model_scores.values())
            if total_score == 0:
                total_score = 1
            
            weighted_return = 0
            weighted_prob_up = 0
            weighted_prob_down = 0
            
            for model_name, pred in predictions.items():
                weight = model_scores[model_name] / total_score
                weighted_return += pred.get('expected_return', 0) * weight
                weighted_prob_up += pred.get('probability_up', 0.5) * weight
                weighted_prob_down += pred.get('probability_down', 0.5) * weight
            
            return {
                'expected_return': float(weighted_return),
                'probability_up': float(weighted_prob_up),
                'probability_down': float(weighted_prob_down),
                'signal': 'BUY' if weighted_prob_up > 0.55 else ('SELL' if weighted_prob_down > 0.55 else 'HOLD'),
                'model_scores': model_scores
            }
            
        except Exception as e:
            logger.error(f"Error in meta-learning prediction: {e}")
            return None
