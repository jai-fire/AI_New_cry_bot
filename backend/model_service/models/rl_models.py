import gym
import numpy as np
import pandas as pd
from stable_baselines3 import PPO, DQN, A2C
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import DummyVecEnv
from stable_baselines3.common.callbacks import EvalCallback
import os
from typing import Dict, Any, Optional, List, Tuple
import matplotlib.pyplot as plt # For rendering, if desired

from backend.model_service.models.base_model import BaseModel

# Define a custom Gym environment for crypto trading
class CryptoTradingEnv(gym.Env):
    metadata = {'render_modes': ['human'], 'render_fps': 30}

    def __init__(self, df_features: pd.DataFrame, df_market_data_for_pnl: pd.DataFrame, initial_balance: float = 1000.0, commission_rate: float = 0.001, window_size: int = 20, render_mode: Optional[str] = None):
        super(CryptoTradingEnv, self).__init__()
        # Ensure indices are aligned and unique before passing
        self.df_features = df_features.sort_index().drop_duplicates(keep='first')
        self.df_market_data_for_pnl = df_market_data_for_pnl.sort_index().drop_duplicates(keep='first') # Only contains 'close'
        
        # Align market data to features for accurate price access during simulation
        # `self.df_features` should already be scaled features.
        self.df = pd.merge(self.df_features, self.df_market_data_for_pnl[['close']], left_index=True, right_index=True, how='inner')
        self.df = self.df.dropna()
        
        if self.df.empty:
            raise ValueError("Environment data is empty after merging features and market data for RL.")

        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.commission_rate = commission_rate
        self.window_size = window_size
        self.current_step = self.window_size -1 # Start index for the first complete window
        self.render_mode = render_mode
        self.history = []

        # Actions: 0 = Hold, 1 = Buy (all available balance), 2 = Sell (all held stock)
        self.action_space = gym.spaces.Discrete(3)

        # Observation space: market indicators + balance ratio
        # The 'close' column itself is used for PnL calculation, but scaled features are for observation.
        # `df_features` already contains the `balance_ratio` as a feature, which is dynamic.
        # So `self.df_features.columns` are the columns the agent observes.
        self.feature_columns = self.df_features.columns.tolist() # All columns in scaled_features_for_env
        self.num_features = len(self.feature_columns) 
        
        # Observation space is a window of (window_size, num_features)
        self.observation_space = gym.spaces.Box(low=-np.inf, high=np.inf, shape=(self.window_size, self.num_features), dtype=np.float32)
        self.stock_held = 0.0
        self.net_worth = initial_balance
        self.max_net_worth = initial_balance
        self.episode_start_idx = self.window_size -1

    def _get_observation(self) -> np.ndarray:
        # Get features for the current window. `self.df` now holds both scaled features and 'close' price.
        # The observation should only be the scaled features.
        obs_window_df = self.df.iloc[self.current_step - self.window_size + 1 : self.current_step + 1][self.feature_columns] 
        
        return obs_window_df.values.astype(np.float32)

    def reset(self, seed=None, options=None) -> Tuple[np.ndarray, Dict[str, Any]]:
        super().reset(seed=seed)
        self.balance = self.initial_balance
        # Start at a random step to ensure variety in training, but always ensure enough data for window
        # Also ensure we leave enough steps for a full episode after the start.
        if len(self.df) - self.window_size - 1 <= self.window_size:
             # Not enough data for robust random start, start from earliest possible.
            self.episode_start_idx = self.window_size - 1
        else:
            self.episode_start_idx = self.np_random.randint(self.window_size - 1, len(self.df) - self.window_size - 1)
            
        self.current_step = self.episode_start_idx

        self.stock_held = 0.0
        self.net_worth = self.initial_balance
        self.max_net_worth = self.initial_balance # For drawdown calculation
        self.history = [] # Reset trade history for the episode
        observation = self._get_observation()
        info = {"balance": self.balance, "net_worth": self.net_worth, "stock_held": self.stock_held}
        return observation, info

    def step(self, action: int) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
        # Ensure we don't go out of bounds before processing the action
        if self.current_step + 1 >= len(self.df):
            # If we're at the very end, return last valid observation and signal done.
            return self._get_observation(), 0, True, False, {}

        current_price = self.df['close'].iloc[self.current_step]

        previous_net_worth = self.net_worth
        reward = 0

        if action == 1:  # Buy
            if self.balance > 0.001 * current_price: # Ensure enough balance for a minimal trade (e.g., $1 worth)
                # Calculate how much asset can be bought with current balance after commission
                buy_quantity = (self.balance * (1 - self.commission_rate)) / current_price 
                self.stock_held += buy_quantity
                self.balance = 0 # All USDT converted to asset
                self.history.append({'step': self.current_step, 'action': 'buy', 'price': current_price, 'qty': buy_quantity, 'net_worth': self.net_worth})
        elif action == 2:  # Sell
            if self.stock_held * current_price > 0.001 * current_price: # Ensure enough held stock for a minimal sale
                sell_value = self.stock_held * current_price * (1 - self.commission_rate)
                self.balance += sell_value
                self.stock_held = 0 # All asset converted to USDT
                self.history.append({'step': self.current_step, 'action': 'sell', 'price': current_price, 'qty': self.stock_held, 'net_worth': self.net_worth})
        # Action 0: Hold (no direct transaction)

        # Advance one step regardless of action
        self.current_step += 1
        # Check boundary again after increment to determine if episode ends
        truncated = (self.current_step >= len(self.df) - 1) 

        # Update net worth based on new balance and next candle's current price of held assets
        next_price_for_net_worth = self.df['close'].iloc[self.current_step] 
        self.net_worth = self.balance + self.stock_held * next_price_for_net_worth
        self.max_net_worth = max(self.max_net_worth, self.net_worth)

        # Reward function: profit - risk_penalty
        # Use logarithmic returns for reward shaping to avoid large positive/negative spikes
        log_return = np.log(self.net_worth / previous_net_worth) if previous_net_worth > 0 else 0
        reward = log_return * 1000 # Scale reward for better learning
        
        # Penalize for drawdown (simple max drawdown penalty)
        drawdown = (self.max_net_worth - self.net_worth) / self.max_net_worth if self.max_net_worth > 0 else 0
        if drawdown > 0.10: # If drawdown exceeds 10%, apply penalty
            reward -= drawdown * 500 # Heuristic penalty factor

        # Early termination conditions
        done = False
        if self.net_worth <= self.initial_balance * 0.7: # Stop if significant capital loss (30% drawdown)
            reward -= 500 # Large penalty for significant loss
            done = True
        
        # Small bonus for completing episode successfully
        if truncated and not done: reward += 100 

        observation = self._get_observation()
        info = {"balance": self.balance, "net_worth": self.net_worth, "stock_held": self.stock_held, "current_price": next_price_for_net_worth}
        
        return observation, reward, done, truncated, info

    def render(self): # Minimal rendering for debugging
        if self.render_mode == 'human':
            print(f"Step: {self.current_step}, Net Worth: {self.net_worth:.2f}, Balance: {self.balance:.2f}, Stock Held: {self.stock_held:.4f}")

    def close(self): # Required by Gym API
        pass


