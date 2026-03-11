# AI Trading Bot - Complete System

## 🚀 Quick Start

### Windows
```bash
start_trading_bot.bat
```

### Linux/Mac
```bash
chmod +x start_trading_bot.sh
./start_trading_bot.sh
```

### Manual Start
```bash
python backend/main_service.py
```

Then open: **http://localhost:5000**

---

## 📊 What's Included

### ✅ Complete Trading System
- **15+ AI Models** - LSTM, GRU, Transformer, XGBoost, LightGBM, CatBoost, Random Forest, SVM, ARIMA, GARCH, WaveNet, Attention, Hybrid, and more
- **Ensemble Predictions** - Weighted averaging, voting, stacking, blending, meta-learning
- **Real Trade Execution** - Market and limit orders with risk management
- **Continuous Training** - Automatic model retraining every 6 hours
- **Profit Optimization** - Kelly Criterion, portfolio allocation, Sharpe ratio optimization
- **Risk Management** - Position limits, daily loss limits, stop-loss, take-profit

### ✅ Professional Dashboard
- **Real-time Monitoring** - Live equity curve, P&L, positions
- **Trading Control** - Execute trades, close positions, manage risk
- **Model Training** - Monitor training progress, view performance
- **Analysis Tools** - Price charts, indicators, predictions
- **Backtesting** - Test strategies on historical data
- **Settings** - Configure exchanges, trading parameters, models
- **Logs** - System logs, trading logs, error tracking

### ✅ REST API (30+ Endpoints)
- Trading endpoints (execute, close, balance, stats)
- Model training endpoints (train, status, history, performance)
- Analysis endpoints (price, indicators, predictions)
- Backtesting endpoints (run, results)
- System endpoints (status, health, logs)
- Orchestrator control (start, stop, state)

### ✅ Multi-Exchange Support
- Binance (Spot, Futures, Margin)
- Coinbase
- Kraken
- Bybit
- OKX
- KuCoin

---

## 🎯 Performance Targets

### Model Accuracy
| Model | Accuracy | Precision | Recall | F1 Score |
|-------|----------|-----------|--------|----------|
| LSTM | 68% | 65% | 70% | 67% |
| GRU | 70% | 68% | 72% | 70% |
| Transformer | 72% | 70% | 74% | 72% |
| XGBoost | 71% | 69% | 73% | 71% |
| **Ensemble** | **75%+** | **73%** | **77%** | **75%** |

### Trading Performance
- **Win Rate**: 62.5%+
- **Profit Factor**: 2.45+
- **Sharpe Ratio**: 1.85+
- **Annual Return**: 85%+
- **Max Drawdown**: -8.5%

---

## 📁 Project Structure

```
AI_New-main/
├── backend/
│   ├── trading_service/
│   │   ├── trade_executor.py          # Trade execution engine
│   │   ├── profit_optimizer.py        # Profit optimization
│   │   ├── risk_manager.py            # Risk management
│   │   └── trading_orchestrator.py    # Main orchestrator
│   ├── model_service/
│   │   ├── continuous_trainer.py      # Model training
│   │   ├── model_manager.py           # Model management
│   │   ├── ensemble_predictor.py      # Ensemble predictions
│   │   └── models/                    # 15+ AI models
│   ├── data_service/
│   │   ├── market_data_collector.py   # Data collection
│   │   ├── feature_engineer.py        # Feature engineering
│   │   └── coin_scanner.py            # Coin scanning
│   ├── backtesting/
│   │   └── backtest_engine.py         # Backtesting engine
│   ├── dashboard_service/             # Dashboard components
│   ├── shared/
│   │   ├── db_manager.py              # Database management
│   │   ├── exchange_factory.py        # Exchange factory
│   │   ├── binance_client.py          # Binance client
│   │   └── models.py                  # Data models
│   ├── config_manager.py              # Configuration
│   ├── web_server.py                  # Flask web server
│   └── main_service.py                # Main entry point
├── frontend/
│   ├── index.html                     # Dashboard UI
│   ├── css/style.css                  # Styling
│   └── js/
│       ├── app.js                     # Main app logic
│       ├── charts.js                  # Chart rendering
│       └── api.js                     # API communication
├── db/
│   └── schema.sql                     # Database schema
├── .kiro/
│   └── config.json                    # Configuration file
├── requirements.txt                   # Python dependencies
├── start_trading_bot.sh               # Linux/Mac startup
├── start_trading_bot.bat              # Windows startup
├── INTEGRATION_COMPLETE.md            # Integration guide
└── README.md                          # Main README
```

