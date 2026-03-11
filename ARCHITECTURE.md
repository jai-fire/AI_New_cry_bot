# 🏗️ System Architecture

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     USER INTERFACE LAYER                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │         Streamlit Dashboard (Port 8501)                  │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ • Dashboard Page      • Trading Page                     │   │
│  │ • Analysis Page       • Backtesting Page                 │   │
│  │ • Settings Page       • Logs Page                        │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                    APPLICATION LAYER                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────┐  │
│  │  Data Service    │  │  Model Service   │  │ Trading Svc  │  │
│  ├──────────────────┤  ├──────────────────┤  ├──────────────┤  │
│  │ • Data Collect   │  │ • Predictions    │  │ • Execution  │  │
│  │ • Features       │  │ • Ensemble       │  │ • Risk Mgmt  │  │
│  │ • Indicators     │  │ • Retraining     │  │ • Orders     │  │
│  └──────────────────┘  └──────────────────┘  └──────────────┘  │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │         Configuration Manager                            │   │
│  │  • Exchange Config  • Trading Params  • Model Selection  │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                    INTEGRATION LAYER                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │         Exchange Factory (Multi-Exchange)                │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ Binance │ Coinbase │ Kraken │ Bybit │ OKX │ KuCoin      │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │         AI Models (15+)                                  │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ LSTM │ GRU │ Transformer │ Attention │ WaveNet          │   │
│  │ XGBoost │ LightGBM │ CatBoost │ Random Forest           │   │
│  │ ARIMA │ GARCH │ SVM │ Logistic Regression              │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │         Ensemble Techniques                              │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ Weighted Avg │ Stacking │ Blending │ Voting │ Meta-Learn│   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                    DATA LAYER                                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────────┐  ┌──────────────────────────────┐    │
│  │  PostgreSQL + TS     │  │  Redis Cache                 │    │
│  ├──────────────────────┤  ├──────────────────────────────┤    │
│  │ • Market Data        │  │ • Session Data               │    │
│  │ • Features           │  │ • Model Cache                │    │
│  │ • Predictions        │  │ • Rate Limiting              │    │
│  │ • Trades             │  │ • Real-time Data             │    │
│  │ • Portfolio          │  │                              │    │
│  │ • Logs               │  │                              │    │
│  └──────────────────────┘  └──────────────────────────────┘    │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    MARKET DATA FLOW                              │
└─────────────────────────────────────────────────────────────────┘

Exchange APIs
    ↓
    ├─→ Data Service
    │       ├─→ OHLCV Data Collection
    │       ├─→ Feature Engineering
    │       │   ├─ Technical Indicators (RSI, MACD, EMA, etc.)
    │       │   ├─ Volatility Features
    │       │   └─ Market Structure Features
    │       └─→ Database Storage
    │
    ├─→ Model Service
    │       ├─→ Load Features from DB
    │       ├─→ Run 15+ AI Models
    │       │   ├─ Deep Learning Models
    │       │   ├─ Tree-Based Models
    │       │   ├─ Statistical Models
    │       │   └─ Classical ML Models
    │       ├─→ Ensemble Predictions
    │       │   ├─ Weighted Averaging
    │       │   ├─ Stacking
    │       │   ├─ Blending
    │       │   ├─ Voting
    │       │   └─ Meta-Learning
    │       └─→ Generate Signals (BUY/SELL/HOLD)
    │
    └─→ Trading Service
            ├─→ Receive Signals
            ├─→ Risk Management Check
            ├─→ Position Sizing
            ├─→ Order Execution
            ├─→ Stop-Loss/Take-Profit
            └─→ Trade Logging

Dashboard
    ↓
    ├─→ Real-time Metrics
    ├─→ Equity Curves
    ├─→ P&L Tracking
    ├─→ Model Performance
    └─→ Trade History
```

## Service Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    DOCKER SERVICES                            │
├──────────────────────────────────────────────────────────────┤
│                                                                │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ Data Service Container                                  │ │
│  ├─────────────────────────────────────────────────────────┤ │
│  │ • Collects market data from exchanges                   │ │
│  │ • Computes technical indicators                         │ │
│  │ • Stores features in database                           │ │
│  │ • Runs continuously every 5 minutes                     │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                                │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ Model Service Container                                 │ │
│  ├─────────────────────────────────────────────────────────┤ │
│  │ • Loads trained models                                  │ │
│  │ • Generates predictions from 15+ models                 │ │
│  │ • Combines predictions via ensemble                     │ │
│  │ • Retrains models every 6 hours                         │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                                │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ Trading Service Container                               │ │
│  ├─────────────────────────────────────────────────────────┤ │
│  │ • Receives trading signals                              │ │
│  │ • Applies risk management rules                         │ │
│  │ • Calculates position sizes                             │ │
│  │ • Executes orders on exchanges                          │ │
│  │ • Manages stop-loss and take-profit                     │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                                │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ Dashboard Service Container                             │ │
│  ├─────────────────────────────────────────────────────────┤ │
│  │ • Streamlit web interface                               │ │
│  │ • Real-time dashboard                                   │ │
│  │ • Configuration management                              │ │
│  │ • Backtesting interface                                 │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                                │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ Database Container (PostgreSQL + TimescaleDB)           │ │
│  ├─────────────────────────────────────────────────────────┤ │
│  │ • Stores all market data                                │ │
│  │ • Stores engineered features                            │ │
│  │ • Stores model predictions                              │ │
│  │ • Stores trade history                                  │ │
│  │ • Stores portfolio history                              │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                                │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ Cache Container (Redis)                                 │ │
│  ├─────────────────────────────────────────────────────────┤ │
│  │ • Session management                                    │ │
│  │ • Model caching                                         │ │
│  │ • Rate limiting                                         │ │
│  │ • Real-time data caching                                │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                                │
└──────────────────────────────────────────────────────────────┘
```

