# API Documentation

## Overview

The AI Trading Bot provides REST APIs for all services. All endpoints return JSON responses.

## Base URLs

- **Data Service**: `http://localhost:8001`
- **Model Service**: `http://localhost:8002`
- **Trading Service**: `http://localhost:8003`

## Authentication

All requests require API key in header:
```
Authorization: Bearer YOUR_API_KEY
```

## Data Service API

### Get Active Symbols

```
GET /api/data/symbols
```

**Response**:
```json
{
  "symbols": ["BTCUSDT", "ETHUSDT", "BNBUSDT"],
  "count": 3
}
```

### Get OHLCV Data

```
GET /api/data/ohlcv/{symbol}?interval=1h&limit=100
```

**Parameters**:
- `symbol`: Trading pair (e.g., BTCUSDT)
- `interval`: Timeframe (1m, 5m, 15m, 1h, 4h, 1d)
- `limit`: Number of candles (default: 100)

**Response**:
```json
{
  "symbol": "BTCUSDT",
  "interval": "1h",
  "data": [
    {
      "timestamp": 1234567890,
      "open": 43000.00,
      "high": 43500.00,
      "low": 42500.00,
      "close": 43200.00,
      "volume": 1000.5
    }
  ]
}
```

### Get Engineered Features

```
GET /api/data/features/{symbol}?interval=1h
```

**Response**:
```json
{
  "symbol": "BTCUSDT",
  "interval": "1h",
  "features": {
    "rsi": 65.5,
    "macd": 0.25,
    "ema20": 43150.00,
    "ema50": 42800.00,
    "atr": 250.00,
    "volatility": 0.015
  }
}
```

## Model Service API

### Get Predictions

```
POST /api/models/predict
```

**Request Body**:
```json
{
  "symbol": "BTCUSDT",
  "interval": "1h"
}
```

**Response**:
```json
{
  "symbol": "BTCUSDT",
  "timestamp": 1234567890,
  "predictions": {
    "lstm": {
      "signal": "BUY",
      "probability_up": 0.68,
      "confidence": 0.36
    },
    "xgboost": {
      "signal": "BUY",
      "probability_up": 0.72,
      "confidence": 0.44
    },
    "ensemble": {
      "signal": "BUY",
      "probability_up": 0.70,
      "confidence": 0.40
    }
  }
}
```

### Get Model Performance

```
GET /api/models/performance
```

**Response**:
```json
{
  "models": {
    "lstm": {
      "accuracy": 0.68,
      "precision": 0.65,
      "recall": 0.70,
      "f1_score": 0.67
    },
    "xgboost": {
      "accuracy": 0.72,
      "precision": 0.70,
      "recall": 0.74,
      "f1_score": 0.72
    }
  },
  "ensemble": {
    "accuracy": 0.75,
    "precision": 0.73,
    "recall": 0.77,
    "f1_score": 0.75
  }
}
```

### Trigger Model Retraining

```
POST /api/models/retrain
```

**Request Body**:
```json
{
  "symbols": ["BTCUSDT", "ETHUSDT"],
  "interval": "1h"
}
```

**Response**:
```json
{
  "status": "retraining_started",
  "symbols": ["BTCUSDT", "ETHUSDT"],
  "estimated_time": 300
}
```

## Trading Service API

### Place Order

```
POST /api/trades/place
```

**Request Body**:
```json
{
  "symbol": "BTCUSDT",
  "side": "BUY",
  "quantity": 0.5,
  "order_type": "MARKET",
  "price": null
}
```

**Response**:
```json
{
  "order_id": "12345678",
  "symbol": "BTCUSDT",
  "side": "BUY",
  "quantity": 0.5,
  "price": 43200.00,
  "status": "FILLED",
  "timestamp": 1234567890
}
```

### Get Open Positions

```
GET /api/trades/open
```

**Response**:
```json
{
  "positions": [
    {
      "symbol": "BTCUSDT",
      "entry_price": 42500.00,
      "current_price": 43200.00,
      "quantity": 0.5,
      "pnl": 348.25,
      "pnl_percent": 1.63,
      "stop_loss": 41500.00,
      "take_profit": 44000.00
    }
  ],
  "total_pnl": 348.25
}
```

### Get Trade History

```
GET /api/trades/history?limit=50&offset=0
```

**Response**:
```json
{
  "trades": [
    {
      "trade_id": "12345678",
      "symbol": "BTCUSDT",
      "side": "BUY",
      "entry_price": 42500.00,
      "exit_price": 43200.00,
      "quantity": 0.5,
      "pnl": 348.25,
      "pnl_percent": 1.63,
      "entry_time": 1234567890,
      "exit_time": 1234567950
    }
  ],
  "total": 245
}
```

