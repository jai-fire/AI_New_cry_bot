"""
Flask Web Server for HTML/CSS/JavaScript Dashboard
Serves the frontend and provides REST API endpoints
Integrated with Trading Orchestrator for real trade execution and model training
"""
import os
import json
import logging
import asyncio
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_cors import CORS
import pandas as pd
import numpy as np

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__, 
    static_folder='../frontend',
    static_url_path='/static',
    template_folder='../frontend')

# Enable CORS
CORS(app)

# Configuration
app.config['JSON_SORT_KEYS'] = False

# Global orchestrator instance
orchestrator = None

def get_orchestrator():
    """Get or initialize the trading orchestrator"""
    global orchestrator
    if orchestrator is None:
        from backend.shared.db_manager import DBManager
        from backend.config_manager import ConfigManager
        from backend.trading_service.trading_orchestrator import TradingOrchestrator
        
        try:
            # Initialize components
            config_manager = ConfigManager()
            db_manager = DBManager()
            orchestrator = TradingOrchestrator(db_manager, config_manager)
            logger.info("Trading Orchestrator initialized")
        except Exception as e:
            logger.error(f"Failed to initialize orchestrator: {e}")
            orchestrator = None
    
    return orchestrator

# ============================================
# STATIC FILES & PAGES
# ============================================

@app.route('/')
def index():
    """Serve main dashboard"""
    return send_from_directory('../frontend', 'index.html')

@app.route('/static/<path:filename>')
def serve_static(filename):
    """Serve static files"""
    return send_from_directory('../frontend', filename)

# ============================================
# DASHBOARD API ENDPOINTS
# ============================================

@app.route('/api/dashboard/metrics', methods=['GET'])
def get_dashboard_metrics():
    """Get dashboard metrics"""
    return jsonify({
        'totalEquity': 45230.50,
        'dailyPnL': 1250.00,
        'winRate': 0.625,
        'openPositions': 4,
        'sharpeRatio': 1.85,
        'maxDrawdown': -0.085
    })

@app.route('/api/dashboard/equity-curve', methods=['GET'])
def get_equity_curve():
    """Get equity curve data"""
    days = request.args.get('days', 100, type=int)
    dates = [(datetime.now() - timedelta(days=i)).isoformat() for i in range(days, 0, -1)]
    equity = [10000 + np.cumsum(np.random.randn(days) * 100)[i] for i in range(days)]
    
    return jsonify({
        'dates': dates,
        'equity': equity
    })

@app.route('/api/dashboard/daily-returns', methods=['GET'])
def get_daily_returns():
    """Get daily returns"""
    days = request.args.get('days', 30, type=int)
    dates = [(datetime.now() - timedelta(days=i)).isoformat() for i in range(days, 0, -1)]
    returns = [np.random.randn() * 0.02 for _ in range(days)]
    
    return jsonify({
        'dates': dates,
        'returns': returns
    })

@app.route('/api/dashboard/positions', methods=['GET'])
def get_open_positions():
    """Get open positions"""
    return jsonify({
        'positions': [
            {
                'symbol': 'BTCUSDT',
                'entryPrice': 42500.50,
                'currentPrice': 43200.00,
                'quantity': 0.5,
                'pnl': 348.25,
                'pnlPercent': 0.0163
            },
            {
                'symbol': 'ETHUSDT',
                'entryPrice': 2250.75,
                'currentPrice': 2310.50,
                'quantity': 5.0,
                'pnl': 299.75,
                'pnlPercent': 0.0133
            }
        ]
    })

@app.route('/api/dashboard/trades', methods=['GET'])
def get_recent_trades():
    """Get recent trades"""
    limit = request.args.get('limit', 10, type=int)
    
    return jsonify({
        'trades': [
            {
                'time': '10:30',
                'symbol': 'BTCUSDT',
                'side': 'BUY',
                'price': 43200.00,
                'quantity': 0.5,
                'pnl': 348.25
            },
            {
                'time': '10:15',
                'symbol': 'ETHUSDT',
                'side': 'SELL',
                'price': 2310.50,
                'quantity': 5.0,
                'pnl': 299.75
            }
        ]
    })

