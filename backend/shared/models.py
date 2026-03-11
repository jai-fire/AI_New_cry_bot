from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict, Any

class MarketData(BaseModel):
    symbol: str
    interval: str
    open_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    close_time: datetime
    quote_asset_volume: float
    number_of_trades: int
    taker_buy_base_asset_volume: float
    taker_buy_quote_asset_volume: float

class FeatureData(BaseModel):
    symbol: str
    interval: str
    timestamp: datetime
    rsi: Optional[float]
    macdh: Optional[float]
    macds: Optional[float]
    macdi: Optional[float]
    ema20: Optional[float]
    ema50: Optional[float]
    ema200: Optional[float]
    bb_high: Optional[float]
    bb_low: Optional[float]
    bb_mid: Optional[float]
    atr: Optional[float]
    vwap: Optional[float]
    rolling_volatility: Optional[float]
    momentum: Optional[float]
    volume_spike_indicator: Optional[float]
    order_book_imbalance: Optional[float]
    bid_ask_spread: Optional[float]
    liquidity_depth: Optional[float]
    # Added for RL state
    balance_ratio: Optional[float] = 1.0 # Current balance / Initial balance

class ModelPrediction(BaseModel):
    symbol: str
    interval: str
    timestamp: datetime
    model_name: str
    probability_up: Optional[float]
    probability_down: Optional[float]
    expected_return: Optional[float]
    signal: Optional[str] # 'BUY', 'SELL', 'HOLD'
    # For autoencoder, add anomaly score
    anomaly_score: Optional[float] = None

class ModelWeight(BaseModel):
    model_name: str
    weight: float
    last_updated: Optional[datetime]

class Trade(BaseModel):
    trade_id: Optional[str] # Binance order ID
    symbol: str
    order_type: str
    side: str
    price: Optional[float]
    quantity: float
    executed_price: Optional[float]
    executed_qty: Optional[float]
    commission: Optional[float]
    commission_asset: Optional[str]
    status: str
    timestamp: datetime
    update_time: Optional[datetime]
    signal_source: Optional[str]
    strategy_params: Optional[Dict[str, Any]]
    stop_loss_price: Optional[float]
    take_profit_price: Optional[float]
    pnl_usd: Optional[float]

class PortfolioHistory(BaseModel):
    timestamp: datetime
    asset: str
    free_balance: float
    locked_balance: float
    usd_value: Optional[float]
    total_usd_equity: Optional[float]

class OpenPosition(BaseModel):
    symbol: str
    entry_price: float
    quantity: float
    side: str
    current_price: Optional[float]
    unrealized_pnl: Optional[float]
    stop_loss_price: Optional[float]
    take_profit_price: Optional[float]
    timestamp: Optional[datetime]
    trade_ids: Optional[List[str]]

class SystemLog(BaseModel):
    timestamp: datetime
    service_name: str
    level: str
    message: str
    details: Optional[Dict[str, Any]]
