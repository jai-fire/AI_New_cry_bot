"""
Profit Optimization System
Maximizes trading profits through position sizing and portfolio allocation
"""
import logging
from typing import Dict, List, Optional, Any
import numpy as np
from scipy.optimize import minimize

logger = logging.getLogger(__name__)


class ProfitOptimizer:
    """Optimize trading profits"""
    
    def __init__(self, db_manager, config_manager):
        self.db_manager = db_manager
        self.config_manager = config_manager
        
    def kelly_criterion(self, win_rate: float, avg_win: float, 
                       avg_loss: float) -> float:
        """Calculate Kelly Criterion for position sizing"""
        if avg_loss == 0:
            return 0
        
        # Kelly formula: f = (bp - q) / b
        # where b = avg_win/avg_loss, p = win_rate, q = 1 - win_rate
        b = avg_win / avg_loss if avg_loss != 0 else 0
        p = win_rate
        q = 1 - win_rate
        
        kelly = (b * p - q) / b if b != 0 else 0
        
        # Use fractional Kelly (25%) for safety
        return max(0, min(kelly * 0.25, 0.25))
    
    def calculate_optimal_position_size(self, account_balance: float,
                                       win_rate: float,
                                       avg_win: float,
                                       avg_loss: float,
                                       entry_price: float,
                                       stop_loss: float) -> float:
        """Calculate optimal position size using Kelly Criterion"""
        try:
            # Get Kelly percentage
            kelly_pct = self.kelly_criterion(win_rate, avg_win, avg_loss)
            
            if kelly_pct <= 0:
                # Use fixed risk if Kelly is invalid
                risk_amount = account_balance * self.config_manager.get_trading_config().risk_per_trade
            else:
                risk_amount = account_balance * kelly_pct
            
            # Calculate quantity
            price_diff = abs(entry_price - stop_loss)
            if price_diff == 0:
                return 0
            
            quantity = risk_amount / price_diff
            
            logger.info(f"Optimal position size: {quantity:.4f} (Kelly: {kelly_pct:.2%})")
            
            return quantity
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return 0
    
    def optimize_portfolio_allocation(self, symbols: List[str],
                                     predictions: Dict[str, Dict],
                                     account_balance: float) -> Dict[str, float]:
        """Optimize portfolio allocation across symbols"""
        try:
            # Get expected returns and volatilities
            expected_returns = []
            volatilities = []
            
            for symbol in symbols:
                if symbol not in predictions:
                    continue
                
                pred = predictions[symbol]
                expected_return = pred.get('expected_return', 0)
                confidence = pred.get('confidence', 0.5)
                
                expected_returns.append(expected_return * confidence)
                volatilities.append(1 - confidence)  # Inverse of confidence
            
            if not expected_returns:
                return {symbol: 1.0 / len(symbols) for symbol in symbols}
            
            # Optimize weights
            n_assets = len(symbols)
            
            def portfolio_variance(weights):
                return np.sum(np.array(volatilities) * weights ** 2)
            
            def negative_return(weights):
                return -np.sum(np.array(expected_returns) * weights)
            
            # Constraints
            constraints = {'type': 'eq', 'fun': lambda w: np.sum(w) - 1}
            bounds = tuple((0, 1) for _ in range(n_assets))
            
            # Initial guess
            x0 = np.array([1.0 / n_assets] * n_assets)
            
            # Optimize
            result = minimize(
                lambda w: negative_return(w) + 0.1 * portfolio_variance(w),
                x0,
                method='SLSQP',
                bounds=bounds,
                constraints=constraints
            )
            
            if result.success:
                weights = result.x
                allocation = {symbol: weight for symbol, weight in zip(symbols, weights)}
                logger.info(f"Optimal allocation: {allocation}")
                return allocation
            else:
                # Equal weight if optimization fails
                return {symbol: 1.0 / len(symbols) for symbol in symbols}
            
        except Exception as e:
            logger.error(f"Error optimizing allocation: {e}")
            return {symbol: 1.0 / len(symbols) for symbol in symbols}
    
    def calculate_sharpe_ratio(self, returns: List[float], 
                              risk_free_rate: float = 0.02) -> float:
        """Calculate Sharpe Ratio"""
        if not returns or len(returns) < 2:
            return 0
        
        returns_array = np.array(returns)
        excess_returns = returns_array - risk_free_rate / 252  # Daily risk-free rate
        
        if np.std(excess_returns) == 0:
            return 0
        
        sharpe = np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252)
        
        return sharpe
    
    def calculate_sortino_ratio(self, returns: List[float],
                               risk_free_rate: float = 0.02) -> float:
        """Calculate Sortino Ratio (downside risk only)"""
        if not returns or len(returns) < 2:
            return 0
        
        returns_array = np.array(returns)
        excess_returns = returns_array - risk_free_rate / 252
        
        # Downside deviation
        downside_returns = excess_returns[excess_returns < 0]
        downside_std = np.std(downside_returns) if len(downside_returns) > 0 else 0
        
        if downside_std == 0:
            return 0
        
        sortino = np.mean(excess_returns) / downside_std * np.sqrt(252)
        
        return sortino
    
    def calculate_max_drawdown(self, equity_curve: List[float]) -> float:
        """Calculate maximum drawdown"""
        if not equity_curve or len(equity_curve) < 2:
            return 0
        
        equity_array = np.array(equity_curve)
        running_max = np.maximum.accumulate(equity_array)
        drawdown = (equity_array - running_max) / running_max
        
        return np.min(drawdown)
    
    def calculate_calmar_ratio(self, returns: List[float],
                              equity_curve: List[float]) -> float:
        """Calculate Calmar Ratio"""
        if not returns or not equity_curve:
            return 0
        
        # Annual return
        total_return = (equity_curve[-1] - equity_curve[0]) / equity_curve[0]
        annual_return = total_return / (len(returns) / 252)
        
        # Max drawdown
        max_dd = abs(self.calculate_max_drawdown(equity_curve))
        
        if max_dd == 0:
            return 0
        
        calmar = annual_return / max_dd
        
        return calmar
    
    def get_optimization_metrics(self, returns: List[float],
                                equity_curve: List[float]) -> Dict[str, float]:
        """Get all optimization metrics"""
        return {
            'sharpe_ratio': self.calculate_sharpe_ratio(returns),
            'sortino_ratio': self.calculate_sortino_ratio(returns),
            'max_drawdown': self.calculate_max_drawdown(equity_curve),
            'calmar_ratio': self.calculate_calmar_ratio(returns, equity_curve),
            'total_return': (equity_curve[-1] - equity_curve[0]) / equity_curve[0] if equity_curve else 0
        }
    
    async def optimize_for_maximum_profit(self, symbols: List[str],
                                         predictions: Dict[str, Dict],
                                         account_balance: float,
                                         historical_returns: Dict[str, List[float]]) -> Dict[str, Any]:
        """Optimize trading for maximum profit"""
        try:
            # Calculate metrics for each symbol
            symbol_metrics = {}
            
            for symbol in symbols:
                if symbol not in historical_returns:
                    continue
                
                returns = historical_returns[symbol]
                
                metrics = {
                    'sharpe_ratio': self.calculate_sharpe_ratio(returns),
                    'sortino_ratio': self.calculate_sortino_ratio(returns),
                    'expected_return': predictions.get(symbol, {}).get('expected_return', 0)
                }
                
                symbol_metrics[symbol] = metrics
            
            # Optimize allocation
            allocation = self.optimize_portfolio_allocation(
                symbols, predictions, account_balance
            )
            
            # Calculate position sizes
            position_sizes = {}
            
            for symbol, weight in allocation.items():
                if symbol in predictions:
                    pred = predictions[symbol]
                    
                    # Get historical stats
                    if symbol in historical_returns:
                        returns = historical_returns[symbol]
                        win_rate = len([r for r in returns if r > 0]) / len(returns) if returns else 0
                        avg_win = np.mean([r for r in returns if r > 0]) if any(r > 0 for r in returns) else 0
                        avg_loss = np.mean([r for r in returns if r < 0]) if any(r < 0 for r in returns) else 0
                    else:
                        win_rate = 0.5
                        avg_win = 0.01
                        avg_loss = -0.01
                    
                    # Calculate position size
                    position_size = self.calculate_optimal_position_size(
                        account_balance * weight,
                        win_rate,
                        avg_win,
                        avg_loss,
                        pred.get('current_price', 0),
                        pred.get('stop_loss', 0)
                    )
                    
                    position_sizes[symbol] = position_size
            
            return {
                'allocation': allocation,
                'position_sizes': position_sizes,
                'symbol_metrics': symbol_metrics
            }
            
        except Exception as e:
            logger.error(f"Error optimizing for profit: {e}")
            return {}