# RL Agent Base Class for consistent interface
class RLAgent(BaseModel):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None, seq_len: int = 20, initial_balance: float = 1000.0, commission_rate: float = 0.001):
        super().__init__(scaler=scaler, feature_columns=feature_columns)
        self.env = None # Environment will be initialized during training
        self.model = None # Stable-baselines3 model
        self.seq_len = seq_len # Corresponds to window_size in env
        self.initial_balance = initial_balance
        self.commission_rate = commission_rate

    def train(self, X: pd.DataFrame, y: pd.Series): 
        # X is the combined features + 'close' price from train_pipeline
        # y is the binary target (not directly used by RL train, but passed for consistency)

        if 'close' not in X.columns:
            raise ValueError("RLAgent training requires 'close' price in X DataFrame for environment simulation.")

        # Separate features from market data for environment
        df_market_data_for_pnl = X[['close']].copy() # Only close price for PnL calcs in env
        df_features_only = X.drop(columns=['close']).copy() # Features for agent observation

        # Preprocess features (fit scaler on features only) using BaseModel's preprocess_data
        scaled_features_array = self.preprocess_data(df_features_only, fit=True) 
        scaled_features_for_env = pd.DataFrame(scaled_features_array, index=df_features_only.index, columns=self.feature_columns) # Use saved feature_columns
        
        if scaled_features_for_env.empty or len(scaled_features_for_env) < self.seq_len + 2: 
            raise ValueError(f"Insufficient data ({len(scaled_features_for_env)}) for RL environment, need at least {self.seq_len + 2}.")
        
        # Create vectorized environment for training
        env_func = lambda: CryptoTradingEnv(
            df_features=scaled_features_for_env, 
            df_market_data_for_pnl=df_market_data_for_pnl, # Pass market data separately for PnL
            initial_balance=self.initial_balance, 
            commission_rate=self.commission_rate, 
            window_size=self.seq_len
        )
        # Use DummyVecEnv for single environment or simple parallelization
        self.env = DummyVecEnv([env_func])
        self.model.set_env(self.env) # Link the stable-baselines3 model to the created environment

        # Common training logic for stable-baselines3 agents
        print(f"Training {self.__class__.__name__}...")
        # It's good practice to set a custom callback for evaluation during training
        # eval_env = DummyVecEnv([env_func]) # Use a separate evaluation env
        # eval_callback = EvalCallback(eval_env, best_model_save_path='./models/', log_path='./logs/', eval_freq=5000, deterministic=True, render=False)

        self.model.learn(total_timesteps=50000, log_interval=100, reset_num_timesteps=False) # Increased timesteps for better learning

    def predict(self, X_latest: pd.DataFrame) -> Optional[Dict[str, Any]]:
        if 'close' not in X_latest.columns:
            print("RL Agent: 'close' price not found in X_latest for prediction. Skipping.")
            return None

        # For real-time prediction, X_latest should be a DataFrame containing the *last `self.seq_len`* feature vectors.
        if len(X_latest) < self.seq_len: # Need at least `seq_len` previous points for one sequence
            print(f"RL Agent: Not enough data for prediction. Need {self.seq_len} rows, got {len(X_latest)}.")
            return None

        # Separate features from market data. Preprocess features using *fitted* scaler.
        df_market_data_for_pnl = X_latest[['close']].copy() # Only close price for dummy env setup
        df_features_only = X_latest.drop(columns=['close']).copy()

        # X_features_scaled comes from BaseModel's preprocess_data using its stored scaler/feature_columns
        # It needs to be a DataFrame to be passed to CryptoTradingEnv
        X_features_scaled_array = self.preprocess_data(df_features_only, fit=False) 
        X_features_scaled_df = pd.DataFrame(X_features_scaled_array, index=df_features_only.index, columns=self.feature_columns)

        # Create a dummy env for prediction if not already set or if loaded model needs it
        # The actual data in this dummy env doesn't matter for the predict call, only its observation_space spec.
        if not self.env or not hasattr(self.model, 'predict'): # Re-initialize if model was loaded without env or is not SB3 model
            try:
                dummy_env_func = lambda: CryptoTradingEnv(X_features_scaled_df.iloc[-self.seq_len:], df_market_data_for_pnl.iloc[-self.seq_len:], window_size=self.seq_len)
                self.env = DummyVecEnv([dummy_env_func])
                # Load the model here (moved from model_manager.load_model to RLAgent's predict to handle env dependency)
                model_path = os.path.join("models", f"{self.__class__.__name__}_agent.zip")
                if os.path.exists(model_path):
                    if isinstance(self, PPOAgent): self.model = PPO.load(model_path, env=self.env)
                    elif isinstance(self, DQN_Agent): self.model = DQN.load(model_path, env=self.env)
                    elif isinstance(self, A2CAgent): self.model = A2C.load(model_path, env=self.env)
                    print(f"Successfully loaded {self.__class__.__name__} for prediction in its dummy env.")
                else:
                    print(f"RL Agent: Model file not found at {model_path}. Skipping prediction.")
                    return None
            except Exception as e:
                print(f"Error setting up/loading RL Agent {self.__class__.__name__} for prediction: {e}")
                return None

        if self.model is None: return None

        # Form the observation for the agent (window_size, num_features). Use the *last* `seq_len` scaled feature vectors.
        obs = X_features_scaled_df.iloc[-self.seq_len:].values.astype(np.float32) 

        # The shape of `obs` should match `self.env.observation_space.shape` (window_size, num_features)
        # stable-baselines3 expects a batch dimension: (n_envs, window_size, num_features) or (1, window_size, num_features)
        action, _states = self.model.predict(obs.reshape(1, self.seq_len, self.num_features), deterministic=True) 

        # Map action (0, 1, 2) to 'HOLD', 'BUY', 'SELL'
        signal_map = {0: 'HOLD', 1: 'BUY', 2: 'SELL'}
        action_signal = signal_map.get(action[0], 'HOLD') # action[0] for vectorized env

        # RL agents don't typically output explicit probabilities or expected returns in the same way as classifiers.
        # This part requires an interpretation strategy. Assign dummy values based on action.
        prob_up = 0.5
        prob_down = 0.5
        expected_return = 0.0

        if action_signal == 'BUY':
            prob_up = 0.65 # Higher confidence for action
            prob_down = 0.35
            expected_return = 0.005 # Expected small positive return
        elif action_signal == 'SELL':
            prob_up = 0.35
            prob_down = 0.65
            expected_return = -0.005 # Expected small negative return
        
        return self.postprocess_predictions({
            'probability_up': prob_up,
            'probability_down': prob_down,
            'expected_return': expected_return,
            'signal': action_signal # Explicitly provide the signal from RL
        })