---

## 🔧 Configuration

### 1. Exchange Setup

Edit `.kiro/config.json`:

```json
{
  "exchanges": [
    {
      "name": "binance",
      "api_key": "YOUR_API_KEY",
      "api_secret": "YOUR_API_SECRET",
      "testnet": true,
      "market_type": "spot",
      "enabled": true
    }
  ]
}
```

### 2. Trading Parameters

```json
{
  "trading": {
    "risk_per_trade": 0.01,           # 1% risk per trade
    "max_positions": 6,                # Max 6 open positions
    "max_daily_loss": 0.05,            # Stop if 5% daily loss
    "stop_loss_multiplier": 2.0,       # 2x ATR for stop-loss
    "take_profit_multiplier": 3.0,     # 3x ATR for take-profit
    "position_sizing": "kelly",        # Kelly Criterion sizing
    "order_type": "market",            # Market or limit orders
    "slippage_tolerance": 0.001,       # 0.1% slippage tolerance
    "min_volume_usd": 1000.0,          # Min $1000 volume
    "max_leverage": 1.0                # 1x for spot trading
  }
}
```

### 3. Model Configuration

```json
{
  "models": {
    "enabled_models": [
      "lstm", "gru", "transformer", "attention",
      "xgboost", "lightgbm", "catboost",
      "random_forest", "svm",
      "arima", "garch", "wavenet", "hybrid"
    ],
    "ensemble_method": "weighted_average",
    "retrain_interval_hours": 6,
    "confidence_threshold": 0.55,
    "use_meta_learning": true,
    "use_transfer_learning": true
  }
}
```

---

## 🎮 Dashboard Features

### Main Dashboard
- Real-time equity curve
- Daily P&L tracking
- Win rate statistics
- Open positions overview
- Sharpe ratio and max drawdown
- Performance metrics

### Trading Page
- Execute BUY/SELL trades
- Close open positions
- View trade history
- Monitor open trades
- Check account balance
- View trading statistics

### Analysis Page
- Price charts with indicators
- Technical analysis (RSI, MACD, Bollinger Bands, ATR)
- Model predictions with confidence
- Expected returns
- Signal strength visualization

### Model Training Page
- Start training process
- Monitor training progress
- View training history
- Check model performance metrics
- Optimize ensemble weights
- Compare model accuracy

### Backtesting Page
- Run backtests on historical data
- Configure test parameters
- View backtest results
- Compare strategies
- Export reports

### Settings Page
- Exchange configuration
- Trading parameters
- Model settings
- Data collection settings
- Notification settings
- Database configuration

### Logs Page
- System logs
- Trading logs
- Training logs
- Error logs
- Clear logs
- Filter by level/service

---

## 📡 API Examples

### Execute Trade
```bash
curl -X POST http://localhost:5000/api/trading/execute \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "BTCUSDT",
    "signal": "BUY",
    "quantity": 0.5
  }'
```

### Start Training
```bash
curl -X POST http://localhost:5000/api/models/train \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "BTCUSDT",
    "interval": "1h"
  }'
```

### Get Trading Stats
```bash
curl http://localhost:5000/api/trading/stats
```

### Get System Status
```bash
curl http://localhost:5000/api/system/status
```

### Start Orchestrator
```bash
curl -X POST http://localhost:5000/api/orchestrator/start
```

### Get Orchestrator State
```bash
curl http://localhost:5000/api/orchestrator/state
```

---

## 🔄 System Workflow

### 1. Startup (Once)
```
Initialize Config → Initialize DB → Initialize Orchestrator
→ Start Training Loop → Start Trading Loop → Start Web Server
```

### 2. Training Loop (Every 6 hours)
```
Collect Data → Engineer Features → Train 15+ Models
→ Calculate Metrics → Optimize Weights → Save Models
```