### Close Position

```
POST /api/trades/close
```

**Request Body**:
```json
{
  "symbol": "BTCUSDT",
  "quantity": 0.5
}
```

**Response**:
```json
{
  "order_id": "87654321",
  "symbol": "BTCUSDT",
  "side": "SELL",
  "quantity": 0.5,
  "price": 43200.00,
  "pnl": 348.25,
  "status": "FILLED"
}
```

### Get Account Balance

```
GET /api/trades/balance
```

**Response**:
```json
{
  "balances": {
    "USDT": {
      "free": 5000.00,
      "locked": 2000.00,
      "total": 7000.00
    },
    "BTC": {
      "free": 0.5,
      "locked": 0.0,
      "total": 0.5
    }
  },
  "total_usd_value": 26600.00
}
```

## Configuration API

### Get Configuration

```
GET /api/config
```

**Response**:
```json
{
  "exchanges": [...],
  "trading": {...},
  "models": {...},
  "data": {...}
}
```

### Update Configuration

```
PUT /api/config
```

**Request Body**:
```json
{
  "trading": {
    "risk_per_trade": 0.02,
    "max_positions": 8
  }
}
```

**Response**:
```json
{
  "status": "success",
  "message": "Configuration updated"
}
```

## Backtesting API

### Run Backtest

```
POST /api/backtest/run
```

**Request Body**:
```json
{
  "symbol": "BTCUSDT",
  "interval": "1h",
  "start_date": "2024-01-01",
  "end_date": "2024-01-31",
  "initial_capital": 10000.0,
  "risk_per_trade": 0.01
}
```

**Response**:
```json
{
  "backtest_id": "bt_12345",
  "status": "completed",
  "results": {
    "total_return": 0.452,
    "annual_return": 0.85,
    "sharpe_ratio": 1.85,
    "max_drawdown": -0.085,
    "win_rate": 0.625,
    "total_trades": 245
  }
}
```

### Get Backtest Results

```
GET /api/backtest/{backtest_id}
```

**Response**:
```json
{
  "backtest_id": "bt_12345",
  "symbol": "BTCUSDT",
  "results": {...},
  "equity_curve": [10000, 10050, 10100, ...],
  "trades": [...]
}
```

## Error Responses

### 400 Bad Request
```json
{
  "error": "Invalid parameters",
  "details": "Symbol is required"
}
```

### 401 Unauthorized
```json
{
  "error": "Unauthorized",
  "details": "Invalid API key"
}
```

### 500 Internal Server Error
```json
{
  "error": "Internal server error",
  "details": "Database connection failed"
}
```

## Rate Limiting

- **Data Service**: 100 requests/minute
- **Model Service**: 50 requests/minute
- **Trading Service**: 20 requests/minute

## Webhooks

Subscribe to events:

```
POST /api/webhooks/subscribe
```

**Request Body**:
```json
{
  "event": "trade_executed",
  "url": "https://your-server.com/webhook"
}
```

**Events**:
- `trade_executed` - Trade completed
- `signal_generated` - New trading signal
- `model_retrained` - Model retraining completed
- `error_occurred` - System error

## Examples

### Python

```python
import requests

# Get predictions
response = requests.post(
    'http://localhost:8002/api/models/predict',
    json={'symbol': 'BTCUSDT', 'interval': '1h'},
    headers={'Authorization': 'Bearer YOUR_API_KEY'}
)
predictions = response.json()

# Place order
response = requests.post(
    'http://localhost:8003/api/trades/place',
    json={
        'symbol': 'BTCUSDT',
        'side': 'BUY',
        'quantity': 0.5,
        'order_type': 'MARKET'
    },
    headers={'Authorization': 'Bearer YOUR_API_KEY'}
)
order = response.json()
```

### JavaScript

```javascript
// Get predictions
const response = await fetch('http://localhost:8002/api/models/predict', {
  method: 'POST',
  headers: {
    'Authorization': 'Bearer YOUR_API_KEY',
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    symbol: 'BTCUSDT',
    interval: '1h'
  })
});
const predictions = await response.json();
```

## Pagination

For list endpoints, use:
- `limit`: Number of items (default: 50, max: 1000)
- `offset`: Starting position (default: 0)

```
GET /api/trades/history?limit=100&offset=0
```

## Sorting

For list endpoints, use:
- `sort_by`: Field to sort by
- `order`: `asc` or `desc`

```
GET /api/trades/history?sort_by=timestamp&order=desc
```

---

**API Version**: 2.0.0  
**Last Updated**: 2024
