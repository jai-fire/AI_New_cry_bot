import asyncio
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from backend.shared.db_manager import DBManager
from backend.shared.utils import setup_logging, get_utc_now, from_jsonb

logger = setup_logging('dashboard_data_loader.py')

class DataLoader:
    def __init__(self, db_manager: DBManager):
        self.db_manager = db_manager

    async def get_market_data_for_chart(self, symbol: str, interval: str, lookback_hours: int = 6) -> pd.DataFrame:
        start_time = get_utc_now() - timedelta(hours=lookback_hours)
        raw_data = await self.db_manager.get_market_data(symbol, interval, start_time, get_utc_now())
        if not raw_data: return pd.DataFrame()
        df = pd.DataFrame(raw_data)
        df['open_time'] = pd.to_datetime(df['open_time'])
        df['close_time'] = pd.to_datetime(df['close_time'])
        return df.sort_values('open_time')

    async def get_portfolio_history_for_chart(self, lookback_days: int = 30) -> pd.DataFrame:
        start_time = get_utc_now() - timedelta(days=lookback_days)
        # Fetch all portfolio history, then filter for USDT and total_usd_equity
        raw_data = await self.db_manager.get_portfolio_history(limit=5000) # Fetch enough for chart
        if not raw_data: return pd.DataFrame()
        
        df = pd.DataFrame(raw_data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df[df['timestamp'] >= start_time] # Filter by lookback
        df = df.sort_values('timestamp')
        
        # Get the latest total_usd_equity for each timestamp where it's recorded (usually one asset like USDT)
        df_equity = df.dropna(subset=['total_usd_equity']).drop_duplicates(subset=['timestamp'], keep='last')
        return df_equity[['timestamp', 'total_usd_equity']].dropna() 

    async def get_live_trades(self, symbol: Optional[str] = None, limit: int = 20) -> pd.DataFrame:
        # Fetch trades that are not 'CLOSED' or 'CANCELED'
        raw_data = await self.db_manager.get_trades(symbol=symbol, status=None, limit=limit) # Fetch all statuses
        if not raw_data: return pd.DataFrame()
        df = pd.DataFrame(raw_data)
        df = df[~df['status'].isin(['CLOSED', 'CANCELED', 'EXPIRED'])] # Filter for truly live/pending trades
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['update_time'] = pd.to_datetime(df['update_time'])
        df['strategy_params'] = df['strategy_params'].apply(lambda x: from_jsonb(x) if x else None) # Deserialize JSONB
        return df.sort_values('timestamp', ascending=False)

    async def get_closed_trades(self, lookback_days: int = 30) -> pd.DataFrame:
        start_time = get_utc_now() - timedelta(days=lookback_days)
        raw_data = await self.db_manager.get_trades(status='CLOSED', limit=1000) # Fetch more for analytics
        if not raw_data: return pd.DataFrame() # Check if raw_data is empty
        df = pd.DataFrame(raw_data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df[df['timestamp'] >= start_time] # Filter by lookback
        df['strategy_params'] = df['strategy_params'].apply(lambda x: from_jsonb(x) if x else None) # Deserialize JSONB
        return df

    async def get_open_positions(self, symbol: Optional[str] = None) -> pd.DataFrame:
        raw_data = await self.db_manager.get_open_positions()
        if not raw_data: return pd.DataFrame() # Check if raw_data is empty
        df = pd.DataFrame(raw_data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['trade_ids'] = df['trade_ids'].apply(lambda x: from_jsonb(x) if x else None) # Deserialize JSONB
        if symbol: df = df[df['symbol'] == symbol]
        return df

    async def get_latest_model_predictions(self, symbol: Optional[str] = None, interval: str = '1m', lookback_hours: int = 2) -> pd.DataFrame:
        # Fetch predictions from the last X hours to ensure we get the latest
        start_time = get_utc_now() - timedelta(hours=lookback_hours)
        raw_data = await self.db_manager.get_model_predictions(symbol=symbol, interval=interval, start_time=start_time)
        if not raw_data: return pd.DataFrame() # Check if raw_data is empty
        
        df = pd.DataFrame(raw_data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        # For each model and symbol, get the absolute latest prediction
        df = df.sort_values('timestamp', ascending=False).drop_duplicates(subset=['symbol', 'model_name'], keep='first')
        return df.sort_values('timestamp', ascending=False)

    async def get_ensemble_signals_history(self, symbol: Optional[str] = None, lookback_hours: int = 24) -> pd.DataFrame:
        start_time = get_utc_now() - timedelta(hours=lookback_hours)
        raw_data = await self.db_manager.get_model_predictions(symbol=symbol, interval='1m', start_time=start_time)
        if not raw_data: return pd.DataFrame() # Check if raw_data is empty
        df = pd.DataFrame(raw_data)
        df = df[df['model_name'] == 'Ensemble']
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df[['timestamp', 'symbol', 'signal']]

    async def get_system_logs(self, service_name: Optional[str] = None, level: Optional[List[str]] = None, lookback_hours: int = 24) -> pd.DataFrame:
        raw_data = await self.db_manager.get_system_logs(service_name=service_name, level=None, limit=500) # Fetch all, then filter levels
        if not raw_data: return pd.DataFrame() # Check if raw_data is empty
        df = pd.DataFrame(raw_data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        start_time = get_utc_now() - timedelta(hours=lookback_hours)
        df = df[df['timestamp'] >= start_time] # Filter by lookback
        if level: # Apply level filter if provided
            df = df[df['level'].isin(level)]
        df['details'] = df['details'].apply(lambda x: from_jsonb(x) if x else None) # Deserialize JSONB
        return df.sort_values('timestamp', ascending=False)
