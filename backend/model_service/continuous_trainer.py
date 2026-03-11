"""
Continuous Model Training System
Automatically retrains models with new market data for high accuracy
"""
import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

logger = logging.getLogger(__name__)


class ContinuousTrainer:
    """Continuous model training and optimization"""
    
    def __init__(self, db_manager, model_manager, config_manager):
        self.db_manager = db_manager
        self.model_manager = model_manager
        self.config_manager = config_manager
        self.training_history = []
        self.model_performance = {}
        
    async def get_training_data(self, symbol: str, interval: str, 
                               lookback_days: int = 30) -> tuple:
        """Get training data from database"""
        try:
            # Get market data
            end_date = datetime.now()
            start_date = end_date - timedelta(days=lookback_days)
            
            market_data = await self.db_manager.get_market_data(
                symbol, interval, start_date, end_date
            )
            
            # Get features
            features = await self.db_manager.get_features(
                symbol, interval, start_date, end_date
            )
            
            # Get labels (next candle direction)
            labels = []
            for i in range(len(market_data) - 1):
                current_close = market_data[i]['close']
                next_close = market_data[i + 1]['close']
                label = 1 if next_close > current_close else 0
                labels.append(label)
            
            # Remove last feature (no label)
            features = features[:-1]
            
            if len(features) < 10:
                logger.warning(f"Insufficient training data for {symbol}")
                return None, None
            
            X = np.array(features)
            y = np.array(labels)
            
            return X, y
            
        except Exception as e:
            logger.error(f"Error getting training data: {e}")
            return None, None
    
    async def train_model(self, model_name: str, symbol: str, 
                         interval: str, X: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
        """Train a single model"""
        try:
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            
            # Get model instance
            model = self.model_manager.get_model_instance(model_name)
            
            if not model:
                logger.error(f"Model {model_name} not found")
                return None
            
            # Train model
            logger.info(f"Training {model_name} for {symbol}...")
            model.train(pd.DataFrame(X_train), pd.Series(y_train))
            
            # Evaluate model
            predictions = []
            for x in X_test:
                pred = model.predict(pd.DataFrame([x]))
                if pred:
                    predictions.append(1 if pred.get('probability_up', 0.5) > 0.5 else 0)
                else:
                    predictions.append(0)
            
            predictions = np.array(predictions)
            
            # Calculate metrics
            accuracy = accuracy_score(y_test, predictions)
            precision = precision_score(y_test, predictions, zero_division=0)
            recall = recall_score(y_test, predictions, zero_division=0)
            f1 = f1_score(y_test, predictions, zero_division=0)
            
            metrics = {
                'model': model_name,
                'symbol': symbol,
                'interval': interval,
                'accuracy': accuracy,
                'precision': precision,
                'recall': recall,
                'f1_score': f1,
                'training_time': datetime.now().isoformat(),
                'samples': len(X_train)
            }
            
            logger.info(f"{model_name} - Accuracy: {accuracy:.4f}, F1: {f1:.4f}")
            
            # Save model
            await self.model_manager.save_model(model, symbol, interval, model_name)
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error training {model_name}: {e}")
            return None
    
    async def train_all_models(self, symbol: str, interval: str) -> List[Dict[str, Any]]:
        """Train all enabled models"""
        try:
            # Get training data
            X, y = await self.get_training_data(symbol, interval)
            
            if X is None or y is None:
                return []
            
            # Get enabled models
            enabled_models = self.config_manager.get_model_config().enabled_models
            
            results = []
            
            # Train each model
            for model_name in enabled_models:
                metrics = await self.train_model(model_name, symbol, interval, X, y)
                if metrics:
                    results.append(metrics)
                    self.model_performance[model_name] = metrics
            
            # Store training history
            self.training_history.append({
                'timestamp': datetime.now().isoformat(),
                'symbol': symbol,
                'interval': interval,
                'models_trained': len(results),
                'results': results
            })
            
            logger.info(f"Trained {len(results)} models for {symbol}")
            
            return results
            
        except Exception as e:
            logger.error(f"Error training all models: {e}")
            return []
    
    async def continuous_training_loop(self, symbols: List[str], 
                                      interval: str = '1h',
                                      retrain_interval_hours: int = 6):
        """Continuous training loop"""
        try:
            while True:
                logger.info("Starting continuous training cycle...")
                
                for symbol in symbols:
                    try:
                        await self.train_all_models(symbol, interval)
                    except Exception as e:
                        logger.error(f"Error training {symbol}: {e}")
                
                # Wait before next training
                wait_seconds = retrain_interval_hours * 3600
                logger.info(f"Next training in {retrain_interval_hours} hours")
                await asyncio.sleep(wait_seconds)
                
        except Exception as e:
            logger.error(f"Error in continuous training loop: {e}")
    
    def get_best_models(self, top_n: int = 5) -> List[Dict[str, Any]]:
        """Get best performing models"""
        if not self.model_performance:
            return []
        
        sorted_models = sorted(
            self.model_performance.items(),
            key=lambda x: x[1].get('f1_score', 0),
            reverse=True
        )
        
        return [
            {
                'model': name,
                **metrics
            }
            for name, metrics in sorted_models[:top_n]
        ]
    
    def get_training_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get training history"""
        return self.training_history[-limit:]
    
    async def optimize_model_weights(self, symbol: str, interval: str):
        """Optimize ensemble model weights based on performance"""
        try:
            # Get recent predictions and actual results
            predictions = await self.db_manager.get_model_predictions(
                symbol, interval, hours=24
            )
            
            if not predictions:
                logger.warning("No predictions found for weight optimization")
                return
            
            # Calculate accuracy for each model
            model_accuracies = {}
            
            for model_name in self.config_manager.get_model_config().enabled_models:
                model_preds = [p for p in predictions if p['model_name'] == model_name]
                
                if not model_preds:
                    continue
                
                correct = sum(1 for p in model_preds if p['signal'] == p['actual_signal'])
                accuracy = correct / len(model_preds) if model_preds else 0
                model_accuracies[model_name] = accuracy
            
            # Update weights
            total_accuracy = sum(model_accuracies.values())
            if total_accuracy > 0:
                new_weights = {
                    name: acc / total_accuracy 
                    for name, acc in model_accuracies.items()
                }
                
                # Save new weights
                await self.db_manager.save_model_weights(new_weights)
                logger.info(f"Updated model weights: {new_weights}")
            
        except Exception as e:
            logger.error(f"Error optimizing weights: {e}")
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get overall performance summary"""
        if not self.model_performance:
            return {}
        
        accuracies = [m.get('accuracy', 0) for m in self.model_performance.values()]
        f1_scores = [m.get('f1_score', 0) for m in self.model_performance.values()]
        
        return {
            'avg_accuracy': np.mean(accuracies) if accuracies else 0,
            'max_accuracy': np.max(accuracies) if accuracies else 0,
            'min_accuracy': np.min(accuracies) if accuracies else 0,
            'avg_f1_score': np.mean(f1_scores) if f1_scores else 0,
            'models_trained': len(self.model_performance),
            'last_training': self.training_history[-1]['timestamp'] if self.training_history else None
        }