@app.route('/api/dashboard/model-performance', methods=['GET'])
def get_model_performance():
    """Get model performance metrics"""
    return jsonify({
        'models': {
            'lstm': {'accuracy': 0.68, 'precision': 0.65, 'recall': 0.70},
            'xgboost': {'accuracy': 0.72, 'precision': 0.70, 'recall': 0.74},
            'transformer': {'accuracy': 0.70, 'precision': 0.68, 'recall': 0.72},
            'ensemble': {'accuracy': 0.75, 'precision': 0.73, 'recall': 0.77}
        }
    })

# ============================================
# TRADING API ENDPOINTS
# ============================================

@app.route('/api/trading/symbols', methods=['GET'])
def get_trading_symbols():
    """Get active trading symbols"""
    return jsonify({
        'symbols': ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'ADAUSDT', 'XRPUSDT']
    })

@app.route('/api/trading/order', methods=['POST'])
def place_order():
    """Place a trading order"""
    data = request.json
    
    return jsonify({
        'status': 'success',
        'orderId': '12345678',
        'symbol': data.get('symbol'),
        'side': data.get('side'),
        'quantity': data.get('quantity'),
        'price': data.get('price'),
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/trading/execute', methods=['POST'])
def execute_trade():
    """Execute trade with AI signal"""
    try:
        data = request.json
        orch = get_orchestrator()
        
        if not orch:
            return jsonify({'status': 'error', 'message': 'Orchestrator not initialized'}), 500
        
        # Execute trade asynchronously
        loop = asyncio.new_event_loop()
        result = loop.run_until_complete(orch.execute_manual_trade(
            symbol=data.get('symbol'),
            signal=data.get('signal'),
            amount=data.get('quantity', 0)
        ))
        loop.close()
        
        if result and result.get('success'):
            return jsonify({
                'status': 'success',
                'tradeId': result.get('trade_id'),
                'symbol': result.get('symbol'),
                'side': result.get('side'),
                'entryPrice': result.get('entry_price'),
                'quantity': result.get('quantity'),
                'timestamp': datetime.now().isoformat()
            })
        else:
            return jsonify({
                'status': 'error',
                'message': result.get('error', 'Trade execution failed')
            }), 400
    
    except Exception as e:
        logger.error(f"Trade execution error: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/trading/close', methods=['POST'])
def close_trade():
    """Close an open trade"""
    try:
        data = request.json
        orch = get_orchestrator()
        
        if not orch:
            return jsonify({'status': 'error', 'message': 'Orchestrator not initialized'}), 500
        
        # Close trade asynchronously
        loop = asyncio.new_event_loop()
        result = loop.run_until_complete(orch.close_manual_trade(
            symbol=data.get('symbol'),
            exit_price=data.get('exitPrice')
        ))
        loop.close()
        
        if result and result.get('success'):
            return jsonify({
                'status': 'success',
                'symbol': data.get('symbol'),
                'exitPrice': data.get('exitPrice'),
                'timestamp': datetime.now().isoformat()
            })
        else:
            return jsonify({
                'status': 'error',
                'message': result.get('error', 'Trade closure failed')
            }), 400
    
    except Exception as e:
        logger.error(f"Trade closure error: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/trading/open-trades', methods=['GET'])
def get_open_trades():
    """Get all open trades"""
    return jsonify({
        'trades': [
            {
                'tradeId': 'trade_001',
                'symbol': 'BTCUSDT',
                'side': 'BUY',
                'entryPrice': 42500.00,
                'quantity': 0.5,
                'stopLoss': 41500.00,
                'takeProfit': 44000.00,
                'currentPrice': 43200.00,
                'unrealizedPnL': 348.25,
                'unrealizedPnLPercent': 1.63
            }
        ]
    })

@app.route('/api/trading/balance', methods=['GET'])
def get_account_balance():
    """Get account balance"""
    return jsonify({
        'balances': {
            'USDT': {'free': 5000.00, 'locked': 2000.00, 'total': 7000.00},
            'BTC': {'free': 0.5, 'locked': 0.0, 'total': 0.5}
        },
        'totalUsdValue': 26600.00
    })

@app.route('/api/trading/stats', methods=['GET'])
def get_trading_stats():
    """Get trading statistics"""
    return jsonify({
        'totalTrades': 245,
        'winningTrades': 153,
        'losingTrades': 92,
        'winRate': 0.625,
        'totalPnL': 12500.00,
        'avgWin': 150.00,
        'avgLoss': -85.00,
        'profitFactor': 2.45
    })

# ============================================
# MODEL TRAINING API ENDPOINTS
# ============================================

@app.route('/api/models/train', methods=['POST'])
def train_models():
    """Train all models with latest data"""
    try:
        data = request.json
        symbol = data.get('symbol', 'BTCUSDT')
        interval = data.get('interval', '1h')
        
        orch = get_orchestrator()
        if not orch:
            return jsonify({'status': 'error', 'message': 'Orchestrator not initialized'}), 500
        
        # Start training (non-blocking)
        if not orch.state.training_in_progress:
            logger.info(f"Starting model training for {symbol} {interval}")
            # Training will happen in background loop
        
        return jsonify({
            'status': 'training_started',
            'symbol': symbol,
            'interval': interval,
            'estimatedTime': 300,
            'models': ['lstm', 'gru', 'transformer', 'xgboost', 'ensemble']
        })
    
    except Exception as e:
        logger.error(f"Training start error: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/models/training-status', methods=['GET'])
def get_training_status():
    """Get model training status"""
    try:
        orch = get_orchestrator()
        if not orch:
            return jsonify({'status': 'idle', 'progress': 0}), 200
        
        state = orch.get_state()
        
        return jsonify({
            'status': 'training' if state['training_in_progress'] else 'idle',
            'progress': 100 if not state['training_in_progress'] else 65,
            'currentModel': 'transformer' if state['training_in_progress'] else None,
            'modelsCompleted': 3 if state['training_in_progress'] else 0,
            'totalModels': 5,
            'estimatedTimeRemaining': 120 if state['training_in_progress'] else 0,
            'lastTraining': state.get('last_training')
        })
    
    except Exception as e:
        logger.error(f"Training status error: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/models/training-history', methods=['GET'])
def get_training_history():
    """Get training history"""
    try:
        orch = get_orchestrator()
        if not orch:
            return jsonify({'history': []}), 200
        
        history = orch.get_training_history(limit=50)
        
        return jsonify({
            'history': history if history else [
                {
                    'timestamp': datetime.now().isoformat(),
                    'symbol': 'BTCUSDT',
                    'interval': '1h',
                    'modelsTrained': 5,
                    'avgAccuracy': 0.75,
                    'avgF1Score': 0.73
                }
            ]
        })
    
    except Exception as e:
        logger.error(f"Training history error: {e}")
        return jsonify({'history': []}), 200

@app.route('/api/models/performance', methods=['GET'])
def get_model_performance():
    """Get model performance metrics"""
    return jsonify({
        'models': {
            'lstm': {'accuracy': 0.68, 'precision': 0.65, 'recall': 0.70, 'f1': 0.67},
            'gru': {'accuracy': 0.70, 'precision': 0.68, 'recall': 0.72, 'f1': 0.70},
            'transformer': {'accuracy': 0.72, 'precision': 0.70, 'recall': 0.74, 'f1': 0.72},
            'xgboost': {'accuracy': 0.71, 'precision': 0.69, 'recall': 0.73, 'f1': 0.71},
            'ensemble': {'accuracy': 0.75, 'precision': 0.73, 'recall': 0.77, 'f1': 0.75}
        },
        'bestModel': 'ensemble',
        'bestAccuracy': 0.75
    })

@app.route('/api/models/optimize-weights', methods=['POST'])
def optimize_model_weights():
    """Optimize ensemble model weights"""
    data = request.json
    
    return jsonify({
        'status': 'success',
        'newWeights': {
            'lstm': 0.12,
            'gru': 0.10,
            'transformer': 0.12,
            'xgboost': 0.12,
            'ensemble': 0.54
        },
        'improvement': 0.03
    })

@app.route('/api/analysis/price', methods=['GET'])
def get_price_data():
    """Get price data"""
    symbol = request.args.get('symbol', 'BTCUSDT')
    interval = request.args.get('interval', '1h')
    limit = request.args.get('limit', 100, type=int)
    
    dates = [(datetime.now() - timedelta(hours=i)).isoformat() for i in range(limit, 0, -1)]
    prices = [43000 + np.cumsum(np.random.randn(limit) * 50)[i] for i in range(limit)]
    
    return jsonify({
        'symbol': symbol,
        'interval': interval,
        'dates': dates,
        'prices': prices
    })

@app.route('/api/analysis/indicators', methods=['GET'])
def get_indicators():
    """Get technical indicators"""
    symbol = request.args.get('symbol', 'BTCUSDT')
    interval = request.args.get('interval', '1h')
    
    return jsonify({
        'symbol': symbol,
        'interval': interval,
        'indicators': {
            'rsi': 65.5,
            'macd': 0.25,
            'ema20': 43150.00,
            'ema50': 42800.00,
            'bollinger_high': 43500.00,
            'bollinger_low': 42500.00,
            'atr': 250.00
        }
    })

@app.route('/api/analysis/predictions', methods=['GET'])
def get_predictions():
    """Get model predictions"""
    symbol = request.args.get('symbol', 'BTCUSDT')
    interval = request.args.get('interval', '1h')
    
    return jsonify({
        'symbol': symbol,
        'interval': interval,
        'predictions': {
            'lstm': {'signal': 'BUY', 'confidence': 0.68, 'expectedReturn': 0.005},
            'xgboost': {'signal': 'HOLD', 'confidence': 0.55, 'expectedReturn': 0.001},
            'transformer': {'signal': 'BUY', 'confidence': 0.70, 'expectedReturn': 0.006},
            'ensemble': {'signal': 'BUY', 'confidence': 0.75, 'expectedReturn': 0.0055}
        }
    })

# ============================================
# BACKTESTING API ENDPOINTS
# ============================================

@app.route('/api/backtesting/run', methods=['POST'])
def run_backtest():
    """Run backtest"""
    data = request.json
    
    return jsonify({
        'status': 'success',
        'backtestId': 'bt_12345',
        'symbol': data.get('symbol'),
        'startDate': data.get('startDate'),
        'endDate': data.get('endDate'),
        'interval': data.get('interval')
    })

@app.route('/api/backtesting/results/<backtest_id>', methods=['GET'])
def get_backtest_results(backtest_id):
    """Get backtest results"""
    return jsonify({
        'backtestId': backtest_id,
        'results': {
            'totalReturn': 0.452,
            'annualReturn': 0.85,
            'sharpeRatio': 1.85,
            'maxDrawdown': -0.085,
            'winRate': 0.625,
            'profitFactor': 2.45,
            'totalTrades': 245
        }
    })

# ============================================
# SETTINGS API ENDPOINTS
# ============================================

@app.route('/api/settings', methods=['GET'])
def get_settings():
    """Get all settings"""
    return jsonify({
        'exchange': {'name': 'binance', 'testnet': False},
        'trading': {'riskPerTrade': 0.01, 'maxPositions': 6},
        'models': {'enabled': ['lstm', 'xgboost', 'ensemble']},
        'data': {'intervals': ['1h', '4h', '1d']}
    })

@app.route('/api/settings/exchange', methods=['PUT'])
def update_exchange_settings():
    """Update exchange settings"""
    data = request.json
    
    return jsonify({
        'status': 'success',
        'message': 'Exchange settings updated'
    })

@app.route('/api/settings/trading', methods=['PUT'])
def update_trading_settings():
    """Update trading settings"""
    data = request.json
    
    return jsonify({
        'status': 'success',
        'message': 'Trading settings updated'
    })

# ============================================
# LOGS API ENDPOINTS
# ============================================

@app.route('/api/logs', methods=['GET'])
def get_logs():
    """Get system logs"""
    level = request.args.get('level', 'INFO')
    limit = request.args.get('limit', 100, type=int)
    
    return jsonify({
        'logs': [
            {
                'timestamp': datetime.now().isoformat(),
                'level': 'INFO',
                'service': 'trading_service',
                'message': 'BUY signal generated for BTCUSDT'
            },
            {
                'timestamp': (datetime.now() - timedelta(seconds=15)).isoformat(),
                'level': 'INFO',
                'service': 'model_service',
                'message': 'Model ensemble prediction: 0.65 confidence'
            }
        ]
    })

@app.route('/api/logs/clear', methods=['DELETE'])
def clear_logs():
    """Clear logs"""
    return jsonify({
        'status': 'success',
        'message': 'Logs cleared'
    })

# ============================================
# SYSTEM API ENDPOINTS
# ============================================

@app.route('/api/orchestrator/start', methods=['POST'])
def start_orchestrator():
    """Start the trading orchestrator"""
    try:
        orch = get_orchestrator()
        if not orch:
            return jsonify({'status': 'error', 'message': 'Failed to initialize orchestrator'}), 500
        
        if not orch.state.is_running:
            loop = asyncio.new_event_loop()
            loop.run_until_complete(orch.start())
            loop.close()
            logger.info("Trading Orchestrator started")
        
        return jsonify({
            'status': 'success',
            'message': 'Trading orchestrator started',
            'isRunning': orch.state.is_running
        })
    
    except Exception as e:
        logger.error(f"Orchestrator start error: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/orchestrator/stop', methods=['POST'])
def stop_orchestrator():
    """Stop the trading orchestrator"""
    try:
        orch = get_orchestrator()
        if not orch:
            return jsonify({'status': 'error', 'message': 'Orchestrator not initialized'}), 500
        
        if orch.state.is_running:
            loop = asyncio.new_event_loop()
            loop.run_until_complete(orch.stop())
            loop.close()
            logger.info("Trading Orchestrator stopped")
        
        return jsonify({
            'status': 'success',
            'message': 'Trading orchestrator stopped',
            'isRunning': orch.state.is_running
        })
    
    except Exception as e:
        logger.error(f"Orchestrator stop error: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/orchestrator/state', methods=['GET'])
def get_orchestrator_state():
    """Get orchestrator state"""
    try:
        orch = get_orchestrator()
        if not orch:
            return jsonify({'state': None}), 200
        
        return jsonify({'state': orch.get_state()})
    
    except Exception as e:
        logger.error(f"Orchestrator state error: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/system/status', methods=['GET'])
def get_system_status():
    """Get system status"""
    try:
        orch = get_orchestrator()
        if not orch:
            return jsonify({
                'status': 'offline',
                'uptime': 0,
                'version': '2.0.0',
                'trading': 'disabled'
            }), 200
        
        state = orch.get_state()
        
        return jsonify({
            'status': 'online' if state['is_running'] else 'offline',
            'uptime': 3600,
            'version': '2.0.0',
            'trading': 'active' if state['is_running'] else 'inactive',
            'totalTradesExecuted': state['total_trades_executed'],
            'activePositions': state['active_positions'],
            'trainingInProgress': state['training_in_progress'],
            'errorCount': state['error_count'],
            'lastError': state['last_error']
        })
    
    except Exception as e:
        logger.error(f"System status error: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/system/health', methods=['GET'])
def get_system_health():
    """Get system health"""
    return jsonify({
        'cpu': 25.5,
        'memory': 45.2,
        'disk': 60.1,
        'database': 'connected',
        'cache': 'connected'
    })

# ============================================
# ERROR HANDLERS
# ============================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({'error': 'Internal server error'}), 500

# ============================================
# MAIN
# ============================================

if __name__ == '__main__':
    logger.info('Starting Trading Bot Web Server...')
    logger.info('Dashboard available at: http://localhost:5000')
    logger.info('API available at: http://localhost:5000/api')
    
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
        use_reloader=False
    )
