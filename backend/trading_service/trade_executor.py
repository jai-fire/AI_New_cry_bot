"""
Advanced Trade Executor with Risk Management
Executes trades with real-time risk management and profit optimization
"""
import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import numpy as np
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class Trade:
    """Trade data structure"""
    symbol: str
    side: str  # BUY or SELL
    entry_price: float
    quantity: float
    entry_time: datetime
    stop_loss: float
    take_profit: float
    status: str = "OPEN"  # OPEN, CLOSED, CANCELLED
    exit_price: Optional[float] = None
    exit_time: Optional[datetime] = None
    pnl: float = 0.0
    pnl_percent: float = 0.0


class RiskManager:
    """Risk management system"""
    
    def __init__(self, max_risk_per_trade: float = 0.01, 
                 max_daily_loss: float = 0.05,
                 max_positions: int = 6):
        self.max_risk_per_trade = max_risk_per_trade
        self.max_daily_loss = max_daily_loss
        self.max_positions = max_positions
        self.daily_loss = 0.0
        self.open_positions = []
        
    def can_open_position(self, account_balance: float) -> bool:
        """Check if can open new position"""
        if len(self.open_positions) >= self.max_positions:
            logger.warning(f"Max positions ({self.max_positions}) reached")
            return False
        
        if self.daily_loss >= account_balance * self.max_daily_loss:
            logger.warning(f"Daily loss limit ({self.max_daily_loss*100}%) reached")
            return False
        
        return True
    
    def calculate_position_size(self, account_balance: float, 
                               entry_price: float, 
                               stop_loss: float) -> float:
        """Calculate position size using Kelly Criterion"""
        risk_amount = account_balance * self.max_risk_per_trade
        price_diff = abs(entry_price - stop_loss)
        
        if price_diff == 0:
            return 0
        
        quantity = risk_amount / price_diff
        return quantity
    
    def calculate_stops(self, entry_price: float, atr: float, 
                       side: str) -> tuple:
        """Calculate stop loss and take profit"""
        if side == "BUY":
            stop_loss = entry_price - (2 * atr)
            take_profit = entry_price + (3 * atr)
        else:  # SELL
            stop_loss = entry_price + (2 * atr)
            take_profit = entry_price - (3 * atr)
        
        return stop_loss, take_profit
    
    def update_daily_loss(self, pnl: float):
        """Update daily loss tracking"""
        if pnl < 0:
            self.daily_loss += abs(pnl)
    
    def reset_daily_loss(self):
        """Reset daily loss at end of day"""
        self.daily_loss = 0.0


