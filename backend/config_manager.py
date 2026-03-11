"""
Centralized Configuration Manager
Handles all settings, exchanges, models, and trading parameters
"""
import os
import json
import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from pathlib import Path
from dotenv import load_dotenv

logger = logging.getLogger(__name__)
load_dotenv()


@dataclass
class ExchangeConfig:
    """Exchange configuration"""
    name: str
    api_key: str
    api_secret: str
    testnet: bool = False
    market_type: str = 'spot'  # spot, futures, margin
    enabled: bool = True


@dataclass
class TradingConfig:
    """Trading parameters"""
    risk_per_trade: float = 0.01  # 1%
    max_positions: int = 6
    max_daily_loss: float = 0.05  # 5%
    stop_loss_multiplier: float = 2.0  # 2x ATR
    take_profit_multiplier: float = 3.0  # 3x ATR
    position_sizing: str = 'kelly'  # kelly, fixed, dynamic
    order_type: str = 'market'  # market, limit
    slippage_tolerance: float = 0.001  # 0.1%
    min_volume_usd: float = 1000.0
    max_leverage: float = 1.0  # 1x for spot, up to 10x for futures


@dataclass
class ModelConfig:
    """Model configuration"""
    enabled_models: List[str]
    ensemble_method: str = 'weighted_average'  # weighted_average, voting, stacking
    model_weights: Dict[str, float] = None
    retrain_interval_hours: int = 6
    confidence_threshold: float = 0.55
    use_meta_learning: bool = True
    use_transfer_learning: bool = True


@dataclass
class DataConfig:
    """Data collection configuration"""
    intervals: List[str] = None
    lookback_periods: Dict[str, int] = None
    feature_engineering_enabled: bool = True
    data_collection_interval_minutes: int = 5
    coin_scanner_interval_minutes: int = 5