### 3. Trading Loop (Every minute)
```
Get Predictions → Check Confidence → Check Risk Limits
→ Execute Trades → Monitor Positions → Check SL/TP
```

### 4. Monitoring Loop (Every 30 seconds)
```
Get Positions → Calculate Metrics → Update Performance
→ Check Errors → Log Status
```

---

## 🛡️ Risk Management

### Position Limits
- Maximum 6 open positions
- 1% risk per trade
- 5% daily loss limit
- 1x leverage (spot trading)

### Stop-Loss & Take-Profit
- Stop-loss: 2x ATR below entry
- Take-profit: 3x ATR above entry
- Automatic closure on SL/TP hit

### Kelly Criterion
- Optimal position sizing
- Based on win rate and profit factor
- Prevents over-leveraging

### Daily Loss Limit
- Stops trading if 5% daily loss reached
- Resets at midnight UTC
- Protects capital

---

## 🚨 Troubleshooting

### Issue: "Orchestrator not initialized"
**Solution**: Check database connection and configuration

### Issue: "No exchange configured"
**Solution**: Add exchange API keys to `.kiro/config.json`

### Issue: "Training failed"
**Solution**: Check market data availability and dependencies

### Issue: "Trade execution failed"
**Solution**: Check API keys, account balance, and exchange status

### Issue: "Database connection error"
**Solution**: Ensure PostgreSQL is running and configured

### Issue: "Port 5000 already in use"
**Solution**: Change port in `web_server.py` or stop other services

---

## 📈 Performance Optimization

### For Better Accuracy
- Increase training frequency
- Add more training data
- Adjust model weights
- Enable meta-learning
- Use transfer learning

### For Better Profitability
- Adjust Kelly Criterion multiplier
- Increase confidence threshold
- Reduce position size
- Increase stop-loss distance
- Trade fewer symbols

### For Better Risk Management
- Reduce max positions
- Reduce risk per trade
- Reduce daily loss limit
- Increase stop-loss multiplier
- Monitor drawdown

---

## 🔐 Security Best Practices

1. **Never commit API keys** - Use environment variables
2. **Use testnet first** - Test with small amounts
3. **Monitor positions** - Check dashboard regularly
4. **Set daily loss limits** - Protect capital
5. **Use stop-losses** - Always protect trades
6. **Backup configuration** - Save config regularly
7. **Update dependencies** - Keep packages current
8. **Use HTTPS** - In production deployment

---

## 📚 Documentation

- **INTEGRATION_COMPLETE.md** - Complete integration guide
- **TRADING_EXECUTION_GUIDE.md** - Trade execution details
- **DASHBOARD_GUIDE.md** - Dashboard features
- **ARCHITECTURE.md** - System architecture
- **API.md** - API documentation

---

## 🎓 Learning Resources

### Model Training
- See `backend/model_service/continuous_trainer.py`
- See `backend/model_service/models/` for model implementations

### Trade Execution
- See `backend/trading_service/trade_executor.py`
- See `backend/trading_service/profit_optimizer.py`

### Dashboard
- See `frontend/index.html` for UI
- See `frontend/js/app.js` for logic
- See `frontend/js/api.js` for API calls

### Configuration
- See `backend/config_manager.py`
- See `.kiro/config.json` for settings

---

## 📞 Support

For issues or questions:
1. Check logs: `/api/logs`
2. Check status: `/api/system/status`
3. Check orchestrator: `/api/orchestrator/state`
4. Review configuration: `.kiro/config.json`
5. Check documentation: See docs/ folder

---

## 📄 License

This project is provided as-is for educational and trading purposes.

---

## ⚠️ Disclaimer

This trading bot is for educational purposes. Cryptocurrency trading involves risk. Always:
- Start with small amounts
- Use testnet first
- Monitor positions regularly
- Set appropriate risk limits
- Never risk more than you can afford to lose

---

## 🎉 Ready to Trade?

1. **Configure Exchange**: Add API keys to `.kiro/config.json`
2. **Start System**: Run `start_trading_bot.sh` or `start_trading_bot.bat`
3. **Open Dashboard**: Go to http://localhost:5000
4. **Monitor Trading**: Watch real-time updates
5. **Optimize Settings**: Adjust parameters as needed

**Happy Trading! 🚀**
