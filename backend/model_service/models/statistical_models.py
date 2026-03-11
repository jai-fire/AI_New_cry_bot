from statsmodels.tsa.arima.model import ARIMA
from arch import arch_model
from statsmodels.tsa.api import ExponentialSmoothing
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List

from backend.model_service.models.base_model import BaseModel

class ARIMAModel(BaseModel):
    def __init__(self, order: tuple = (5,1,0), seasonal_order: tuple = (0,0,0,0), scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.order = order
        self.seasonal_order = seasonal_order 

    def train(self, X: pd.DataFrame, y: pd.Series):
        # For ARIMA, `y` (binary target) is not directly used for training the ARIMA model itself.
        # Instead, we are using `raw_close_prices` as the time series to model, and `X` as exogenous variables.
        # The `train_pipeline` now passes `raw_close_prices` as the `y` argument and `X` (features + close) as `X`.
        # We need to extract the target series from the passed `y` (which is raw_close_prices) here.
        
        y_series = y # y is now raw_close_prices from train_pipeline

        # Ensure y_series is numeric and has a DatetimeIndex for statsmodels
        if not isinstance(y_series.index, pd.DatetimeIndex):
            raise ValueError("Target series for ARIMA must have a DatetimeIndex.")

        y_series = pd.to_numeric(y_series, errors='coerce').dropna()
        
        if y_series.empty or len(y_series) < 2 * max(self.order[0], self.order[1], self.order[2], self.seasonal_order[0], self.seasonal_order[3]):
            self.model = None
            raise ValueError(f"Insufficient data ({len(y_series)} samples) for ARIMA training, need at least 2x max order for {self.order}/{self.seasonal_order}.")
        
        # Prepare exogenous data. X contains all features including 'close'. We should use `feature_columns`.
        exog_data = None
        if self.feature_columns and not X.empty:
            # Preprocess exogenous features (scaling and NaN handling)
            X_scaled = self.preprocess_data(X, fit=True) # This will scale only self.feature_columns
            exog_data_df = pd.DataFrame(X_scaled, index=X.index, columns=self.feature_columns)
            # Align exog_data with y_series. This is critical for time series models.
            exog_data = exog_data_df.loc[y_series.index] 
            if exog_data.empty or len(exog_data) != len(y_series): 
                print("Warning: Exogenous data not perfectly aligned or insufficient for ARIMA. Training without exog.")
                exog_data = None
        
        try:
            model = ARIMA(y_series, order=self.order, seasonal_order=self.seasonal_order, exog=exog_data)
            self.model = model.fit(disp=False) 
        except Exception as e:
            print(f"ARIMA training failed: {e}") 
            self.model = None
            raise

    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        if self.model is None: return None
        
        try:
            # Prepare exogenous data for prediction (if used during training)
            exog_pred = None
            if self.feature_columns and not X_latest.empty:
                X_scaled_pred = self.preprocess_data(X_latest, fit=False) # Use fitted scaler
                exog_pred_df = pd.DataFrame(X_scaled_pred, index=X_latest.index, columns=self.feature_columns)
                # We need to predict for one step forward, so exog_pred should ideally be one row of future features.
                # For now, use the last row of X_latest's features as the exogenous input for the next step.
                exog_pred = exog_pred_df.tail(1)
            
            # ARIMA predicts the next value in the series
            forecast_result = self.model.forecast(steps=1, exog=exog_pred) 
            predicted_value = forecast_result.iloc[0]

            # Convert continuous price prediction to expected return and probability
            # This requires a reference point, e.g., the last known close price.
            last_close_price = X_latest['close'].iloc[-1] if 'close' in X_latest.columns else None
            if last_close_price is None or last_close_price == 0:
                # If last close price isn't available, prediction to return is difficult
                expected_return = 0.0
            else:
                expected_return = (predicted_value - last_close_price) / last_close_price

            # Heuristic for probabilities based on expected return
            prob_up = 0.5 + expected_return * 5 # Scale expected_return, arbitrary factor
            prob_down = 1.0 - prob_up
            
            return self.postprocess_predictions({
                'probability_up': prob_up,
                'probability_down': prob_down,
                'expected_return': expected_return
            })
        except Exception as e:
            print(f"ARIMA prediction failed: {e}")
            return None

class GARCHModel(BaseModel):
    def __init__(self, p: int = 1, q: int = 1, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.p = p
        self.q = q

    def train(self, X: pd.DataFrame, y: pd.Series):
        # GARCH models typically work on returns (e.g., log returns of price)
        # The `train_pipeline` now passes `X` containing 'close' prices.
        market_data_for_returns = X.copy() 
        if 'close' not in market_data_for_returns.columns:
            raise ValueError("GARCH model training requires 'close' price in X DataFrame.")

        returns = market_data_for_returns['close'].pct_change().dropna() * 100 # Percentage returns
        
        if returns.empty or len(returns) < 100: # Needs sufficient data
            self.model = None
            raise ValueError(f"Insufficient returns data ({len(returns)} samples) for GARCH training, need at least 100.")

        try:
            # Use a basic GARCH(p,q) model
            model = arch_model(returns, vol='Garch', p=self.p, q=self.q, dist='normal')
            self.model = model.fit(disp='off')
        except Exception as e:
            print(f"GARCH training failed: {e}")
            self.model = None
            raise

    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        if self.model is None: return None
        
        try:
            # GARCH predicts conditional variance (volatility)
            # To forecast, we need the last observed returns.
            if 'close' not in X_latest.columns:
                print("Warning: 'close' price not found in X_latest for GARCH prediction, cannot calculate last return.")
                return None
            
            latest_returns = X_latest['close'].pct_change().dropna() * 100
            if latest_returns.empty: return None

            # The GARCH model's `forecast` method usually uses the internal state from `fit`
            # to forecast. No explicit `X_latest` for conditioning is typically passed here for `arch_model`.
            forecast = self.model.forecast(horizon=1, start=latest_returns.index[-1]) # Forecast 1 step ahead from latest return
            # The 1-step ahead variance forecast is under `variance.iloc[-1]` for the last point
            predicted_variance = forecast.variance.iloc[-1, 0]
            predicted_volatility = np.sqrt(predicted_variance) / 100 # Convert back to decimal from percentage returns

            # GARCH doesn't predict direction. It predicts volatility. 
            # We can interpret high volatility as increased risk or potential for movement.
            # Assigning 0.5 for probabilities as direction is unknown.
            prob_up = 0.5 
            prob_down = 0.5
            expected_return = predicted_volatility * 0.5 # A scaled absolute potential movement
            
            # Signal based on volatility: high volatility -> caution (HOLD or avoid)
            signal = 'HOLD' # GARCH alone is not a directional signal
            if predicted_volatility > 0.01: # If volatility > 1% (arbitrary threshold), consider warning
                signal = 'HOLD_VOLATILE'

            return self.postprocess_predictions({
                'probability_up': prob_up,
                'probability_down': prob_down,
                'expected_return': expected_return,
                'signal': signal # Explicitly set as HOLD
            })
        except Exception as e:
            print(f"GARCH prediction failed: {e}")
            return None

class KalmanFilterModel(BaseModel):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.model = None

    def train(self, X: pd.DataFrame, y: pd.Series):
        # Kalman Filter (via ExponentialSmoothing proxy) operates on a single time series. 
        # The `train_pipeline` now passes `raw_close_prices` as `y` and `X` as features/exog.
        y_series = y # y is now raw_close_prices

        if not isinstance(y_series.index, pd.DatetimeIndex):
            raise ValueError("Target series for Kalman Filter must have a DatetimeIndex.")

        y_series = pd.to_numeric(y_series, errors='coerce').dropna()

        if y_series.empty or len(y_series) < 50:
            self.model = None
            raise ValueError(f"Insufficient data ({len(y_series)} samples) for Kalman Filter (ETS) training, need at least 50.")

        try:
            # Using ExponentialSmoothing as a proxy for Kalman-filter like smoother/forecaster.
            # This model does not directly take exogenous variables in the same way as SARIMAX.
            # A more advanced Kalman Filter would need `statsmodels.tsa.statespace.kalman_filter.KalmanFilter`
            # with manually defined state-space matrices, which is beyond this boilerplate.
            model_ets = ExponentialSmoothing(y_series, trend='add', seasonal=None, initialization_method="estimated")
            self.model = model_ets.fit()

        except Exception as e:
            print(f"Kalman Filter (ETS proxy) training failed: {e}")
            self.model = None
            raise

    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        if self.model is None: return None

        try:
            # Kalman Filter / ETS forecast for the next step
            forecast = self.model.forecast(steps=1)
            predicted_value = forecast.iloc[0]
            
            # Convert continuous price prediction to expected return and probability
            last_close_price = X_latest['close'].iloc[-1] if 'close' in X_latest.columns else None
            if last_close_price is None or last_close_price == 0:
                expected_return = 0.0
            else:
                expected_return = (predicted_value - last_close_price) / last_close_price

            prob_up = 0.5 + expected_return * 5 # Scale expected_return, arbitrary factor
            prob_down = 1.0 - prob_up
            
            return self.postprocess_predictions({
                'probability_up': prob_up,
                'probability_down': prob_down,
                'expected_return': expected_return
            })
        except Exception as e:
            print(f"Kalman Filter (ETS proxy) prediction failed: {e}")
            return None
