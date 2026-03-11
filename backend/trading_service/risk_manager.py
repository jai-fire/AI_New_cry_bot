import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import ta

from backend.shared.utils import setup_logging, get_config, get_utc_now
from backend.shared.db_manager import DBManager
from backend.shared.binance_client import BinanceClientWrapper
from backend.shared.models import OpenPosition, Trade, PortfolioHistory, SystemLog

logger = setup_logging('risk_manager.py')
config = get_config()

class RiskManager:
    def __init__(self, db_manager: DBManager, binance_client: BinanceClientWrapper, 
                 max_positions: int, risk_per_trade_percent: float, max_daily_loss_percent: float):
        self.db_manager = db_manager
        self.binance_client = binance_client
        self.max_positions = max_positions
        self.risk_per_trade_percent = risk_per_trade_percent / 100.0 # Convert to fraction
        self.max_daily_loss_percent = max_daily_loss_percent / 100.0
        self.initial_daily_equity: float = 0.0 # Tracks equity at start of UTC day
        self.current_daily_equity: float = 0.0 # Tracks current equity for daily loss check
        self.last_daily_reset = get_utc_now().replace(hour=0, minute=0, second=0, microsecond=0) # Tracks last reset time
        self._daily_loss_exceeded = False # Flag to halt trading if max daily loss hit

    async def _get_total_equity(self) -> float:
        balances = await self.binance_client.get_account_balance()
        total_usdt_value = 0.0
        if not balances: return 0.0

        for balance in balances:
            asset = balance['asset']
            free = float(balance['free'])
            locked = float(balance['locked'])
            total = free + locked

            if total > 0:
                if asset == 'USDT':
                    total_usdt_value += total
                else:
                    # Get current price to convert to USDT
                    symbol = f"{asset}USDT"
                    price = await self.binance_client.get_current_price(symbol)
                    if price:
                        total_usdt_value += total * price
                    else:
                        logger.warning(f"Could not get price for {symbol} to calculate total equity. Assuming 0 for this asset in total equity calculation.")
        return total_usdt_value

    async def check_overall_risk_limits(self) -> bool:
        # Check and reset daily equity if a new UTC day has started
        now = get_utc_now()
        if now.date() > self.last_daily_reset.date():
            self.initial_daily_equity = await self._get_total_equity()
            self.last_daily_reset = now.replace(hour=0, minute=0, second=0, microsecond=0)
            self._daily_loss_exceeded = False # Reset daily loss flag for new day
            logger.info(f"Daily equity reset. Initial daily equity: {self.initial_daily_equity:.2f} USDT. Last reset: {self.last_daily_reset}")
        
        # If daily loss already exceeded, return False immediately
        if self._daily_loss_exceeded:
            logger.warning(f"Trading halted: Max daily loss ({self.max_daily_loss_percent*100:.2f}%) was previously exceeded today.")
            return False

        current_open_positions = await self.db_manager.get_open_positions()
        
        # Check max positions
        if len(current_open_positions) >= self.max_positions:
            logger.warning(f"Trade rejected: Max open positions ({self.max_positions}) reached.")
            await self.db_manager.insert_system_log(SystemLog(timestamp=get_utc_now(), service_name='RiskManager', level='WARNING', message=f'Trade rejected: Max open positions reached', details={'reason': 'max_positions'}))
            return False
        
        # Check max daily loss
        self.current_daily_equity = await self._get_total_equity()

        if self.initial_daily_equity == 0: # Initialize if it's the very first run
            self.initial_daily_equity = self.current_daily_equity

        if self.initial_daily_equity > 0 and (self.initial_daily_equity - self.current_daily_equity) / self.initial_daily_equity > self.max_daily_loss_percent:
            self._daily_loss_exceeded = True # Set flag to halt trading for the rest of the day
            logger.critical(f"Trading halted: Max daily loss ({self.max_daily_loss_percent*100:.2f}%) exceeded. Current loss: {(self.initial_daily_equity - self.current_daily_equity) / self.initial_daily_equity * 100:.2f}%")
            await self.db_manager.insert_system_log(SystemLog(timestamp=get_utc_now(), service_name='RiskManager', level='CRITICAL', message=f'Trading halted: Max daily loss exceeded', details={'initial_equity': self.initial_daily_equity, 'current_equity': self.current_daily_equity, 'max_loss_percent': self.max_daily_loss_percent}))
            return False

        return True # All checks passed
    
    def calculate_atr(self, df: pd.DataFrame, window: int = 14) -> float:
        if df.empty or len(df) < window + 1: # Need at least window + 1 data points for ATR
            logger.warning(f"Insufficient data (len={len(df)}) for ATR calculation. Needs at least {window + 1} periods.")
            return 0.0
        df_copy = df.copy() # Avoid SettingWithCopyWarning
        df_copy['high'] = pd.to_numeric(df_copy['high'], errors='coerce')
        df_copy['low'] = pd.to_numeric(df_copy['low'], errors='coerce')
        df_copy['close'] = pd.to_numeric(df_copy['close'], errors='coerce')
        df_copy = df_copy.dropna(subset=['high', 'low', 'close'])

        if df_copy.empty: return 0.0

        atr_series = ta.volatility.AverageTrueRange(df_copy['high'], df_copy['low'], df_copy['close'], window=window).average_true_range()
        return atr_series.iloc[-1] if not atr_series.empty else 0.0

    def calculate_stop_loss_take_profit(self, entry_price: float, side: str, atr: float, multiplier_sl: float = 2.0, multiplier_tp: float = 3.0) -> Dict[str, Optional[float]]:
        if atr <= 0: # ATR cannot be zero or negative
            logger.warning("ATR is zero or negative, cannot calculate SL/TP. Check market data and ATR calculation.")
            return {"stop_loss": None, "take_profit": None}
        
        stop_loss_price = None
        take_profit_price = None

        if side == 'BUY':
            stop_loss_price = entry_price - (multiplier_sl * atr)
            take_profit_price = entry_price + (multiplier_tp * atr)
        elif side == 'SELL':
            stop_loss_price = entry_price + (multiplier_sl * atr)
            take_profit_price = entry_price - (multiplier_tp * atr)
        
        # Ensure prices are not negative and are reasonable (e.g., above 0.00000001)
        if stop_loss_price is not None: stop_loss_price = max(0.00000001, stop_loss_price)
        if take_profit_price is not None: take_profit_price = max(0.00000001, take_profit_price)

        return {"stop_loss": stop_loss_price, "take_profit": take_profit_price}

    async def check_and_update_open_positions(self):
        open_positions = await self.db_manager.get_open_positions()
        if not open_positions: return

        tasks = []
        for pos_data in open_positions:
            tasks.append(self._update_single_position(pos_data))
        await asyncio.gather(*tasks)

    async def _update_single_position(self, pos_data: Dict[str, Any]):
        symbol = pos_data['symbol']
        entry_price = float(pos_data['entry_price'])
        quantity = float(pos_data['quantity'])
        side = pos_data['side']
        
        current_price = await self.binance_client.get_current_price(symbol)
        if current_price is None:
            logger.warning(f"Could not get current price for {symbol} to update position. Skipping.")
            return
        
        unrealized_pnl = 0.0
        if side == 'BUY':
            unrealized_pnl = (current_price - entry_price) * quantity
        elif side == 'SELL': # For short positions, PnL is inverse
            unrealized_pnl = (entry_price - current_price) * quantity

        # Update the open position in DB
        updated_pos = OpenPosition(
            symbol=symbol,
            entry_price=entry_price,
            quantity=quantity,
            side=side,
            current_price=current_price,
            unrealized_pnl=unrealized_pnl,
            stop_loss_price=float(pos_data['stop_loss_price']) if pos_data['stop_loss_price'] else None,
            take_profit_price=float(pos_data['take_profit_price']) if pos_data['take_profit_price'] else None,
            timestamp=pos_data['timestamp'],
            trade_ids=pos_data['trade_ids']
        )
        await self.db_manager.upsert_open_position(updated_pos)
        logger.debug(f"Updated position for {symbol}: Current Price={current_price:.4f}, Unrealized PnL={unrealized_pnl:.2f}")

    async def update_portfolio_history(self):
        total_equity = await self._get_total_equity()
        if total_equity == 0: return

        balances = await self.binance_client.get_account_balance()
        current_time = get_utc_now()

        for balance in balances:
            asset = balance['asset']
            free = float(balance['free'])
            locked = float(balance['locked'])
            total = free + locked
            usd_value = 0.0

            if asset == 'USDT':
                usd_value = total
            elif total > 0: # Only fetch price if there's a non-USDT asset held
                symbol = f"{asset}USDT"
                price = await self.binance_client.get_current_price(symbol)
                if price: # Only update usd_value if price is found
                    usd_value = total * price
                else:
                    logger.warning(f"Could not get price for {symbol} to calculate USD value for portfolio history. Value will be 0.")

            # Record entry if asset has value or if it's USDT (even if zero for tracking total equity)
            if total > 0 or asset == 'USDT': 
                portfolio_entry = PortfolioHistory(
                    timestamp=current_time,
                    asset=asset,
                    free_balance=free,
                    locked_balance=locked,
                    usd_value=usd_value,
                    total_usd_equity=total_equity # Total equity is the same for all assets at this timestamp
                )
                await self.db_manager.insert_portfolio_history(portfolio_entry)
        logger.info(f"Updated portfolio history. Total equity: {total_equity:.2f} USDT")