class PPOAgent(RLAgent):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None, seq_len: int = 20, initial_balance: float = 1000.0, commission_rate: float = 0.001):
        super().__init__(scaler=scaler, feature_columns=feature_columns, seq_len=seq_len, initial_balance=initial_balance, commission_rate=commission_rate)
        # MlpPolicy requires an environment to infer its observation/action space dimensions
        # During __init__, we don't have the environment yet. It's set in `train()`.
        # Stable-baselines3 allows initializing Policy with a dummy_vec_env if needed, or setting env later.
        # For now, `MlpPolicy` is enough; env will be set right before `learn` or `predict`.
        self.model = PPO("MlpPolicy", env=None, verbose=0, n_steps=2048, batch_size=128, learning_rate=0.0003, ent_coef=0.01, clip_range=0.2, gamma=0.99) # Increased n_steps, batch_size, added gamma

    def train(self, X: pd.DataFrame, y: pd.Series):
        super().train(X, y)


class DQN_Agent(RLAgent):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None, seq_len: int = 20, initial_balance: float = 1000.0, commission_rate: float = 0.001):
        super().__init__(scaler=scaler, feature_columns=feature_columns, seq_len=seq_len, initial_balance=initial_balance, commission_rate=commission_rate)
        self.model = DQN("MlpPolicy", env=None, verbose=0, exploration_fraction=0.1, buffer_size=50000, learning_rate=0.0001, train_freq=4, gradient_steps=1, target_update_interval=2000, gamma=0.99) # Increased buffer_size, target_update_interval, added gamma

    def train(self, X: pd.DataFrame, y: pd.Series):
        super().train(X, y)

class A2CAgent(RLAgent):
    def __init__(self, scaler=None, feature_columns: Optional[List[str]] = None, seq_len: int = 20, initial_balance: float = 1000.0, commission_rate: float = 0.001):
        super().__init__(scaler=scaler, feature_columns=feature_columns, seq_len=seq_len, initial_balance=initial_balance, commission_rate=commission_rate)
        self.model = A2C("MlpPolicy", env=None, verbose=0, n_steps=20, learning_rate=0.0007, ent_coef=0.01, gamma=0.99) # Increased n_steps, added gamma

    def train(self, X: pd.DataFrame, y: pd.Series):
        super().train(X, y)
