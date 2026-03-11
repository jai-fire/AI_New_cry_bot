# 🤖 AI Crypto Trading Platform - UPGRADED v2.0

Advanced AI-powered cryptocurrency trading bot with multi-exchange support, 15+ AI models, comprehensive GUI, and production-ready architecture.

## ✨ Key Features

### 🧠 Advanced AI Models (15+)
- **Deep Learning**: LSTM, GRU, Transformer, Temporal Attention, WaveNet
- **Tree-Based**: XGBoost, LightGBM, CatBoost, Random Forest
- **Statistical**: ARIMA, GARCH, Kalman Filter
- **Classical ML**: SVM, Logistic Regression, Naive Bayes
- **Hybrid**: Combines all architectures for maximum accuracy

### 🔗 Multi-Exchange Support
- **Binance** (Spot, Futures, Margin)
- **Coinbase Pro**
- **Kraken**
- **Bybit** (Spot, Futures)
- **OKX**
- **KuCoin**

### 📊 Advanced Ensemble Techniques
- Weighted Averaging
- Stacking (Meta-model)
- Blending
- Voting
- Meta-Learning (Context-aware selection)

### 💹 Trading Features
- **Order Types**: Market, Limit, Stop-Loss, Take-Profit
- **Position Sizing**: Kelly Criterion, Fixed, Dynamic
- **Risk Management**: Per-trade limits, daily loss limits, leverage control
- **Trading Modes**: Spot, Futures, Margin

### 🎛️ Comprehensive GUI
- Real-time dashboard with equity curves
- Trading interface with manual order placement
- Market analysis with technical indicators
- Backtesting engine with parameter optimization
- Full settings configuration
- System logs and monitoring

### 🔧 Configuration Management
All settings available in GUI:
- Exchange API configuration
- Trading parameters
- Model selection and weights
- Data collection intervals
- Notifications (Telegram, Email)
- Backtesting parameters

## 📁 Project Structure

```
AI_New-main/
├── backend/
│   ├── config_manager.py          # Centralized configuration
│   ├── main.py                    # Application orchestrator
│   ├── data_service/              # Market data collection
│   ├── model_service/             # AI models and ensemble
│   │   └── models/
│   │       ├── attention_model.py # Attention networks
│   │       ├── hybrid_model.py    # Hybrid ensemble
│   │       ├── advanced_ensemble.py # Stacking, blending, voting
│   │       └── ...                # Other models
│   ├── trading_service/           # Trade execution
│   ├── dashboard_service/         # Streamlit GUI
│   │   ├── main_dashboard.py      # Main dashboard
│   │   └── settings_page.py       # Settings interface
│   ├── backtesting/               # Backtesting engine
│   └── shared/
│       ├── exchange_factory.py    # Multi-exchange support
│       ├── db_manager.py          # Database management
│       └── utils.py               # Utilities
├── db/
│   └── schema.sql                 # Database schema
├── docker-compose.yml             # Docker orchestration
├── Dockerfile                     # Multi-stage build
├── requirements.txt               # Python dependencies
├── .env.example                   # Environment template
├── UPGRADE_GUIDE.md              # Detailed upgrade guide
└── scripts/
    └── quickstart.sh             # Quick start script
```

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Git
- API keys from your exchange(s)

### Installation (2 minutes)

```bash
# Clone repository
git clone <your-repo-url>
cd AI_New-main

# Quick start
chmod +x scripts/quickstart.sh
./scripts/quickstart.sh
```

Or manually:

```bash
# Setup environment
cp .env.example .env
nano .env  # Add your API keys

# Build and start
docker-compose build
docker-compose up -d

# Access dashboard
# http://localhost:8501
```

### Configuration

1. **Open Dashboard**: http://localhost:8501
2. **Go to Settings**
3. **Configure**:
   - Exchange API keys
   - Trading parameters
   - AI models
   - Data collection
   - Notifications

### Start Trading

1. **Dashboard**: Monitor real-time performance
2. **Trading**: Place manual orders
3. **Analysis**: View predictions and indicators
4. **Backtesting**: Test strategies
5. **Settings**: Adjust parameters

## 📊 Dashboard Features

### Dashboard Page
- Real-time equity curve
- Daily P&L and metrics
- Open positions
- Recent trades
- Model performance

### Trading Page
- Active symbols
- Quick trade interface
- Symbol details
- Technical analysis

### Analysis Page
- Price charts
- Technical indicators
- Model predictions
- Confidence scores

### Backtesting Page
- Historical testing
- Parameter optimization
- Performance metrics
- Equity visualization

### Settings Page
- Exchange configuration
- Trading parameters
- Model selection
- Data settings
- Notifications
- Backtesting config

## 🛑 Stopping Services

```bash
docker-compose down -v
```

## 🔒 Security Best Practices

- **API Keys**: Never commit to git, use .env
- **Database**: Strong passwords, SSL enabled
- **Firewall**: Restrict access, use VPN
- **Monitoring**: Regular log checks, alerts
- **Backups**: Regular database backups

## 📚 Documentation

- **[UPGRADE_GUIDE.md](UPGRADE_GUIDE.md)** - Detailed upgrade and usage guide
- **[API Documentation](docs/API.md)** - REST API endpoints
- **[Model Documentation](docs/MODELS.md)** - AI model details
- **[Configuration Guide](docs/CONFIG.md)** - Configuration options

## 🐛 Troubleshooting

### Services not starting
```bash
docker-compose logs
docker-compose restart
```

### Database connection error
```bash
docker-compose restart db
```

### API key issues
```bash
nano .env
docker-compose restart
```

## 📈 Performance Metrics

Dashboard displays:
- Total return
- Annual return
- Sharpe ratio
- Max drawdown
- Win rate
- Profit factor
- Model accuracy

## 🎯 Next Steps

1. Configure exchanges
2. Set trading parameters
3. Run backtests
4. Start with small capital
5. Monitor performance
6. Adjust parameters

## ⚠️ Disclaimer

This trading bot is for educational purposes. Cryptocurrency trading involves risk:
- Start with testnet/paper trading
- Use small amounts initially
- Monitor performance regularly
- Never risk more than you can afford to lose

## 📞 Support

For issues:
1. Check logs: `docker-compose logs -f`
2. Review settings
3. Test with backtesting
4. Check database

## 📄 License

MIT License - See LICENSE file

---

**Version**: 2.0.0 (Fully Upgraded)  
**Status**: Production Ready  
**Last Updated**: 2024
