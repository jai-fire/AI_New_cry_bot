"""
Advanced Backtesting Engine
Supports multiple strategies, risk management, and performance metrics
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


@dataclass
class BacktestResult:
    """Backtesting results"""
    total_return: float
    annual_return: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    profit_factor: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    avg_win: float
    avg_loss: float
    equity_curve: List[float]
    trades: List[Dict[str, Any]]


class BacktestEngine:
    """Advanced backtesting engine"""
    
    def __init__(self, initial_capital: float = 10000.0, commission: float = 0.001, 
                 slippage: float = 0.0005, risk_per_trade: float = 0.01):
        self.initial_capital = initial_capital
        self.commission = commission
        self.slippage = slippage
        self.risk_per_trade = risk_per_trade
        
    def backtest(self, df: pd.DataFrame, signals: pd.Series, 
                 stop_loss_pct: float = 0.02, take_profit_pct: float = 0.03) -> BacktestResult:
        """
        Run backtest on historical data with signals
        
        Args:
            df: DataFrame with OHLCV data
            signals: Series with BUY (1), SELL (-1), HOLD (0) signals
            stop_loss_pct: Stop loss percentage
            take_profit_pct: Take profit percentage
        """
        
        equity = self.initial_capital
        position = None
        trades = []
        equity_curve = [equity]
        
        for i in range(len(df)):
            current_price = df['close'].iloc[i]
            signal = signals.iloc[i] if i < len(signals) else 0
            
            # Close position if take profit or stop loss hit
            if position:
                high = df['high'].iloc[i]
                low = df['low'].iloc[i]
                
                # Take profit
                if high >= position['entry_price'] * (1 + take_profit_pct):
                    exit_price = position['entry_price'] * (1 + take_profit_pct)
                    pnl = self._calculate_pnl(position, exit_price)
                    trades.append({
                        'entry_price': position['entry_price'],
                        'exit_price': exit_price,
                        'quantity': position['quantity'],
                        'pnl': pnl,
                        'return': pnl / (position['entry_price'] * position['quantity']),
                        'exit_reason': 'take_profit'
                    })
                    equity += pnl
                    position = None
                
                # Stop loss
                elif low <= position['entry_price'] * (1 - stop_loss_pct):
                    exit_price = position['entry_price'] * (1 - stop_loss_pct)
                    pnl = self._calculate_pnl(position, exit_price)
                    trades.append({
                        'entry_price': position['entry_price'],
                        'exit_price': exit_price,
                        'quantity': position['quantity'],
                        'pnl': pnl,
                        'return': pnl / (position['entry_price'] * position['quantity']),
                        'exit_reason': 'stop_loss'
                    })
                    equity += pnl
                    position = None
            
            # Enter position on BUY signal
            if signal == 1 and not position:
                entry_price = current_price * (1 + self.slippage)
                quantity = self._calculate_position_size(equity, entry_price)
                position = {
                    'entry_price': entry_price,
                    'quantity': quantity,
                    'entry_time': i
                }
            
            # Exit position on SELL signal
            elif signal == -1 and position:
                exit_price = current_price * (1 - self.slippage)
                pnl = self._calculate_pnl(position, exit_price)
                trades.append({
                    'entry_price': position['entry_price'],
                    'exit_price': exit_price,
                    'quantity': position['quantity'],
                    'pnl': pnl,
                    'return': pnl / (position['entry_price'] * position['quantity']),
                    'exit_reason': 'signal'
                })
                equity += pnl
                position = None
            
            equity_curve.append(equity)
        
        # Close remaining position
        if position:
            exit_price = df['close'].iloc[-1]
            pnl = self._calculate_pnl(position, exit_price)
            trades.append({
                'entry_price': position['entry_price'],
                'exit_price': exit_price,
                'quantity': position['quantity'],
                'pnl': pnl,
                'return': pnl / (position['entry_price'] * position['quantity']),
                'exit_reason': 'end_of_period'
            })
            equity += pnl
            equity_curve.append(equity)
        
        # Calculate metrics
        return self._calculate_metrics(equity_curve, trades, df)
    
    def _calculate_position_size(self, equity: float, entry_price: float) -> float:
        """Calculate position size based on risk"""
        risk_amount = equity * self.risk_per_trade
        quantity = risk_amount / entry_price
        return quantity
    
    def _calculate_pnl(self, position: Dict, exit_price: float) -> float:
        """Calculate profit/loss"""
        gross_pnl = (exit_price - position['entry_price']) * position['quantity']
        commission_cost = position['entry_price'] * position['quantity'] * self.commission
        commission_cost += exit_price * position['quantity'] * self.commission
        return gross_pnl - commission_cost
    
    def _calculate_metrics(self, equity_curve: List[float], trades: List[Dict], 
                          df: pd.DataFrame) -> BacktestResult:
        """Calculate performance metrics"""
        
        equity_array = np.array(equity_curve)
        returns = np.diff(equity_array) / equity_array[:-1]
        
        # Total return
        total_return = (equity_curve[-1] - self.initial_capital) / self.initial_capital
        
        # Annual return
        days = len(df) / 252  # Assuming daily data
        annual_return = (1 + total_return) ** (1 / days) - 1 if days > 0 else 0
        
        # Sharpe ratio
        sharpe_ratio = np.sqrt(252) * np.mean(returns) / np.std(returns) if np.std(returns) > 0 else 0
        
        # Max drawdown
        cumulative = np.cumprod(1 + returns)
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = np.min(drawdown) if len(drawdown) > 0 else 0
        
        # Trade statistics
        if trades:
            winning_trades = [t for t in trades if t['pnl'] > 0]
            losing_trades = [t for t in trades if t['pnl'] < 0]
            
            win_rate = len(winning_trades) / len(trades) if trades else 0
            profit_factor = sum(t['pnl'] for t in winning_trades) / abs(sum(t['pnl'] for t in losing_trades)) if losing_trades else 0
            avg_win = np.mean([t['pnl'] for t in winning_trades]) if winning_trades else 0
            avg_loss = np.mean([t['pnl'] for t in losing_trades]) if losing_trades else 0
        else:
            win_rate = 0
            profit_factor = 0
            avg_win = 0
            avg_loss = 0
            winning_trades = []
            losing_trades = []
        
        return BacktestResult(
            total_return=total_return,
            annual_return=annual_return,
            sharpe_ratio=sharpe_ratio,
            max_drawdown=max_drawdown,
            win_rate=win_rate,
            profit_factor=profit_factor,
            total_trades=len(trades),
            winning_trades=len(winning_trades),
            losing_trades=len(losing_trades),
            avg_win=avg_win,
            avg_loss=avg_loss,
            equity_curve=equity_curve,
            trades=trades
        )
    
    def optimize_parameters(self, df: pd.DataFrame, signals_func, 
                           param_ranges: Dict[str, Tuple[float, float]]) -> Dict[str, Any]:
        """Optimize trading parameters using grid search"""
        
        best_sharpe = -np.inf
        best_params = {}
        results = []
        
        # Simple grid search
        param_names = list(param_ranges.keys())
        param_values = [np.linspace(v[0], v[1], 5) for v in param_ranges.values()]
        
        from itertools import product
        
        for params in product(*param_values):
            param_dict = dict(zip(param_names, params))
            signals = signals_func(**param_dict)
            result = self.backtest(df, signals)
            
            results.append({
                'params': param_dict,
                'sharpe_ratio': result.sharpe_ratio,
                'total_return': result.total_return,
                'max_drawdown': result.max_drawdown
            })
            
            if result.sharpe_ratio > best_sharpe:
                best_sharpe = result.sharpe_ratio
                best_params = param_dict
        
        logger.info(f"Best parameters: {best_params} (Sharpe: {best_sharpe:.4f})")
        return {'best_params': best_params, 'best_sharpe': best_sharpe, 'all_results': results}