## Model Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    AI MODEL ENSEMBLE                          │
├──────────────────────────────────────────────────────────────┤
│                                                                │
│  Input Features (30+ features)                               │
│    ↓                                                           │
│    ├─→ LSTM Model (12% weight)                               │
│    ├─→ GRU Model (10% weight)                                │
│    ├─→ Transformer Model (12% weight)                        │
│    ├─→ Attention Model (10% weight)                          │
│    ├─→ WaveNet Model (4% weight)                             │
│    ├─→ XGBoost Model (12% weight)                            │
│    ├─→ LightGBM Model (10% weight)                           │
│    ├─→ CatBoost Model (10% weight)                           │
│    ├─→ Random Forest Model (8% weight)                       │
│    ├─→ SVM Model (6% weight)                                 │
│    ├─→ ARIMA Model (5% weight)                               │
│    └─→ GARCH Model (3% weight)                               │
│    ↓                                                           │
│  Ensemble Combination                                         │
│    ├─ Weighted Averaging (Primary)                           │
│    ├─ Stacking (Meta-model)                                  │
│    ├─ Blending (Holdout validation)                          │
│    ├─ Voting (Majority vote)                                 │
│    └─ Meta-Learning (Context-aware)                          │
│    ↓                                                           │
│  Final Prediction                                             │
│    ├─ Expected Return                                         │
│    ├─ Probability Up                                          │
│    ├─ Probability Down                                        │
│    ├─ Confidence Score                                        │
│    └─ Signal (BUY/SELL/HOLD)                                 │
│                                                                │
└──────────────────────────────────────────────────────────────┘
```

## Database Schema

```
┌──────────────────────────────────────────────────────────────┐
│                    DATABASE TABLES                            │
├──────────────────────────────────────────────────────────────┤
│                                                                │
│  market_data (TimescaleDB Hypertable)                        │
│  ├─ symbol, interval, timestamp                              │
│  ├─ open, high, low, close, volume                           │
│  └─ Indexed by: symbol, interval, timestamp                  │
│                                                                │
│  features (TimescaleDB Hypertable)                           │
│  ├─ symbol, interval, timestamp                              │
│  ├─ Technical: RSI, MACD, EMA, Bollinger Bands, ATR, VWAP   │
│  ├─ Volatility: rolling_volatility, momentum, volume_spike   │
│  ├─ Market: order_book_imbalance, bid_ask_spread, liquidity │
│  └─ Indexed by: symbol, interval, timestamp                  │
│                                                                │
│  model_predictions (TimescaleDB Hypertable)                  │
│  ├─ symbol, interval, timestamp, model_name                  │
│  ├─ probability_up, probability_down, expected_return        │
│  ├─ signal, anomaly_score                                    │
│  └─ Indexed by: symbol, timestamp                            │
│                                                                │
│  trades (TimescaleDB Hypertable)                             │
│  ├─ trade_id, symbol, side, price, quantity                  │
│  ├─ executed_price, executed_qty, commission                 │
│  ├─ status, timestamp, signal_source                         │
│  ├─ stop_loss_price, take_profit_price, pnl_usd              │
│  └─ Indexed by: symbol, timestamp, status                    │
│                                                                │
│  portfolio_history (TimescaleDB Hypertable)                  │
│  ├─ timestamp, asset                                          │
│  ├─ free_balance, locked_balance, usd_value                  │
│  ├─ total_usd_equity                                          │
│  └─ Indexed by: timestamp                                    │
│                                                                │
│  open_positions                                               │
│  ├─ symbol, entry_price, quantity, side                      │
│  ├─ current_price, unrealized_pnl                            │
│  ├─ stop_loss_price, take_profit_price                       │
│  └─ Indexed by: symbol                                       │
│                                                                │
│  model_weights                                                │
│  ├─ model_name, weight, last_updated                         │
│  └─ Indexed by: model_name                                   │
│                                                                │
│  system_logs (TimescaleDB Hypertable)                        │
│  ├─ timestamp, service_name, level                           │
│  ├─ message, details                                          │
│  └─ Indexed by: timestamp, service_name, level               │
│                                                                │
└──────────────────────────────────────────────────────────────┘
```

## Configuration Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    CONFIGURATION SYSTEM                       │
├──────────────────────────────────────────────────────────────┤
│                                                                │
│  .env File (Environment Variables)                           │
│  ├─ Exchange API Keys                                        │
│  ├─ Database Credentials                                     │
│  ├─ Service Ports                                            │
│  └─ Feature Flags                                            │
│                                                                │
│  .kiro/config.json (Application Configuration)               │
│  ├─ Exchanges Configuration                                  │
│  │  ├─ API keys, secrets                                     │
│  │  ├─ Market type (spot/futures/margin)                     │
│  │  └─ Testnet flag                                          │
│  │                                                             │
│  ├─ Trading Configuration                                    │
│  │  ├─ Risk per trade                                        │
│  │  ├─ Max positions                                         │
│  │  ├─ Stop loss/take profit multipliers                     │
│  │  ├─ Position sizing method                                │
│  │  └─ Order type                                            │
│  │                                                             │
│  ├─ Model Configuration                                      │
│  │  ├─ Enabled models                                        │
│  │  ├─ Model weights                                         │
│  │  ├─ Ensemble method                                       │
│  │  ├─ Confidence threshold                                  │
│  │  └─ Meta-learning flag                                    │
│  │                                                             │
│  ├─ Data Configuration                                       │
│  │  ├─ Timeframe intervals                                   │
│  │  ├─ Lookback periods                                      │
│  │  ├─ Collection intervals                                  │
│  │  └─ Feature engineering flag                              │
│  │                                                             │
│  ├─ Notification Configuration                               │
│  │  ├─ Telegram settings                                     │
│  │  └─ Email settings                                        │
│  │                                                             │
│  └─ Backtesting Configuration                                │
│     ├─ Initial capital                                       │
│     ├─ Commission                                            │
│     └─ Slippage                                              │
│                                                                │
│  GUI Configuration Interface (Streamlit)                     │
│  ├─ Settings Page                                            │
│  ├─ Real-time updates                                        │
│  ├─ Validation                                               │
│  └─ Import/Export                                            │
│                                                                │
└──────────────────────────────────────────────────────────────┘
```

