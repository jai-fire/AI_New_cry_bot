-- Initialize the database schema for the AI Crypto Trading Platform

-- Enable the TimescaleDB extension if not already enabled (recommended for time-series data)
CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE EXTENSION IF NOT EXISTS postgis; -- Often useful with TimescaleDB, but not strictly required for this project

-- Table to store raw market data (OHLCV)
CREATE TABLE IF NOT EXISTS market_data (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    interval VARCHAR(10) NOT NULL, -- e.g., '1m', '5m', '1h'
    open_time TIMESTAMPTZ NOT NULL,
    open NUMERIC NOT NULL,
    high NUMERIC NOT NULL,
    low NUMERIC NOT NULL,
    close NUMERIC NOT NULL,
    volume NUMERIC NOT NULL,
    close_time TIMESTAMPTZ NOT NULL,
    quote_asset_volume NUMERIC NOT NULL,
    number_of_trades INTEGER NOT NULL,
    taker_buy_base_asset_volume NUMERIC NOT NULL,
    taker_buy_quote_asset_volume NUMERIC NOT NULL,
    UNIQUE(symbol, interval, open_time)
);
SELECT create_hypertable('market_data', 'open_time', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_market_data_symbol_interval_open_time ON market_data (symbol, interval, open_time DESC);

-- Table to store engineered features
CREATE TABLE IF NOT EXISTS features (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    interval VARCHAR(10) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    -- Technical Indicators
    rsi NUMERIC,
    macdh NUMERIC, -- MACD Histogram
    macds NUMERIC, -- MACD Signal
    macdi NUMERIC, -- MACD Line
    ema20 NUMERIC,
    ema50 NUMERIC,
    ema200 NUMERIC,
    bb_high NUMERIC, -- Bollinger Bands High
    bb_low NUMERIC,  -- Bollinger Bands Low
    bb_mid NUMERIC,  -- Bollinger Bands Middle
    atr NUMERIC,
    vwap NUMERIC,
    -- Volatility Features
    rolling_volatility NUMERIC,
    momentum NUMERIC,
    volume_spike_indicator NUMERIC, -- e.g., 0 or 1
    -- Market Structure Features (placeholders for now, might require separate collection)
    order_book_imbalance NUMERIC,
    bid_ask_spread NUMERIC,
    liquidity_depth NUMERIC,
    -- Added for RL state
    balance_ratio NUMERIC, -- Current balance / Initial balance
    -- Add more features as needed
    UNIQUE(symbol, interval, timestamp)
);
SELECT create_hypertable('features', 'timestamp', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_features_symbol_interval_timestamp ON features (symbol, interval, timestamp DESC);

-- Table to store AI model predictions
CREATE TABLE IF NOT EXISTS model_predictions (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    interval VARCHAR(10) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    model_name VARCHAR(50) NOT NULL,
    probability_up NUMERIC,
    probability_down NUMERIC,
    expected_return NUMERIC,
    signal VARCHAR(10), -- 'BUY', 'SELL', 'HOLD'
    anomaly_score NUMERIC, -- For anomaly detection models like Autoencoder
    UNIQUE(symbol, interval, timestamp, model_name)
);
SELECT create_hypertable('model_predictions', 'timestamp', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_model_predictions_symbol_timestamp ON model_predictions (symbol, timestamp DESC);

-- Table to store ensemble model weights
CREATE TABLE IF NOT EXISTS model_weights (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(50) NOT NULL UNIQUE,
    weight NUMERIC NOT NULL,
    last_updated TIMESTAMPTZ DEFAULT NOW()
);

-- Table to store executed trades
CREATE TABLE IF NOT EXISTS trades (
    id BIGSERIAL PRIMARY KEY,
    trade_id VARCHAR(255) UNIQUE, -- Binance order ID
    symbol VARCHAR(20) NOT NULL,
    order_type VARCHAR(20) NOT NULL, -- e.g., 'LIMIT', 'MARKET'
    side VARCHAR(10) NOT NULL, -- 'BUY' or 'SELL'
    price NUMERIC,
    quantity NUMERIC NOT NULL,
    executed_price NUMERIC, -- Actual executed price
    executed_qty NUMERIC,
    commission NUMERIC,
    commission_asset VARCHAR(10),
    status VARCHAR(20) NOT NULL, -- 'NEW', 'FILLED', 'PARTIALLY_FILLED', etc.
    timestamp TIMESTAMPTZ NOT NULL, -- Order creation time
    update_time TIMESTAMPTZ, -- Last update time
    signal_source VARCHAR(50), -- e.g., 'Ensemble', 'RL'
    strategy_params JSONB, -- Store parameters used for this trade
    stop_loss_price NUMERIC,
    take_profit_price NUMERIC,
    pnl_usd NUMERIC, -- Profit/Loss in USD for closed trades
    UNIQUE(trade_id)
);
SELECT create_hypertable('trades', 'timestamp', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_trades_symbol_timestamp ON trades (symbol, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_trades_status ON trades (status);

-- Table to track portfolio balance over time
CREATE TABLE IF NOT EXISTS portfolio_history (
    id BIGSERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL,
    asset VARCHAR(20) NOT NULL,
    free_balance NUMERIC NOT NULL,
    locked_balance NUMERIC NOT NULL,
    usd_value NUMERIC, -- USD equivalent of the asset
    total_usd_equity NUMERIC, -- Total portfolio equity in USD
    UNIQUE(timestamp, asset)
);
SELECT create_hypertable('portfolio_history', 'timestamp', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_portfolio_history_timestamp ON portfolio_history (timestamp DESC);

-- Table to store open positions
CREATE TABLE IF NOT EXISTS open_positions (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL UNIQUE,
    entry_price NUMERIC NOT NULL,
    quantity NUMERIC NOT NULL,
    side VARCHAR(10) NOT NULL,
    current_price NUMERIC,
    unrealized_pnl NUMERIC,
    stop_loss_price NUMERIC,
    take_profit_price NUMERIC,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    trade_ids JSONB -- Array of trade_id's that constitute this position
);

-- Table for logging system events and alerts
CREATE TABLE IF NOT EXISTS system_logs (
    id BIGSERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    service_name VARCHAR(50) NOT NULL,
    level VARCHAR(10) NOT NULL, -- e.g., INFO, WARNING, ERROR, CRITICAL
    message TEXT NOT NULL,
    details JSONB
);
SELECT create_hypertable('system_logs', 'timestamp', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_system_logs_timestamp ON system_logs (timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_system_logs_service_name_level ON system_logs (service_name, level);