class TradeExecutor:
    """Main trade execution engine"""
    
    def __init__(self, exchange, db_manager, config_manager):
        self.exchange = exchange
        self.db_manager = db_manager
        self.config_manager = config_manager
        self.risk_manager = RiskManager(
            max_risk_per_trade=config_manager.get_trading_config().risk_per_trade,
            max_daily_loss=config_manager.get_trading_config().max_daily_loss,
            max_positions=config_manager.get_trading_config().max_positions
        )
        self.open_trades: Dict[str, Trade] = {}
        self.trade_history: List[Trade] = []
        
    async def execute_trade(self, symbol: str, signal: str, 
                           confidence: float, current_price: float,
                           atr: float) -> Optional[Trade]:
        """Execute trade based on signal"""
        try:
            # Get account balance
            balance = await self.exchange.get_account_balance()
            account_balance = sum(b['free'] for b in balance if b['asset'] == 'USDT')
            
            # Check risk management
            if not self.risk_manager.can_open_position(account_balance):
                logger.warning(f"Cannot open position for {symbol}")
                return None
            
            # Only trade if confidence is high enough
            if confidence < self.config_manager.get_model_config().confidence_threshold:
                logger.info(f"Confidence {confidence} below threshold for {symbol}")
                return None
            
            # Calculate position size
            quantity = self.risk_manager.calculate_position_size(
                account_balance, current_price, atr
            )
            
            if quantity <= 0:
                logger.warning(f"Invalid position size for {symbol}")
                return None
            
            # Calculate stops
            stop_loss, take_profit = self.risk_manager.calculate_stops(
                current_price, atr, signal
            )
            
            # Place order
            if signal == "BUY":
                order = await self.exchange.create_market_order(
                    symbol, "BUY", quantity
                )
            else:  # SELL
                order = await self.exchange.create_market_order(
                    symbol, "SELL", quantity
                )
            
            if not order:
                logger.error(f"Failed to place order for {symbol}")
                return None
            
            # Create trade object
            trade = Trade(
                symbol=symbol,
                side=signal,
                entry_price=current_price,
                quantity=quantity,
                entry_time=datetime.now(),
                stop_loss=stop_loss,
                take_profit=take_profit
            )
            
            # Store trade
            self.open_trades[symbol] = trade
            
            # Log trade
            logger.info(f"Trade executed: {signal} {quantity} {symbol} @ {current_price}")
            
            # Save to database
            await self.db_manager.save_trade(trade)
            
            return trade
            
        except Exception as e:
            logger.error(f"Error executing trade: {e}")
            return None
    
    async def check_stop_loss_take_profit(self):
        """Check and close trades at stop loss or take profit"""
        try:
            for symbol, trade in list(self.open_trades.items()):
                # Get current price
                current_price = await self.exchange.get_current_price(symbol)
                
                if not current_price:
                    continue
                
                should_close = False
                close_reason = ""
                
                if trade.side == "BUY":
                    if current_price <= trade.stop_loss:
                        should_close = True
                        close_reason = "STOP_LOSS"
                    elif current_price >= trade.take_profit:
                        should_close = True
                        close_reason = "TAKE_PROFIT"
                else:  # SELL
                    if current_price >= trade.stop_loss:
                        should_close = True
                        close_reason = "STOP_LOSS"
                    elif current_price <= trade.take_profit:
                        should_close = True
                        close_reason = "TAKE_PROFIT"
                
                if should_close:
                    await self.close_trade(symbol, current_price, close_reason)
        
        except Exception as e:
            logger.error(f"Error checking stops: {e}")
    
    async def close_trade(self, symbol: str, exit_price: float, 
                         reason: str = "MANUAL"):
        """Close a trade"""
        try:
            if symbol not in self.open_trades:
                return
            
            trade = self.open_trades[symbol]
            
            # Calculate P&L
            if trade.side == "BUY":
                pnl = (exit_price - trade.entry_price) * trade.quantity
            else:  # SELL
                pnl = (trade.entry_price - exit_price) * trade.quantity
            
            pnl_percent = (pnl / (trade.entry_price * trade.quantity)) * 100
            
            # Update trade
            trade.exit_price = exit_price
            trade.exit_time = datetime.now()
            trade.pnl = pnl
            trade.pnl_percent = pnl_percent
            trade.status = "CLOSED"
            
            # Update risk manager
            self.risk_manager.update_daily_loss(pnl)
            
            # Move to history
            self.trade_history.append(trade)
            del self.open_trades[symbol]
            
            # Log trade
            logger.info(f"Trade closed: {symbol} P&L: ${pnl:.2f} ({pnl_percent:.2f}%) - {reason}")
            
            # Save to database
            await self.db_manager.update_trade(trade)
            
        except Exception as e:
            logger.error(f"Error closing trade: {e}")
    
    async def get_open_trades(self) -> List[Trade]:
        """Get all open trades"""
        return list(self.open_trades.values())
    
    async def get_trade_history(self, limit: int = 100) -> List[Trade]:
        """Get trade history"""
        return self.trade_history[-limit:]
    
    def get_trading_stats(self) -> Dict[str, Any]:
        """Calculate trading statistics"""
        if not self.trade_history:
            return {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'total_pnl': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'profit_factor': 0
            }
        
        winning_trades = [t for t in self.trade_history if t.pnl > 0]
        losing_trades = [t for t in self.trade_history if t.pnl < 0]
        
        total_pnl = sum(t.pnl for t in self.trade_history)
        win_rate = len(winning_trades) / len(self.trade_history) if self.trade_history else 0
        
        avg_win = np.mean([t.pnl for t in winning_trades]) if winning_trades else 0
        avg_loss = np.mean([t.pnl for t in losing_trades]) if losing_trades else 0
        
        profit_factor = abs(sum(t.pnl for t in winning_trades) / 
                           sum(t.pnl for t in losing_trades)) if losing_trades else 0
        
        return {
            'total_trades': len(self.trade_history),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor
        }