## Deployment Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    DOCKER DEPLOYMENT                         │
├──────────────────────────────────────────────────────────────┤
│                                                                │
│  docker-compose.yml                                          │
│  ├─ Services Definition                                      │
│  ├─ Volume Management                                        │
│  ├─ Network Configuration                                    │
│  ├─ Environment Variables                                    │
│  └─ Health Checks                                            │
│                                                                │
│  Dockerfile (Multi-stage Build)                              │
│  ├─ Base Stage (Python 3.11)                                 │
│  ├─ Data Service Stage                                       │
│  ├─ Model Service Stage                                      │
│  ├─ Trading Service Stage                                    │
│  ├─ Dashboard Stage                                          │
│  └─ Production Stage (All-in-one)                            │
│                                                                │
│  Volumes                                                      │
│  ├─ postgres_data (Database persistence)                     │
│  ├─ redis_data (Cache persistence)                           │
│  ├─ models/ (Trained models)                                 │
│  └─ logs/ (Application logs)                                 │
│                                                                │
│  Networks                                                     │
│  └─ trading_network (Internal communication)                 │
│                                                                │
└──────────────────────────────────────────────────────────────┘
```

## Scalability Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    SCALABILITY DESIGN                         │
├──────────────────────────────────────────────────────────────┤
│                                                                │
│  Horizontal Scaling                                           │
│  ├─ Multiple Data Service instances                          │
│  ├─ Multiple Model Service instances                         │
│  ├─ Multiple Trading Service instances                       │
│  └─ Load balancing via Docker Swarm/Kubernetes               │
│                                                                │
│  Vertical Scaling                                             │
│  ├─ Increase container resources                             │
│  ├─ Optimize database queries                                │
│  ├─ Cache optimization                                       │
│  └─ Model optimization                                       │
│                                                                │
│  Database Scaling                                             │
│  ├─ TimescaleDB partitioning                                 │
│  ├─ Index optimization                                       │
│  ├─ Read replicas                                            │
│  └─ Backup and recovery                                      │
│                                                                │
│  Cache Scaling                                                │
│  ├─ Redis clustering                                         │
│  ├─ Cache invalidation strategy                              │
│  └─ Memory optimization                                      │
│                                                                │
└──────────────────────────────────────────────────────────────┘
```

---

**Architecture Version**: 2.0.0  
**Last Updated**: 2024  
**Status**: Production Ready
