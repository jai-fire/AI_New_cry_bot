#!/bin/bash

# AI Trading Bot - Complete System Startup Script
# This script starts the complete trading system with orchestrator and web server

set -e

echo "=========================================="
echo "AI Trading Bot - Complete System"
echo "=========================================="
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    exit 1
fi

echo "✓ Python 3 found"

# Check if in correct directory
if [ ! -f "requirements.txt" ]; then
    echo "Error: requirements.txt not found"
    echo "Please run this script from the AI_New-main directory"
    exit 1
fi

echo "✓ In correct directory"

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install -q -r requirements.txt
echo "✓ Dependencies installed"

# Check configuration
echo ""
echo "Checking configuration..."
if [ ! -f ".kiro/config.json" ]; then
    echo "⚠ Configuration file not found"
    echo "Creating default configuration..."
    mkdir -p .kiro
    cat > .kiro/config.json << 'EOF'
{
  "exchanges": [
    {
      "name": "binance",
      "api_key": "",
      "api_secret": "",
      "testnet": true,
      "market_type": "spot",
      "enabled": true
    }
  ],
  "trading": {
    "risk_per_trade": 0.01,
    "max_positions": 6,
    "max_daily_loss": 0.05,
    "stop_loss_multiplier": 2.0,
    "take_profit_multiplier": 3.0,
    "position_sizing": "kelly",
    "order_type": "market",
    "slippage_tolerance": 0.001,
    "min_volume_usd": 1000.0,
    "max_leverage": 1.0
  },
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
  },
  "data": {
    "intervals": ["1m", "5m", "15m", "1h", "4h", "1d"],
    "lookback_periods": {
      "1m": 1440,
      "5m": 288,
      "15m": 96,
      "1h": 24,
      "4h": 6,
      "1d": 365
    },
    "feature_engineering_enabled": true,
    "data_collection_interval_minutes": 5,
    "coin_scanner_interval_minutes": 5
  },
  "notifications": {
    "telegram_enabled": false,
    "telegram_token": "",
    "telegram_chat_id": "",
    "email_enabled": false,
    "email_address": ""
  },
  "database": {
    "host": "localhost",
    "port": 5432,
    "database": "crypto_trading_db",
    "user": "user",
    "password": "password"
  },
  "backtesting": {
    "enabled": true,
    "initial_capital": 10000.0,
    "commission": 0.001,
    "slippage": 0.0005
  }
}
EOF
    echo "✓ Default configuration created"
    echo ""
    echo "⚠ IMPORTANT: Update .kiro/config.json with your exchange API keys"
    echo "  Edit: .kiro/config.json"
    echo "  Add your Binance API key and secret"
    echo ""
fi

echo "✓ Configuration ready"

# Start the system
echo ""
echo "=========================================="
echo "Starting AI Trading Bot..."
echo "=========================================="
echo ""
echo "Dashboard: http://localhost:5000"
echo "API: http://localhost:5000/api"
echo ""
echo "Press Ctrl+C to stop"
echo ""

python3 backend/main_service.py
