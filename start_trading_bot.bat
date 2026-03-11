@echo off
REM AI Trading Bot - Complete System Startup Script (Windows)
REM This script starts the complete trading system with orchestrator and web server

setlocal enabledelayedexpansion

echo ==========================================
echo AI Trading Bot - Complete System
echo ==========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    pause
    exit /b 1
)

echo ✓ Python found

REM Check if in correct directory
if not exist "requirements.txt" (
    echo Error: requirements.txt not found
    echo Please run this script from the AI_New-main directory
    pause
    exit /b 1
)

echo ✓ In correct directory

REM Install dependencies
echo.
echo Installing dependencies...
pip install -q -r requirements.txt
if errorlevel 1 (
    echo Error: Failed to install dependencies
    pause
    exit /b 1
)
echo ✓ Dependencies installed

REM Check configuration
echo.
echo Checking configuration...
if not exist ".kiro\config.json" (
    echo ⚠ Configuration file not found
    echo Creating default configuration...
    if not exist ".kiro" mkdir .kiro
    
    (
        echo {
        echo   "exchanges": [
        echo     {
        echo       "name": "binance",
        echo       "api_key": "",
        echo       "api_secret": "",
        echo       "testnet": true,
        echo       "market_type": "spot",
        echo       "enabled": true
        echo     }
        echo   ],
        echo   "trading": {
        echo     "risk_per_trade": 0.01,
        echo     "max_positions": 6,
        echo     "max_daily_loss": 0.05,
        echo     "stop_loss_multiplier": 2.0,
        echo     "take_profit_multiplier": 3.0,
        echo     "position_sizing": "kelly",
        echo     "order_type": "market",
        echo     "slippage_tolerance": 0.001,
        echo     "min_volume_usd": 1000.0,
        echo     "max_leverage": 1.0
        echo   },
        echo   "models": {
        echo     "enabled_models": [
        echo       "lstm", "gru", "transformer", "attention",
        echo       "xgboost", "lightgbm", "catboost",
        echo       "random_forest", "svm",
        echo       "arima", "garch", "wavenet", "hybrid"
        echo     ],
        echo     "ensemble_method": "weighted_average",
        echo     "retrain_interval_hours": 6,
        echo     "confidence_threshold": 0.55,
        echo     "use_meta_learning": true,
        echo     "use_transfer_learning": true
        echo   },
        echo   "data": {
        echo     "intervals": ["1m", "5m", "15m", "1h", "4h", "1d"],
        echo     "lookback_periods": {
        echo       "1m": 1440,
        echo       "5m": 288,
        echo       "15m": 96,
        echo       "1h": 24,
        echo       "4h": 6,
        echo       "1d": 365
        echo     },
        echo     "feature_engineering_enabled": true,
        echo     "data_collection_interval_minutes": 5,
        echo     "coin_scanner_interval_minutes": 5
        echo   },
        echo   "notifications": {
        echo     "telegram_enabled": false,
        echo     "telegram_token": "",
        echo     "telegram_chat_id": "",
        echo     "email_enabled": false,
        echo     "email_address": ""
        echo   },
        echo   "database": {
        echo     "host": "localhost",
        echo     "port": 5432,
        echo     "database": "crypto_trading_db",
        echo     "user": "user",
        echo     "password": "password"
        echo   },
        echo   "backtesting": {
        echo     "enabled": true,
        echo     "initial_capital": 10000.0,
        echo     "commission": 0.001,
        echo     "slippage": 0.0005
        echo   }
        echo }
    ) > .kiro\config.json
    
    echo ✓ Default configuration created
    echo.
    echo ⚠ IMPORTANT: Update .kiro\config.json with your exchange API keys
    echo   Edit: .kiro\config.json
    echo   Add your Binance API key and secret
    echo.
)

echo ✓ Configuration ready

REM Start the system
echo.
echo ==========================================
echo Starting AI Trading Bot...
echo ==========================================
echo.
echo Dashboard: http://localhost:5000
echo API: http://localhost:5000/api
echo.
echo Press Ctrl+C to stop
echo.

python backend/main_service.py

pause