class ConfigManager:
    """Centralized configuration management"""
    
    def __init__(self, config_file: str = '.kiro/config.json'):
        self.config_file = Path(config_file)
        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        self.config = self._load_config()
        
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file or environment"""
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                return json.load(f)
        
        # Default configuration
        return {
            'exchanges': self._get_default_exchanges(),
            'trading': asdict(TradingConfig()),
            'models': asdict(self._get_default_models()),
            'data': asdict(self._get_default_data()),
            'notifications': {
                'telegram_enabled': False,
                'telegram_token': os.getenv('TELEGRAM_TOKEN', ''),
                'telegram_chat_id': os.getenv('TELEGRAM_CHAT_ID', ''),
                'email_enabled': False,
                'email_address': os.getenv('EMAIL_ADDRESS', '')
            },
            'database': {
                'host': os.getenv('DB_HOST', 'localhost'),
                'port': int(os.getenv('DB_PORT', 5432)),
                'database': os.getenv('POSTGRES_DB', 'crypto_trading_db'),
                'user': os.getenv('POSTGRES_USER', 'user'),
                'password': os.getenv('POSTGRES_PASSWORD', 'password')
            },
            'backtesting': {
                'enabled': True,
                'initial_capital': 10000.0,
                'commission': 0.001,
                'slippage': 0.0005
            }
        }
    
    def _get_default_exchanges(self) -> List[Dict[str, Any]]:
        """Get default exchange configurations"""
        return [
            {
                'name': 'binance',
                'api_key': os.getenv('BINANCE_API_KEY', ''),
                'api_secret': os.getenv('BINANCE_API_SECRET', ''),
                'testnet': os.getenv('BINANCE_TESTNET', 'False').lower() == 'true',
                'market_type': 'spot',
                'enabled': True
            }
        ]
    
    def _get_default_models(self) -> ModelConfig:
        """Get default model configuration"""
        return ModelConfig(
            enabled_models=[
                'lstm', 'gru', 'transformer', 'attention',
                'xgboost', 'lightgbm', 'catboost',
                'random_forest', 'svm',
                'arima', 'garch',
                'wavenet', 'hybrid'
            ],
            ensemble_method='weighted_average',
            model_weights={
                'lstm': 0.12,
                'gru': 0.10,
                'transformer': 0.12,
                'attention': 0.10,
                'xgboost': 0.12,
                'lightgbm': 0.10,
                'catboost': 0.10,
                'random_forest': 0.08,
                'svm': 0.06,
                'arima': 0.05,
                'garch': 0.03,
                'wavenet': 0.04
            },
            retrain_interval_hours=6,
            confidence_threshold=0.55,
            use_meta_learning=True,
            use_transfer_learning=True
        )
    
    def _get_default_data(self) -> DataConfig:
        """Get default data configuration"""
        return DataConfig(
            intervals=['1m', '5m', '15m', '1h', '4h', '1d'],
            lookback_periods={
                '1m': 1440,
                '5m': 288,
                '15m': 96,
                '1h': 24,
                '4h': 6,
                '1d': 365
            },
            feature_engineering_enabled=True,
            data_collection_interval_minutes=5,
            coin_scanner_interval_minutes=5
        )
    
    def save_config(self):
        """Save configuration to file"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
        logger.info(f"Configuration saved to {self.config_file}")
    
    def get_exchange_config(self, exchange_name: str) -> Optional[Dict[str, Any]]:
        """Get specific exchange configuration"""
        for exchange in self.config.get('exchanges', []):
            if exchange['name'].lower() == exchange_name.lower():
                return exchange
        return None
    
    def add_exchange(self, exchange_config: Dict[str, Any]):
        """Add or update exchange configuration"""
        exchanges = self.config.get('exchanges', [])
        
        # Remove if exists
        exchanges = [e for e in exchanges if e['name'].lower() != exchange_config['name'].lower()]
        exchanges.append(exchange_config)
        
        self.config['exchanges'] = exchanges
        self.save_config()
        logger.info(f"Exchange {exchange_config['name']} configured")
    
    def get_trading_config(self) -> TradingConfig:
        """Get trading configuration"""
        return TradingConfig(**self.config.get('trading', {}))
    
    def update_trading_config(self, **kwargs):
        """Update trading configuration"""
        self.config['trading'].update(kwargs)
        self.save_config()
        logger.info("Trading configuration updated")
    
    def get_model_config(self) -> ModelConfig:
        """Get model configuration"""
        model_dict = self.config.get('models', {})
        return ModelConfig(**model_dict)
    
    def update_model_config(self, **kwargs):
        """Update model configuration"""
        self.config['models'].update(kwargs)
        self.save_config()
        logger.info("Model configuration updated")
    
    def get_data_config(self) -> DataConfig:
        """Get data configuration"""
        data_dict = self.config.get('data', {})
        return DataConfig(**data_dict)
    
    def update_data_config(self, **kwargs):
        """Update data configuration"""
        self.config['data'].update(kwargs)
        self.save_config()
        logger.info("Data configuration updated")
    
    def get_notification_config(self) -> Dict[str, Any]:
        """Get notification configuration"""
        return self.config.get('notifications', {})
    
    def update_notification_config(self, **kwargs):
        """Update notification configuration"""
        self.config['notifications'].update(kwargs)
        self.save_config()
        logger.info("Notification configuration updated")
    
    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration"""
        return self.config.get('database', {})
    
    def get_backtesting_config(self) -> Dict[str, Any]:
        """Get backtesting configuration"""
        return self.config.get('backtesting', {})
    
    def export_config(self, filepath: str):
        """Export configuration to file"""
        with open(filepath, 'w') as f:
            json.dump(self.config, f, indent=2)
        logger.info(f"Configuration exported to {filepath}")
    
    def import_config(self, filepath: str):
        """Import configuration from file"""
        with open(filepath, 'r') as f:
            self.config = json.load(f)
        self.save_config()
        logger.info(f"Configuration imported from {filepath}")
