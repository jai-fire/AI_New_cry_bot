"""
Multi-Exchange Factory - Unified interface for multiple exchanges
Supports: Binance, Coinbase, Kraken, Bybit, OKX, KuCoin
"""
import os
import logging
from typing import Optional, List, Dict, Any
from abc import ABC, abstractmethod
from datetime import datetime

try:
    import ccxt.async_support as ccxt
except ImportError:
    import ccxt

logger = logging.getLogger(__name__)


class BaseExchangeAdapter(ABC):
    """Abstract base class for exchange adapters"""
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = False):
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet
        self.exchange = None
        
    @abstractmethod
    async def initialize(self):
        """Initialize exchange connection"""
        pass
    
    @abstractmethod
    async def get_all_usdt_pairs(self) -> List[str]:
        """Get all USDT trading pairs"""
        pass
    
    @abstractmethod
    async def get_historical_klines(self, symbol: str, interval: str, start_str: str, limit: int = 1000) -> List[Dict]:
        """Fetch historical OHLCV data"""
        pass
    
    @abstractmethod
    async def create_market_order(self, symbol: str, side: str, quantity: float) -> Optional[Dict]:
        """Create market order"""
        pass
    
    @abstractmethod
    async def create_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> Optional[Dict]:
        """Create limit order"""
        pass
    
    @abstractmethod
    async def get_account_balance(self) -> List[Dict]:
        """Get account balances"""
        pass
    
    @abstractmethod
    async def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current market price"""
        pass
    
    async def close(self):
        """Close exchange connection"""
        if self.exchange:
            await self.exchange.close()


class BinanceAdapter(BaseExchangeAdapter):
    """Binance exchange adapter using CCXT"""
    
    async def initialize(self):
        self.exchange = ccxt.binance({
            'apiKey': self.api_key,
            'secret': self.api_secret,
            'enableRateLimit': True,
            'options': {'defaultType': 'spot'}
        })
        if self.testnet:
            self.exchange.set_sandbox_mode(True)
        await self.exchange.load_markets()
        logger.info("Binance adapter initialized")
    
    async def get_all_usdt_pairs(self) -> List[str]:
        markets = await self.exchange.fetch_markets()
        return [m['symbol'] for m in markets if m['quote'] == 'USDT' and m['active']]
    
    async def get_historical_klines(self, symbol: str, interval: str, start_str: str, limit: int = 1000) -> List[Dict]:
        ohlcv = await self.exchange.fetch_ohlcv(symbol, interval, limit=limit)
        return [{'timestamp': candle[0], 'open': candle[1], 'high': candle[2], 
                 'low': candle[3], 'close': candle[4], 'volume': candle[5]} for candle in ohlcv]
    
    async def create_market_order(self, symbol: str, side: str, quantity: float) -> Optional[Dict]:
        return await self.exchange.create_market_order(symbol, side.lower(), quantity)
    
    async def create_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> Optional[Dict]:
        return await self.exchange.create_limit_order(symbol, side.lower(), quantity, price)
    
    async def get_account_balance(self) -> List[Dict]:
        balance = await self.exchange.fetch_balance()
        return [{'asset': k, 'free': v['free'], 'locked': v['used']} 
                for k, v in balance['total'].items() if v['total'] > 0]
    
    async def get_current_price(self, symbol: str) -> Optional[float]:
        ticker = await self.exchange.fetch_ticker(symbol)
        return ticker['last']


class CoinbaseAdapter(BaseExchangeAdapter):
    """Coinbase Pro exchange adapter"""
    
    async def initialize(self):
        self.exchange = ccxt.coinbasepro({
            'apiKey': self.api_key,
            'secret': self.api_secret,
            'enableRateLimit': True
        })
        await self.exchange.load_markets()
        logger.info("Coinbase adapter initialized")
    
    async def get_all_usdt_pairs(self) -> List[str]:
        markets = await self.exchange.fetch_markets()
        return [m['symbol'] for m in markets if m['quote'] in ['USD', 'USDT'] and m['active']]
    
    async def get_historical_klines(self, symbol: str, interval: str, start_str: str, limit: int = 1000) -> List[Dict]:
        ohlcv = await self.exchange.fetch_ohlcv(symbol, interval, limit=limit)
        return [{'timestamp': candle[0], 'open': candle[1], 'high': candle[2],
                 'low': candle[3], 'close': candle[4], 'volume': candle[5]} for candle in ohlcv]
    
    async def create_market_order(self, symbol: str, side: str, quantity: float) -> Optional[Dict]:
        return await self.exchange.create_market_order(symbol, side.lower(), quantity)
    
    async def create_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> Optional[Dict]:
        return await self.exchange.create_limit_order(symbol, side.lower(), quantity, price)
    
    async def get_account_balance(self) -> List[Dict]:
        balance = await self.exchange.fetch_balance()
        return [{'asset': k, 'free': v['free'], 'locked': v['used']}
                for k, v in balance['total'].items() if v['total'] > 0]
    
    async def get_current_price(self, symbol: str) -> Optional[float]:
        ticker = await self.exchange.fetch_ticker(symbol)
        return ticker['last']


class KrakenAdapter(BaseExchangeAdapter):
    """Kraken exchange adapter"""
    
    async def initialize(self):
        self.exchange = ccxt.kraken({
            'apiKey': self.api_key,
            'secret': self.api_secret,
            'enableRateLimit': True
        })
        await self.exchange.load_markets()
        logger.info("Kraken adapter initialized")
    
    async def get_all_usdt_pairs(self) -> List[str]:
        markets = await self.exchange.fetch_markets()
        return [m['symbol'] for m in markets if m['quote'] in ['USD', 'USDT'] and m['active']]
    
    async def get_historical_klines(self, symbol: str, interval: str, start_str: str, limit: int = 1000) -> List[Dict]:
        ohlcv = await self.exchange.fetch_ohlcv(symbol, interval, limit=limit)
        return [{'timestamp': candle[0], 'open': candle[1], 'high': candle[2],
                 'low': candle[3], 'close': candle[4], 'volume': candle[5]} for candle in ohlcv]
    
    async def create_market_order(self, symbol: str, side: str, quantity: float) -> Optional[Dict]:
        return await self.exchange.create_market_order(symbol, side.lower(), quantity)
    
    async def create_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> Optional[Dict]:
        return await self.exchange.create_limit_order(symbol, side.lower(), quantity, price)
    
    async def get_account_balance(self) -> List[Dict]:
        balance = await self.exchange.fetch_balance()
        return [{'asset': k, 'free': v['free'], 'locked': v['used']}
                for k, v in balance['total'].items() if v['total'] > 0]
    
    async def get_current_price(self, symbol: str) -> Optional[float]:
        ticker = await self.exchange.fetch_ticker(symbol)
        return ticker['last']


class BybitAdapter(BaseExchangeAdapter):
    """Bybit exchange adapter - supports spot and futures"""
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = False, market_type: str = 'spot'):
        super().__init__(api_key, api_secret, testnet)
        self.market_type = market_type
    
    async def initialize(self):
        self.exchange = ccxt.bybit({
            'apiKey': self.api_key,
            'secret': self.api_secret,
            'enableRateLimit': True,
            'options': {'defaultType': self.market_type}
        })
        if self.testnet:
            self.exchange.set_sandbox_mode(True)
        await self.exchange.load_markets()
        logger.info(f"Bybit adapter initialized ({self.market_type})")
    
    async def get_all_usdt_pairs(self) -> List[str]:
        markets = await self.exchange.fetch_markets()
        return [m['symbol'] for m in markets if m['quote'] == 'USDT' and m['active']]
    
    async def get_historical_klines(self, symbol: str, interval: str, start_str: str, limit: int = 1000) -> List[Dict]:
        ohlcv = await self.exchange.fetch_ohlcv(symbol, interval, limit=limit)
        return [{'timestamp': candle[0], 'open': candle[1], 'high': candle[2],
                 'low': candle[3], 'close': candle[4], 'volume': candle[5]} for candle in ohlcv]
    
    async def create_market_order(self, symbol: str, side: str, quantity: float) -> Optional[Dict]:
        return await self.exchange.create_market_order(symbol, side.lower(), quantity)
    
    async def create_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> Optional[Dict]:
        return await self.exchange.create_limit_order(symbol, side.lower(), quantity, price)
    
    async def get_account_balance(self) -> List[Dict]:
        balance = await self.exchange.fetch_balance()
        return [{'asset': k, 'free': v['free'], 'locked': v['used']}
                for k, v in balance['total'].items() if v['total'] > 0]
    
    async def get_current_price(self, symbol: str) -> Optional[float]:
        ticker = await self.exchange.fetch_ticker(symbol)
        return ticker['last']


class ExchangeFactory:
    """Factory class to create exchange adapters"""
    
    SUPPORTED_EXCHANGES = {
        'binance': BinanceAdapter,
        'coinbase': CoinbaseAdapter,
        'kraken': KrakenAdapter,
        'bybit': BybitAdapter
    }
    
    @staticmethod
    def create_exchange(exchange_name: str, api_key: str, api_secret: str, 
                       testnet: bool = False, **kwargs) -> BaseExchangeAdapter:
        """
        Create an exchange adapter instance
        
        Args:
            exchange_name: Name of the exchange (binance, coinbase, kraken, bybit)
            api_key: API key
            api_secret: API secret
            testnet: Use testnet/sandbox mode
            **kwargs: Additional exchange-specific parameters
        """
        exchange_name = exchange_name.lower()
        
        if exchange_name not in ExchangeFactory.SUPPORTED_EXCHANGES:
            raise ValueError(f"Unsupported exchange: {exchange_name}. "
                           f"Supported: {list(ExchangeFactory.SUPPORTED_EXCHANGES.keys())}")
        
        adapter_class = ExchangeFactory.SUPPORTED_EXCHANGES[exchange_name]
        return adapter_class(api_key, api_secret, testnet, **kwargs)
    
    @staticmethod
    def get_supported_exchanges() -> List[str]:
        """Get list of supported exchanges"""
        return list(ExchangeFactory.SUPPORTED_EXCHANGES.keys())
