"""
Trading Orchestrator - Coordinates trade execution, model training, and profit optimization
Runs as a background service managing the complete trading workflow
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import json

from backend.trading_service.trade_executor import TradeExecutor, RiskManager
from backend.model_service.continuous_trainer import ContinuousTrainer
from backend.model_service.profit_optimizer import ProfitOptimizer
from backend.shared.db_manager import DBManager
from backend.config_manager import ConfigManager
from backend.shared.exchange_factory import ExchangeFactory

logger = logging.getLogger(__name__)


@dataclass
class TradingState:
    """Current state of the trading system"""
    is_running: bool = False
    last_training_time: Optional[datetime] = None
    last_trade_check_time: Optional[datetime] = None
    total_trades_executed: int = 0
    total_profit: float = 0.0
    active_positions: int = 0
    training_in_progress: bool = False
    error_count: int = 0
    last_error: Optional[str] = None


class TradingOrchestrator:
    """Orchestrates all trading operations"""
    
    def __init__(self, db_manager: DBManager, config_manager: ConfigManager):
        self.db_manager = db_manager
        self.config_manager = config_manager
        self.state = TradingState()
        
        # Initialize components
        self.exchange_factory = ExchangeFactory(config_manager)
        self.trade_executor = None
        self.continuous_trainer = None
        self.profit_optimizer = None
        self.risk_manager = None
        
        # Trading parameters
        self.trading_config = config_manager.get_trading_config()
        self.model_config = config_manager.get_model_config()
        self.data_config = config_manager.get_data_config()
        
        # Tracking
        self.trade_history: List[Dict[str, Any]] = []
        self.training_history: List[Dict[str, Any]] = []
        self.performance_metrics: Dict[str, Any] = {}
        
    async def initialize(self):
        """Initialize all trading components"""
        try:
            logger.info("Initializing Trading Orchestrator...")
            
            # Get primary exchange
            exchange_config = self.config_manager.get_exchange_config('binance')
            if not exchange_config or not exchange_config.get('api_key'):
                logger.warning("No exchange configured, using mock mode")
                exchange = None
            else:
                exchange = await self.exchange_factory.get_exchange('binance')
            
            # Initialize components
            from backend.model_service.model_manager import ModelManager
            model_manager = ModelManager(self.db_manager)
            
            self.trade_executor = TradeExecutor(exchange, self.db_manager, self.config_manager)
            self.continuous_trainer = ContinuousTrainer(self.db_manager, model_manager, self.config_manager)
            self.profit_optimizer = ProfitOptimizer(self.db_manager, self.config_manager)
            self.risk_manager = RiskManager(
                max_risk_per_trade=self.trading_config.risk_per_trade,
                max_positions=self.trading_config.max_positions,
                max_daily_loss=self.trading_config.max_daily_loss
            )
            
            logger.info("Trading Orchestrator initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Trading Orchestrator: {e}")
            self.state.last_error = str(e)
            return False
    
    async def start(self):
        """Start the trading orchestrator"""
        if self.state.is_running:
            logger.warning("Trading Orchestrator already running")
            return
        
        if not await self.initialize():
            raise RuntimeError("Failed to initialize Trading Orchestrator")
        
        self.state.is_running = True
        logger.info("Trading Orchestrator started")
        
        # Start background tasks
        asyncio.create_task(self._training_loop())
        asyncio.create_task(self._trading_loop())
        asyncio.create_task(self._monitoring_loop())
    
    async def stop(self):
        """Stop the trading orchestrator"""
        self.state.is_running = False
        logger.info("Trading Orchestrator stopped")
    
    async def _training_loop(self):
        """Continuous model training loop"""
        while self.state.is_running:
            try:
                if self.continuous_trainer is None:
                    await asyncio.sleep(60)
                    continue
                
                # Check if retraining is needed
                now = datetime.utcnow()
                if self.state.last_training_time is None or \
                   (now - self.state.last_training_time).total_seconds() > \
                   self.model_config.retrain_interval_hours * 3600:
                    
                    self.state.training_in_progress = True
                    logger.info("Starting model training...")
                    
                    # Train models for each symbol
                    symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'ADAUSDT', 'XRPUSDT']
                    
                    for symbol in symbols:
                        try:
                            results = await self.continuous_trainer.train_all_models(
                                symbol=symbol,
                                interval='1h'
                            )
                            
                            # Store training results
                            training_record = {
                                'timestamp': datetime.utcnow().isoformat(),
                                'symbol': symbol,
                                'interval': '1h',
                                'results': results,
                                'best_model': max(results, key=lambda x: x.get('accuracy', 0))['model_name'] if results else None
                            }
                            self.training_history.append(training_record)
                            
                            logger.info(f"Training completed for {symbol}")
                            
                        except Exception as e:
                            logger.error(f"Training failed for {symbol}: {e}")
                            self.state.error_count += 1
                    
                    # Optimize model weights
                    try:
                        await self.continuous_trainer.optimize_model_weights('BTCUSDT', '1h')
                        logger.info("Model weights optimized")
                    except Exception as e:
                        logger.error(f"Weight optimization failed: {e}")
                    
                    self.state.last_training_time = now
                    self.state.training_in_progress = False
                
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                logger.error(f"Training loop error: {e}")
                self.state.error_count += 1
                self.state.last_error = str(e)
                await asyncio.sleep(60)
    
    async def _trading_loop(self):
        """Main trading execution loop"""
        while self.state.is_running:
            try:
                if self.trade_executor is None or self.continuous_trainer is None:
                    await asyncio.sleep(60)
                    continue
                
                # Get latest predictions for each symbol
                symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'ADAUSDT', 'XRPUSDT']
                
                for symbol in symbols:
                    try:
                        # Get latest predictions
                        predictions = await self.db_manager.get_latest_predictions_for_symbol(symbol, '1h')
                        
                        if not predictions:
                            continue
                        
                        # Get best prediction (highest confidence)
                        best_pred = max(predictions, key=lambda x: x.get('confidence', 0))
                        
                        # Check confidence threshold
                        if best_pred.get('confidence', 0) < self.model_config.confidence_threshold:
                            continue
                        
                        # Get signal
                        signal = best_pred.get('signal', 'HOLD')
                        
                        if signal in ['BUY', 'SELL']:
                            # Check risk management
                            account_balance = await self._get_account_balance()
                            
                            if not self.risk_manager.can_open_position(account_balance):
                                logger.warning(f"Risk limit reached, skipping {symbol}")
                                continue
                            
                            # Execute trade
                            logger.info(f"Executing {signal} signal for {symbol}")
                            
                            trade = await self.trade_executor.execute_trade(
                                symbol=symbol,
                                signal=signal,
                                entry_price=best_pred.get('price', 0),
                                confidence=best_pred.get('confidence', 0),
                                atr=best_pred.get('atr', 0)
                            )
                            
                            if trade:
                                self.state.total_trades_executed += 1
                                logger.info(f"Trade executed: {trade.symbol} {trade.side}")
                        
                    except Exception as e:
                        logger.error(f"Trading error for {symbol}: {e}")
                        self.state.error_count += 1
                
                # Check stop loss and take profit
                await self.trade_executor.check_stop_loss_take_profit()
                
                self.state.last_trade_check_time = datetime.utcnow()
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Trading loop error: {e}")
                self.state.error_count += 1
                self.state.last_error = str(e)
                await asyncio.sleep(60)
    
    async def _monitoring_loop(self):
        """Monitor trading performance and update metrics"""
        while self.state.is_running:
            try:
                # Get open positions
                open_positions = await self.trade_executor.get_open_trades()
                self.state.active_positions = len(open_positions)
                
                # Get trading stats
                stats = self.trade_executor.get_trading_stats()
                self.performance_metrics = {
                    'total_trades': stats.get('total_trades', 0),
                    'winning_trades': stats.get('winning_trades', 0),
                    'losing_trades': stats.get('losing_trades', 0),
                    'win_rate': stats.get('win_rate', 0),
                    'total_profit': stats.get('total_profit', 0),
                    'profit_factor': stats.get('profit_factor', 0),
                    'avg_win': stats.get('avg_win', 0),
                    'avg_loss': stats.get('avg_loss', 0),
                    'max_drawdown': stats.get('max_drawdown', 0),
                    'sharpe_ratio': stats.get('sharpe_ratio', 0),
                    'active_positions': self.state.active_positions,
                    'training_in_progress': self.state.training_in_progress,
                    'last_training': self.state.last_training_time.isoformat() if self.state.last_training_time else None,
                    'error_count': self.state.error_count,
                    'last_error': self.state.last_error
                }
                
                logger.debug(f"Performance metrics: {self.performance_metrics}")
                
                await asyncio.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(30)
    
    async def _get_account_balance(self) -> float:
        """Get current account balance"""
        try:
            if self.trade_executor and self.trade_executor.exchange:
                balance = await self.trade_executor.exchange.get_balance()
                return balance.get('total', 0)
            return 10000.0  # Default mock balance
        except Exception as e:
            logger.error(f"Failed to get account balance: {e}")
            return 10000.0
    
    def get_state(self) -> Dict[str, Any]:
        """Get current orchestrator state"""
        return {
            'is_running': self.state.is_running,
            'total_trades_executed': self.state.total_trades_executed,
            'active_positions': self.state.active_positions,
            'training_in_progress': self.state.training_in_progress,
            'last_training': self.state.last_training_time.isoformat() if self.state.last_training_time else None,
            'last_trade_check': self.state.last_trade_check_time.isoformat() if self.state.last_trade_check_time else None,
            'error_count': self.state.error_count,
            'last_error': self.state.last_error,
            'performance_metrics': self.performance_metrics
        }
    
    def get_training_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get training history"""
        return self.training_history[-limit:]
    
    def get_trade_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get trade history"""
        return self.trade_history[-limit:]
    
    async def execute_manual_trade(self, symbol: str, signal: str, amount: float) -> Optional[Dict[str, Any]]:
        """Execute a manual trade"""
        try:
            if not self.trade_executor:
                raise RuntimeError("Trade executor not initialized")
            
            trade = await self.trade_executor.execute_trade(
                symbol=symbol,
                signal=signal,
                entry_price=0,
                confidence=1.0,
                atr=0
            )
            
            if trade:
                self.state.total_trades_executed += 1
                return {
                    'success': True,
                    'trade_id': trade.id,
                    'symbol': trade.symbol,
                    'side': trade.side,
                    'entry_price': trade.entry_price,
                    'quantity': trade.quantity
                }
            
            return {'success': False, 'error': 'Trade execution failed'}
            
        except Exception as e:
            logger.error(f"Manual trade execution failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def close_manual_trade(self, symbol: str, exit_price: float) -> Optional[Dict[str, Any]]:
        """Close a manual trade"""
        try:
            if not self.trade_executor:
                raise RuntimeError("Trade executor not initialized")
            
            result = await self.trade_executor.close_trade(
                symbol=symbol,
                exit_price=exit_price,
                reason='manual'
            )
            
            return {'success': True, 'result': result}
            
        except Exception as e:
            logger.error(f"Manual trade closure failed: {e}")
            return {'success': False, 'error': str(e)}
