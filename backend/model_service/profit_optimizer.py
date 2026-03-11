import numpy as np
import pandas as pd
from scipy.optimize import minimize
from typing import Dict, Any, Tuple, Optional

from backend.shared.utils import setup_logging

logger = setup_logging('profit_optimizer.py')

class ProfitOptimizer:
    def __init__(self, initial_capital: float = 1000.0, risk_free_rate: float = 0.01):
        self.initial_capital = initial_capital
        self.risk_free_rate = risk_free_rate / 365 # Daily risk-free rate if annual is given

    def kelly_criterion(self, win_probability: float, win_loss_ratio: float) -> float:
        """
        Calculates the optimal fraction of capital to wager using the Kelly Criterion.
        f* = p - (1-p)/b
        where: p = win_probability (probability of a winning trade)
               b = win_loss_ratio (average gain / average loss)
        """
        if win_loss_ratio <= 0 or win_probability <= 0 or win_probability >= 1:
            return 0.0 # Cannot apply Kelly if ratio is bad or probabilities are extreme
        
        fraction = win_probability - (1 - win_probability) / win_loss_ratio
        return max(0.0, fraction) # Ensure fraction is non-negative

    def sharpe_ratio(self, returns: pd.Series) -> float:
        """
        Calculates the Sharpe Ratio for a series of returns.
        Assumes returns are daily for simplicity, can be adjusted for other frequencies.
        """
        if returns.empty or returns.std() == 0:
            return 0.0
        
        # Assuming 252 trading days for annualization
        return_std = returns.std()
        if return_std == 0: return 0.0 # Avoid division by zero
        excess_returns = returns - self.risk_free_rate
        return np.sqrt(252) * (excess_returns.mean() / return_std) # Annualized Sharpe

    def monte_carlo_risk_simulation(self, historical_returns: pd.Series, num_simulations: int = 1000, trade_size_percent: float = 0.02) -> Dict[str, Any]:
        """
        Simulates portfolio performance and risk metrics using Monte Carlo.
        """
        if historical_returns.empty or len(historical_returns) < 2:
            return {"avg_final_equity": self.initial_capital, "max_drawdown": 0.0, "VaR_95": 0.0, "CVaR_95": 0.0}

        returns_mean = historical_returns.mean()
        returns_std = historical_returns.std()

        final_equities = []
        max_drawdowns = []

        num_steps = 252 # One year of trading days

        for _ in range(num_simulations):
            # Simulate daily returns based on historical distribution
            simulated_returns = np.random.normal(returns_mean, returns_std, num_steps) / 100 # Convert % back to decimal for calculation
            portfolio_values = [self.initial_capital]
            for r in simulated_returns:
                current_equity = portfolio_values[-1]
                new_equity = current_equity * (1 + r)
                portfolio_values.append(new_equity)
            
            portfolio_series = pd.Series(portfolio_values)
            # Calculate max drawdown for this simulation
            peak = portfolio_series.expanding(min_periods=1).max()
            drawdown = (portfolio_series - peak) / peak
            max_drawdowns.append(drawdown.min())
            final_equities.append(portfolio_values[-1])

        final_equities_arr = np.array(final_equities)
        max_drawdowns_arr = np.array(max_drawdowns)

        # Value at Risk (VaR) at 95% confidence level: 5th percentile of simulated PnL
        simulated_pnl = final_equities_arr - self.initial_capital
        var_95 = np.percentile(simulated_pnl, 5)
        
        # Conditional Value at Risk (CVaR) at 95% confidence level: average of losses beyond VaR
        cvar_95_losses = simulated_pnl[simulated_pnl < var_95]
        cvar_95 = np.mean(cvar_95_losses) if len(cvar_95_losses) > 0 else var_95 # If no losses below VaR, CVaR is VaR

        return {
            "avg_final_equity": np.mean(final_equities_arr),
            "max_drawdown": np.mean(max_drawdowns_arr),
            "VaR_95": var_95,
            "CVaR_95": cvar_95
        }

    def optimize_sharpe_allocation(self, expected_returns: Dict[str, float], volatilities: Dict[str, float], correlation_matrix: pd.DataFrame) -> Dict[str, float]:
        """
        Optimizes portfolio allocation to maximize Sharpe Ratio.
        expected_returns: dict of {symbol: expected_return_percentage}
        volatilities: dict of {symbol: volatility_percentage}
        correlation_matrix: pandas DataFrame of symbol correlations
        """
        symbols = list(expected_returns.keys())
        num_assets = len(symbols)

        if num_assets == 0: return {}

        # Convert inputs to numpy arrays (ensure percentage returns/volatilities are decimals)
        mean_returns = np.array([expected_returns[s] / 100.0 for s in symbols])
        std_devs = np.array([volatilities[s] / 100.0 for s in symbols])

        # Create covariance matrix from correlation matrix and standard deviations
        # For this to be accurate, correlation_matrix must be symmetric and have 1s on diagonal.
        # If not, it needs to be carefully constructed from historical returns.
        corr_matrix_aligned = correlation_matrix.loc[symbols, symbols].values
        
        # Handle cases where std_devs might be zero or very small for stability
        std_devs = np.where(std_devs == 0, 1e-9, std_devs) # Replace 0 with a very small number

        # Convert correlation to covariance using C_ij = rho_ij * sigma_i * sigma_j
        cov_matrix = np.diag(std_devs) @ corr_matrix_aligned @ np.diag(std_devs) # Using @ for matrix multiplication
        
        def portfolio_return(weights, mean_returns):
            return np.sum(mean_returns * weights)

        def portfolio_volatility(weights, cov_matrix):
            return np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights))) # Use dot for clarity

        def neg_sharpe_ratio(weights, mean_returns, cov_matrix, risk_free_rate):
            p_ret = portfolio_return(weights, mean_returns)
            p_vol = portfolio_volatility(weights, cov_matrix)
            if p_vol == 0: return 1e10 # Penalize zero volatility to avoid division by zero
            return -(p_ret - risk_free_rate) / p_vol

        # Constraints and bounds for optimization: weights sum to 1, each weight between 0 and 1
        constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1}) # Sum of weights is 1
        bounds = tuple((0, 1) for asset in range(num_assets)) # Each weight between 0 and 1
        initial_weights = num_assets * [1. / num_assets] # Start with equal weights

        # Optimize
        try:
            optimization_result = minimize(
                neg_sharpe_ratio,
                initial_weights,
                args=(mean_returns, cov_matrix, self.risk_free_rate),
                method='SLSQP', # Sequential Least SQuares Programming
                bounds=bounds,
                constraints=constraints
            )
            if optimization_result.success:
                optimal_weights = optimization_result.x
                return {symbols[i]: float(optimal_weights[i]) for i in range(num_assets)}
            else:
                logger.error(f"Sharpe optimization failed: {optimization_result.message}. Falling back to equal weights.")
                return {s: 1.0/num_assets for s in symbols} 
        except Exception as e:
            logger.error(f"Error during Sharpe optimization: {e}. Falling back to equal weights.")
            return {s: 1.0/num_assets for s in symbols} 

    def calculate_position_size(self, current_capital_usd: float, current_price: float, symbol: str, signal_strength: float, atr: float, risk_per_trade_percent: float) -> float:
        """
        Calculates position size (in base asset quantity) based on current capital, signal strength,
        ATR (for stop-loss distance), and risk limits.
        
        The core formula for position sizing based on risk is: 
        Position Size (Units) = (Capital to Risk USD) / (Risk per Unit USD)
        Capital to Risk USD = current_capital_usd * risk_per_trade_percent
        Risk per Unit USD = ATR * ATR_Multiplier (e.g., 2.0)

        `signal_strength` and `volatility_adjustment` (derived from ATR) will modulate the final position.
        """
        risk_per_trade_ratio = risk_per_trade_percent / 100.0
        
        # 1. Determine maximum capital to risk for this trade (e.g., 1% of total equity)
        capital_to_risk_usd = current_capital_usd * risk_per_trade_ratio

        # 2. Determine risk per unit of asset (distance to Stop Loss in USD)
        # Using 2 * ATR as the stop-loss distance, as defined in risk_manager
        # Ensure ATR is positive to avoid division by zero or negative risk
        if atr <= 0: 
            logger.warning(f"ATR is zero or negative ({atr}). Cannot calculate risk per unit. Returning 0 quantity.")
            return 0.0
            
        risk_per_unit_usd = atr * 2.0 # ATR_Multiplier is 2.0 based on risk_manager.py
        
        if risk_per_unit_usd <= 0:
            logger.warning(f"Risk per unit USD is zero or negative ({risk_per_unit_usd}). Cannot calculate position size. Returning 0 quantity.")
            return 0.0

        # 3. Calculate initial quantity based on pure risk management
        base_quantity = capital_to_risk_usd / risk_per_unit_usd

        # 4. Modulate with `signal_strength` (conviction) and `volatility_adjustment` (inverse of ATR, effectively)
        # `signal_strength` (0-1), higher is stronger conviction.
        # `volatility_adjustment` (inverse of ATR, scaled) from TradingService.main.py, clamped between 0.2 and 2.0.
        # Higher volatility_adjustment implies lower ATR, thus higher confidence, potentially larger position.
        
        # The prompt's formula: allocation = signal_strength \u00d7 volatility_adjustment
        # Let's interpret this as a multiplier on the `base_quantity` calculated from risk.
        # Clamp signal_strength (0 to 1) and volatility_adjustment (e.g. 0.2 to 2.0)
        effective_signal_strength = max(0.0, min(1.0, signal_strength))
        # volatility_adjustment is already calculated in trading_service, it represents a 'factor'.
        # A larger ATR should lead to a smaller position, so if `volatility_adjustment` is inverse of ATR, it's a direct multiplier.
        
        # `volatility_adjustment` passed in from trading_service is `0.01 / atr_percentage`, so it's already an inverse-ATR factor.
        # Let's use it as a direct multiplier here.
        # Re-calculating volatility_factor here for self-containment:
        # atr / current_price gives ATR as a percentage of price
        atr_percentage = (atr / current_price) if current_price > 0 else 1e-9
        volatility_factor = max(0.2, min(2.0, (0.01 / atr_percentage))) # E.g., if ATR is 1% of price, factor is 1.0
        
        # Combine the factors to adjust the base quantity
        final_quantity = base_quantity * effective_signal_strength * volatility_factor
        
        # Ensure final quantity is not too small or negative
        min_order_value_usd = 10.0 # Binance minimum order (approx)
        if final_quantity * current_price < min_order_value_usd:
            # If calculated quantity is too small, attempt to at least meet the minimum order value if feasible within risk
            max_quantity_for_min_order = min_order_value_usd / current_price
            if max_quantity_for_min_order * risk_per_unit_usd <= capital_to_risk_usd:
                final_quantity = max_quantity_for_min_order
            else:
                final_quantity = 0.0 # Cannot even meet minimum order value within risk
        
        final_quantity = max(0.0, final_quantity)

        logger.info(f"Calculated position quantity: {final_quantity:.4f} {symbol[:-4]} (approx {final_quantity * current_price:.2f} USD). "
                    f"Base Qty: {base_quantity:.4f}, Signal: {effective_signal_strength:.2f}, Vol Factor: {volatility_factor:.2f}")
        return final_quantity
