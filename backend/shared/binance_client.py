import asyncio
from binance import AsyncClient, BinanceSocketManager
from binance.enums import *
from typing import List, Dict, Any, Optional
import pandas as pd
from datetime import datetime, timedelta
import pytz

from backend.shared.utils import setup_logging, get_config, to_utc_datetime
from backend.shared.models import MarketData

logger = setup_logging('binance_client.py')
config = get_config()

class BinanceClientWrapper:
    def __init__(self):
        self.client: Optional[AsyncClient] = None
        self.socket_manager: Optional[BinanceSocketManager] = None
        self.api_key = config["BINANCE_API_KEY"]
        self.api_secret = config["BINANCE_API_SECRET"]
        self.testnet = config["BINANCE_TESTNET"]

    async def initialize(self):
        if not self.client:
            logger.info(f"Initializing Binance AsyncClient (Testnet: {self.testnet})...")
            # Binance API requires actual keys, even for testnet. Mocking isn't enough.
            if not self.api_key or not self.api_secret:
                logger.error("Binance API key or secret not provided. Trading functions will fail.")
                # Consider raising an error or running in a degraded 'read-only' mode
                raise ValueError("Binance API key/secret are required.")

            self.client = await AsyncClient.create(self.api_key, self.api_secret, testnet=self.testnet)
            self.socket_manager = BinanceSocketManager(self.client)
            logger.info("Binance AsyncClient and SocketManager initialized.")

    async def close(self):
        if self.client:
            logger.info("Closing Binance AsyncClient...")
            await self.client.close_connection()
            self.client = None
            self.socket_manager = None
            logger.info("Binance AsyncClient closed.")

    async def get_all_usdt_pairs(self) -> List[str]:
        await self.initialize()
        try:
            exchange_info = await self.client.get_exchange_info()
            usdt_pairs = [s['symbol'] for s in exchange_info['symbols']
                          if s['quoteAsset'] == 'USDT' and s['status'] == 'TRADING']
            logger.info(f"Found {len(usdt_pairs)} USDT trading pairs.")
            return usdt_pairs
        except Exception as e:
            logger.error(f"Error fetching USDT pairs: {e}")
            return []

    async def get_historical_klines(self, symbol: str, interval: str, start_str: str, end_str: Optional[str] = None) -> List[MarketData]:
        await self.initialize()
        klines_data = []
        try:
            # Fetch data in chunks to avoid rate limits or large single responses
            # Binance limits historical klines to 1000 per request.
            # This basic implementation fetches once; advanced would loop.
            klines = await self.client.get_historical_klines(symbol, interval, start_str, end_str)
            for kline in klines:
                md = MarketData(
                    symbol=symbol,
                    interval=interval,
                    open_time=to_utc_datetime(kline[0]),
                    open=float(kline[1]),
                    high=float(kline[2]),
                    low=float(kline[3]),
                    close=float(kline[4]),
                    volume=float(kline[5]),
                    close_time=to_utc_datetime(kline[6]),
                    quote_asset_volume=float(kline[7]),
                    number_of_trades=int(kline[8]),
                    taker_buy_base_asset_volume=float(kline[9]),
                    taker_buy_quote_asset_volume=float(kline[10])
                )
                klines_data.append(md)
            logger.info(f"Fetched {len(klines_data)} historical {interval} klines for {symbol} from {start_str} to {end_str or 'now'}.")
        except Exception as e:
            logger.error(f"Error fetching historical klines for {symbol} ({interval}, {start_str}): {e}")
        return klines_data

    async def get_recent_klines(self, symbol: str, interval: str, limit: int = 500) -> List[MarketData]:
        await self.initialize()
        klines_data = []
        try:
            klines = await self.client.get_klines(symbol=symbol, interval=interval, limit=limit)
            for kline in klines:
                md = MarketData(
                    symbol=symbol,
                    interval=interval,
                    open_time=to_utc_datetime(kline[0]),
                    open=float(kline[1]),
                    high=float(kline[2]),
                    low=float(kline[3]),
                    close=float(kline[4]),
                    volume=float(kline[5]),
                    close_time=to_utc_datetime(kline[6]),
                    quote_asset_volume=float(kline[7]),
                    number_of_trades=int(kline[8]),
                    taker_buy_base_asset_volume=float(kline[9]),
                    taker_buy_quote_asset_volume=float(kline[10])
                )
                klines_data.append(md)
            logger.debug(f"Fetched {len(klines_data)} recent {interval} klines for {symbol}.")
        except Exception as e:
            logger.error(f"Error fetching recent klines for {symbol} ({interval}): {e}")
        return klines_data

    async def get_symbol_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        await self.initialize()
        try:
            exchange_info = await self.client.get_exchange_info()
            for s in exchange_info['symbols']:
                if s['symbol'] == symbol:
                    return s
            return None
        except Exception as e:
            logger.error(f"Error fetching symbol info for {symbol}: {e}")
            return None

    async def get_current_price(self, symbol: str) -> Optional[float]:
        await self.initialize()
        try:
            ticker = await self.client.get_symbol_ticker(symbol=symbol)
            return float(ticker['price'])
        except Exception as e:
            logger.error(f"Error getting current price for {symbol}: {e}")
            return None

    async def get_account_balance(self) -> List[Dict[str, Any]]:
        await self.initialize()
        try:
            account_info = await self.client.get_account()
            balances = account_info['balances']
            logger.debug("Fetched account balances.")
            return balances
        except Exception as e:
            logger.error(f"Error fetching account balance: {e}")
            return []

    async def create_market_order(self, symbol: str, side: str, quantity: float) -> Optional[Dict[str, Any]]:
        await self.initialize()
        try:
            order = await self.client.order_market(symbol=symbol, side=side, quantity=quantity)
            logger.info(f"Created market {side} order for {quantity} {symbol}. Order ID: {order.get('orderId')}")
            return order
        except Exception as e:
            logger.error(f"Error creating market order for {symbol} (side={side}, qty={quantity}): {e}")
            return None

    async def create_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> Optional[Dict[str, Any]]:
        await self.initialize()
        try:
            order = await self.client.order_limit(symbol=symbol, side=side, quantity=quantity, price=f'{price:.8f}', timeInForce='GTC')
            logger.info(f"Created limit {side} order for {quantity} {symbol} at {price}. Order ID: {order.get('orderId')}")
            return order
        except Exception as e:
            logger.error(f"Error creating limit order for {symbol} (side={side}, qty={quantity}, price={price}): {e}")
            return None

    async def get_order_status(self, symbol: str, order_id: str) -> Optional[Dict[str, Any]]:
        await self.initialize()
        try:
            status = await self.client.get_order(symbol=symbol, orderId=order_id)
            return status
        except Exception as e:
            logger.error(f"Error getting order status for {symbol} (ID={order_id}): {e}")
            return None

    async def cancel_order(self, symbol: str, order_id: str) -> Optional[Dict[str, Any]]:
        await self.initialize()
        try:
            result = await self.client.cancel_order(symbol=symbol, orderId=order_id)
            logger.info(f"Cancelled order {order_id} for {symbol}.")
            return result
        except Exception as e:
            logger.error(f"Error cancelling order {order_id} for {symbol}: {e}")
            return None

    async def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        await self.initialize()
        try:
            open_orders = await self.client.get_open_orders(symbol=symbol)
            return open_orders
        except Exception as e:
            logger.error(f"Error getting open orders for {symbol or 'all symbols'}: {e}")
            return []

    async def start_kline_websocket(self, symbol: str, interval: str, callback):
        await self.initialize()
        logger.info(f"Starting kline websocket for {symbol} {interval}")
        # kline_socket returns a BinanceSocketManager.start_kline_socket listener
        # which manages the connection and calls the callback with new data
        # The returned `conn_key` can be used to stop the socket
        return self.socket_manager.start_kline_socket(symbol, callback, interval=interval)

    async def start_symbol_ticker_websocket(self, symbol: str, callback):
        await self.initialize()
        logger.info(f"Starting symbol ticker websocket for {symbol}")
        return self.socket_manager.start_symbol_ticker_socket(symbol, callback)

    async def start_user_data_websocket(self, callback):
        await self.initialize()
        logger.info("Starting user data websocket")
        return self.socket_manager.start_user_socket(callback)

    async def stop_socket(self, conn_key):
        if self.socket_manager and conn_key:
            self.socket_manager.stop_socket(conn_key)
            logger.info(f"Stopped websocket connection with key: {conn_key}")

    def normalize_price(self, symbol_info: Dict[str, Any], price: float) -> float:
        if not symbol_info: return price
        # Filter for PRICE_FILTER
        price_filter = next((f for f in symbol_info['filters'] if f['filterType'] == 'PRICE_FILTER'), None)
        if not price_filter:
            return price
        min_price = float(price_filter['minPrice'])
        tick_size = float(price_filter['tickSize'])
        # Ensure price is at least min_price and divisible by tick_size
        normalized_price = max(min_price, price)
        normalized_price = round(normalized_price / tick_size) * tick_size
        return normalized_price

    def normalize_quantity(self, symbol_info: Dict[str, Any], quantity: float) -> float:
        if not symbol_info: return quantity
        # Filter for LOT_SIZE
        lot_size_filter = next((f for f in symbol_info['filters'] if f['filterType'] == 'LOT_SIZE'), None)
        if not lot_size_filter:
            return quantity
        min_qty = float(lot_size_filter['minQty'])
        step_size = float(lot_size_filter['stepSize'])
        # Ensure quantity is at least min_qty and divisible by step_size
        normalized_quantity = max(min_qty, quantity)
        normalized_quantity = math.floor(normalized_quantity / step_size) * step_size # Use floor to ensure we don't exceed balance
        return normalized_quantity
