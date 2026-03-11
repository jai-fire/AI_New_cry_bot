import os
import logging
from datetime import datetime
import pytz
import json
from dotenv import load_dotenv
import asyncio # Moved to top for consistency

load_dotenv()

# --- Logging Configuration ---
def setup_logging(name, log_file='app.log', level=logging.INFO):
    log_dir = 'logs'
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    handler = logging.FileHandler(os.path.join(log_dir, log_file))
    handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.addHandler(handler)
    logger.addHandler(console_handler)
    return logger

# --- Configuration Loading ---
def get_config():
    config = {
        "BINANCE_API_KEY": os.getenv("BINANCE_API_KEY"),
        "BINANCE_API_SECRET": os.getenv("BINANCE_API_SECRET"),
        "DB_HOST": os.getenv("DB_HOST", "localhost"),
        "DB_PORT": os.getenv("DB_PORT", "5432"),
        "POSTGRES_DB": os.getenv("POSTGRES_DB", "crypto_trading_db"),
        "POSTGRES_USER": os.getenv("POSTGRES_USER", "user"),
        "POSTGRES_PASSWORD": os.getenv("POSTGRES_PASSWORD", "password"),
        "TIMEZONE": os.getenv("TIMEZONE", "UTC"),
        "DATA_COLLECTION_INTERVAL_MINUTES": int(os.getenv("DATA_COLLECTION_INTERVAL_MINUTES", "5")),
        "COIN_SCANNER_INTERVAL_MINUTES": int(os.getenv("COIN_SCANNER_INTERVAL_MINUTES", "5")),
        "MODEL_RETRAIN_INTERVAL_HOURS": int(os.getenv("MODEL_RETRAIN_INTERVAL_HOURS", "6")),
        "MAX_POSITIONS": int(os.getenv("MAX_POSITIONS", "6")),
        "RISK_PER_TRADE_PERCENT": float(os.getenv("RISK_PER_TRADE_PERCENT", "1")),
        "MAX_DAILY_LOSS_PERCENT": float(os.getenv("MAX_DAILY_LOSS_PERCENT", "5")),
        "BINANCE_TESTNET": os.getenv("BINANCE_TESTNET", "False").lower() == "true",
        "INITIAL_TRADING_CAPITAL": float(os.getenv("INITIAL_TRADING_CAPITAL", "1000.0")) # Added for ProfitOptimizer and dashboard
    }
    # Basic validation for critical configs
    if not config["BINANCE_API_KEY"] or not config["BINANCE_API_SECRET"]:
        logging.warning("Binance API keys not set. Trading functions will be limited.")
    return config

# --- Time Utilities ---
def get_utc_now():
    return datetime.now(pytz.utc)

def to_utc_datetime(timestamp_ms: int) -> datetime:
    return datetime.fromtimestamp(timestamp_ms / 1000, tz=pytz.utc)

def format_datetime_for_db(dt: datetime) -> str:
    return dt.isoformat() if dt else None

# --- JSON Handling for DB ---
def to_jsonb(data):
    return json.dumps(data) if data is not None else None

def from_jsonb(data):
    return json.loads(data) if data else None

# --- Common Constants ---
TIME_FRAMES = ['1m', '5m', '15m', '30m', '1h', '2h', '4h', '6h', '8h', '12h', '1d']
BASE_CURRENCY = 'USDT'

# --- Decorators ---
def retry_on_exception(retries=3, delay=5, errors=(Exception,)):
    def decorator(func):
        async def wrapper(*args, **kwargs):
            for i in range(retries):
                try:
                    return await func(*args, **kwargs)
                except errors as e:
                    logging.warning(f"Attempt {i+1}/{retries} failed for {func.__name__}: {e}")
                    if i < retries - 1:
                        await asyncio.sleep(delay)
                    else:
                        raise
        return wrapper
    return decorator
