import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta
import pytz
import pandas as pd

from backend.shared.utils import setup_logging, get_config, get_utc_now, TIME_FRAMES
from backend.shared.db_manager import DBManager
from backend.shared.binance_client import BinanceClientWrapper
from backend.trading_service.risk_manager import RiskManager
from backend.trading_service.trade_executor import TradeExecutor
from backend.model_service.profit_optimizer import ProfitOptimizer # To get optimal sizing

logger = setup_logging('trading_service_main.py')
config = get_config()

class TradingService:
    def __init__(self):
        self.db_manager = DBManager()
        self.binance_client = BinanceClientWrapper()
        self.risk_manager = RiskManager(
            self.db_manager, self.binance_client, 
            max_positions=config['MAX_POSITIONS'],
            risk_per_trade_percent=config['RISK_PER_TRADE_PERCENT'],
            max_daily_loss_percent=config['MAX_DAILY_LOSS_PERCENT']
        )
        self.trade_executor = TradeExecutor(self.binance_client, self.db_manager, self.risk_manager)
        self.profit_optimizer = ProfitOptimizer(initial_capital=config.get('INITIAL_TRADING_CAPITAL', 1000.0)) # Pass initial capital
        self.scheduler = AsyncIOScheduler(timezone=config['TIMEZONE'])
        self.active_symbols = set() # Symbols we are currently interested in trading

    async def _update_active_symbols_from_db(self):
        # Fetch all unique symbols from market_data table that are recently active
        try:
            async with self.db_manager._pool.acquire() as conn:
                # Consider all symbols that have recent market data or feature data (last 2 days to be safe)
                symbols_market = await conn.fetch("SELECT DISTINCT symbol FROM market_data WHERE open_time > NOW() - INTERVAL '2 day'")
                symbols_features = await conn.fetch("SELECT DISTINCT symbol FROM features WHERE timestamp > NOW() - INTERVAL '2 day'")
            self.active_symbols = {s['symbol'] for s in symbols_market} | {s['symbol'] for s in symbols_features}
            logger.info(f"Updated active symbols from DB: {len(self.active_symbols)} symbols.")
        except Exception as e:
            logger.error(f"Failed to update active symbols from DB: {e}")

    async def _monitor_positions_and_pnl(self):
        logger.info("Monitoring open positions and PnL...")
        await self.risk_manager.check_and_update_open_positions()
        await self.trade_executor.check_stop_loss_take_profit()
        await self.risk_manager.update_portfolio_history()
        logger.info("Finished monitoring positions and PnL.")

    async def _evaluate_and_place_trades(self):
        logger.info("Evaluating trade opportunities...")
        if not self.active_symbols:
            await self._update_active_symbols_from_db()
            if not self.active_symbols:
                logger.warning("No active symbols to evaluate for trades. Please ensure data_service is running.")
                return

        evaluation_tasks = []
        for symbol in list(self.active_symbols):
            # Fetch the latest ensemble prediction (or other signal sources)
            # Use 1m for live signals, ensuring it's the latest relevant timestamp.
            latest_predictions = await self.db_manager.get_latest_predictions_for_symbol(symbol, '1m') 
            if not latest_predictions:
                logger.debug(f"No ensemble prediction for {symbol}. Skipping trade evaluation.")
                continue
            
            ensemble_df = pd.DataFrame(latest_predictions)
            ensemble_df = ensemble_df[ensemble_df['model_name'] == 'Ensemble'].sort_values('timestamp', ascending=False)
            
            if ensemble_df.empty:
                logger.debug(f"No ensemble prediction for {symbol}. Skipping trade evaluation.")
                continue

            latest_signal = ensemble_df.iloc[0]
            signal_timestamp = latest_signal['timestamp']
            current_time = get_utc_now()

            # Only consider signals that are recent (e.g., within last 5 minutes for 1m interval) plus a buffer
            if current_time - signal_timestamp > timedelta(minutes=config['DATA_COLLECTION_INTERVAL_MINUTES'] + 2): # Give buffer for processing
                logger.debug(f"Signal for {symbol} is too old (from {signal_timestamp}). Skipping.")
                continue

            signal_action = latest_signal['signal']
            # Ensure these are float and handle potential None values
            probability_up = float(latest_signal['probability_up']) if latest_signal['probability_up'] is not None else 0.5
            probability_down = float(latest_signal['probability_down']) if latest_signal['probability_down'] is not None else 0.5
            expected_return = float(latest_signal['expected_return']) if latest_signal['expected_return'] is not None else 0.0
            
            # The `signal_strength` passed to profit optimizer.calculate_position_size needs to be consistent.
            # For a BUY signal, higher probability_up means stronger signal. For SELL, higher probability_down.
            # We use the raw probability for the intended action as the `signal_strength`.
            signal_strength = 0.0 # Default neutral
            if signal_action == 'BUY':
                signal_strength = probability_up
            elif signal_action == 'SELL':
                signal_strength = probability_down # The probability of the downward movement
            # For 'HOLD', signal_strength remains 0, leading to 0 position size.

            if signal_action in ['BUY', 'SELL'] and signal_strength > 0.55: # Only consider strong signals
                logger.info(f"Trade signal: {signal_action} for {symbol} with strength {signal_strength:.2f} and expected return {expected_return:.4f}.")

                # Get current price and ATR for risk management and sizing
                current_price = await self.binance_client.get_current_price(symbol)
                if current_price is None or current_price == 0:
                    logger.warning(f"Could not get current price for {symbol}. Skipping trade evaluation.")
                    continue

                # Fetch recent market data for ATR calculation (e.g., last 24 hours of 1m data)
                recent_market_data = await self.db_manager.get_market_data(symbol, '1m', get_utc_now() - timedelta(hours=24))
                if not recent_market_data:
                    logger.warning(f"No recent market data for {symbol} to calculate ATR. Skipping.")
                    continue
                df_market = pd.DataFrame(recent_market_data)

                atr = self.risk_manager.calculate_atr(df_market, window=14) # Default ATR window
                if atr is None or atr <= 0:
                    logger.warning(f"Could not calculate valid ATR for {symbol}. Skipping trade decision.")
                    continue
                
                # Get available capital (e.g., USDT balance)
                account_balances = await self.binance_client.get_account_balance()
                usdt_balance = next((float(b['free']) for b in account_balances if b['asset'] == 'USDT'), 0.0)
                if usdt_balance <= 15.0: # Minimum capital check, allowing for min order value + buffer
                    logger.warning(f"Insufficient USDT balance ({usdt_balance:.2f}) to place trades. Skipping.")
                    continue

                # Calculate position quantity using ProfitOptimizer (which now integrates risk management for sizing)
                # `calculate_position_size` returns quantity in base asset.
                quantity_to_trade = self.profit_optimizer.calculate_position_size(
                    current_capital_usd=usdt_balance, # Use available USDT as capital for this trade
                    current_price=current_price,
                    symbol=symbol,
                    signal_strength=signal_strength, 
                    atr=atr,
                    risk_per_trade_percent=config['RISK_PER_TRADE_PERCENT']
                )

                # After calculating quantity, check Binance minimums again after normalization within TradeExecutor.
                # Min order value is typically $10 USDT equivalent on Binance.
                min_notional = 10.0 # This should ideally be fetched from symbol_info['filters']['MIN_NOTIONAL']
                if quantity_to_trade * current_price < min_notional: # Ensure minimum notional for Binance
                    logger.warning(f"Calculated position value ({quantity_to_trade * current_price:.2f} USD) is too small for {symbol}. Skipping trade.")
                    continue
                
                # Now attempt trade, trade_executor handles actual order placement and risk validation
                evaluation_tasks.append(self.trade_executor.attempt_trade(
                    symbol=symbol,
                    side=signal_action,
                    quantity=quantity_to_trade, # Pass calculated quantity directly
                    current_price=current_price,
                    atr=atr,
                    signal_source='Ensemble',
                    strategy_params={
                        'signal_strength': signal_strength,
                        'expected_return': expected_return,
                        'atr': atr # Log ATR for transparency
                    }
                ))
            else: # Signal is 'HOLD' or strength too low
                logger.debug(f"Hold signal or weak signal for {symbol}. No trade action.")
        
        await asyncio.gather(*evaluation_tasks)
        logger.info("Finished evaluating trade opportunities.")

    async def start(self):
        logger.info("Trading Service starting...")
        await self.binance_client.initialize()
        await self.db_manager._init_pool() # Ensure pool is initialized

        # Initial check and population of active symbols
        await self._update_active_symbols_from_db()
        await self._monitor_positions_and_pnl()

        # Schedule periodic tasks
        self.scheduler.add_job(
            self._monitor_positions_and_pnl,
            'interval',
            seconds=30,
            next_run_time=get_utc_now() + timedelta(seconds=30)
        )
        self.scheduler.add_job(
            self._evaluate_and_place_trades,
            'interval',
            minutes=config['DATA_COLLECTION_INTERVAL_MINUTES'],
            next_run_time=get_utc_now() + timedelta(minutes=config['DATA_COLLECTION_INTERVAL_MINUTES'] + 1) # Run slightly after data/models finish
        )
        self.scheduler.add_job(
            self._update_active_symbols_from_db,
            'interval',
            minutes=config['COIN_SCANNER_INTERVAL_MINUTES'], # Sync with data service scanner
            next_run_time=get_utc_now() + timedelta(minutes=config['COIN_SCANNER_INTERVAL_MINUTES'] / 2) # Slightly offset
        )

        self.scheduler.start()
        logger.info("Trading Service started with scheduled tasks.")

        try:
            while True:
                await asyncio.sleep(3600) # Sleep for an hour, or indefinitely
        except (asyncio.CancelledError, KeyboardInterrupt):
            logger.info("Trading Service stopping...")
            self.scheduler.shutdown()
            await self.binance_client.close()
            await self.db_manager.close_pool()

async def main():
    trading_service = TradingService()
    await trading_service.start()

if __name__ == "__main__":
    asyncio.run(main())
