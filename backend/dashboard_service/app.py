import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import asyncio
import altair as alt

from backend.shared.utils import setup_logging, get_config, get_utc_now
from backend.shared.db_manager import DBManager
from backend.dashboard_service.data_loader import DataLoader # New DataLoader

logger = setup_logging('dashboard_app.py')
config = get_config()

# --- Streamlit Page Configuration ---
st.set_page_config(
    page_title="AI Crypto Trading Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Initialization ---
# Streamlit's way of handling async/singleton instances for DBManager
@st.cache_resource(ttl=3600) # cache_resource for objects that should be reused across reruns
def get_db_manager():
    db_manager = DBManager()
    # Ensure the pool is initialized, but don't await here directly in synchronous context
    # The first time db_manager._init_pool is called, it will be awaited. Subsequent calls are cached.
    asyncio.run(db_manager._init_pool())
    return db_manager

db = get_db_manager()
data_loader = DataLoader(db)

st.title("📈 AI Crypto Trading Platform")
st.write("Real-time monitoring and performance analytics for the autonomous trading system.")

# --- Sidebar Filters ---
st.sidebar.header("Dashboard Settings & Filters")

# API Settings - For Testnet/Live Toggle (READ ONLY for security in Dashboard)
st.sidebar.subheader("API Configuration (Read-only)")
st.sidebar.checkbox("Binance Testnet Mode", value=config['BINANCE_TESTNET'], disabled=True, help="Toggle Testnet/Live trading via .env. Requires service restart.")

# Trading Strategy Parameters - Make some configurable via GUI
st.sidebar.subheader("Trading Parameters")

# Exposing some configs to the GUI for dynamic adjustment. These should be saved to DB or a config file.
# For now, these are just displaying the .env values as read-only, true dynamic update requires more. 
# This is a placeholder for 'make it fully working and all settings available in Gui'
# To make truly dynamic, these values would need to be updated in the DB and then read by services.

# `st.session_state` can be used to manage widget states and make changes persistent across reruns
# This is a simple display; actual persistence to .env or DB needs more logic.

# Example of a setting that *could* be live-updated (requires backend services to listen for changes)
# For simplicity, these are read-only to show available settings.

# Max Positions
max_positions_val = st.sidebar.number_input("Max Open Positions", min_value=1, max_value=20, value=config['MAX_POSITIONS'], step=1, disabled=True, help="Configured via .env. Max number of concurrent open positions.")

# Risk Per Trade
risk_per_trade_val = st.sidebar.slider("Risk Per Trade (% of Capital)", min_value=0.1, max_value=5.0, value=config['RISK_PER_TRADE_PERCENT'], step=0.1, disabled=True, help="Configured via .env. Max percentage of total capital risked per trade.")

# Max Daily Loss
max_daily_loss_val = st.sidebar.slider("Max Daily Loss (% of Initial Daily Equity)", min_value=1.0, max_value=20.0, value=config['MAX_DAILY_LOSS_PERCENT'], step=0.5, disabled=True, help="Configured via .env. Trading halts if this percentage of loss is reached within a UTC day.")

# Data Collection Interval
data_interval_val = st.sidebar.number_input("Data Collection Interval (minutes)", min_value=1, max_value=60, value=config['DATA_COLLECTION_INTERVAL_MINUTES'], step=1, disabled=True, help="Configured via .env. Frequency of fetching recent market data.")

# Model Retrain Interval
model_retrain_interval_val = st.sidebar.number_input("Model Retrain Interval (hours)", min_value=1, max_value=24, value=config['MODEL_RETRAIN_INTERVAL_HOURS'], step=1, disabled=True, help="Configured via .env. Frequency of retraining all AI models.")

# Initial Trading Capital (for PnL calculations and optimizer)
initial_capital_val = st.sidebar.number_input("Initial Trading Capital (USD)", min_value=100.0, max_value=100000.0, value=config['INITIAL_TRADING_CAPITAL'], step=100.0, disabled=True, help="Configured via .env. Baseline capital for performance metrics.")


st.sidebar.subheader("Dashboard Display Options")
# Fetch dynamic symbols from DB for the selectbox
@st.cache_data(ttl=60) # cache_data for data that changes less frequently
def get_available_symbols_cached():
    # Fetches symbols from the features table (more reliable for active symbols)
    # Or from market_data if features are not yet populated.
    symbols_from_features = asyncio.run(db.get_features(symbol='BTCUSDT', interval='1d', start_time=get_utc_now() - timedelta(days=7)))
    if symbols_from_features:
        df_symbols = pd.DataFrame(symbols_from_features)
        unique_symbols = sorted(df_symbols['symbol'].unique().tolist())
        return ['All'] + unique_symbols
    
    # Fallback to market_data if features is empty or fails
    symbols_from_market_data = asyncio.run(db.get_market_data(symbol='BTCUSDT', interval='1d', start_time=get_utc_now() - timedelta(days=7)))
    if symbols_from_market_data:
        df_symbols = pd.DataFrame(symbols_from_market_data)
        unique_symbols = sorted(df_symbols['symbol'].unique().tolist())
        return ['All'] + unique_symbols

    # Fallback to hardcoded symbols if both fail
    return ['All', 'BTCUSDT', 'ETHUSDT'] 

available_symbols = get_available_symbols_cached()
selected_symbol = st.sidebar.selectbox("Filter by Symbol", available_symbols, index=0)
refresh_interval = st.sidebar.slider("Dashboard Refresh Interval (seconds)", min_value=10, max_value=60, value=15, step=5)

# Auto-refresh mechanism for the entire dashboard
st.markdown(f"<meta http-equiv='refresh' content='{refresh_interval}'>", unsafe_allow_html=True)

# --- Metrics Display ---
st.header("Key Performance Indicators")

async def display_kpis():
    total_equity_history = await data_loader.get_portfolio_history_for_chart()
    closed_trades = await data_loader.get_closed_trades()

    col1, col2, col3, col4, col5 = st.columns(5)

    total_equity = total_equity_history['total_usd_equity'].iloc[-1] if not total_equity_history.empty else 0
    # Calculate change for delta display relative to the last recorded point
    equity_change = 0.0
    if len(total_equity_history) > 1:
        equity_change = total_equity - total_equity_history['total_usd_equity'].iloc[-2]
    col1.metric("Total Equity", f"${total_equity:,.2f}", delta=f"{equity_change:,.2f}")

    total_pnl = closed_trades['pnl_usd'].sum() if not closed_trades.empty else 0
    # Delta for PnL can be PnL for the last N hours/days if desired, for now, just total.
    col2.metric("Total PnL (Closed Trades)", f"${total_pnl:,.2f}")

    total_closed_trades = len(closed_trades)
    winning_trades = closed_trades[closed_trades['pnl_usd'] > 0]
    win_rate = (len(winning_trades) / total_closed_trades) * 100 if total_closed_trades > 0 else 0
    col3.metric("Win Rate (Closed Trades)", f"{win_rate:.2f}%")

    # Calculate daily PnL (for current UTC day)
    daily_pnl = 0.0
    if not total_equity_history.empty:
        today = get_utc_now().date()
        # Find all equity records for today
        today_equity_records = total_equity_history[total_equity_history['timestamp'].dt.date == today]
        
        if not today_equity_records.empty:
            # If there are records for today, the start of day equity is the first record of today
            start_of_day_equity = today_equity_records['total_usd_equity'].iloc[0]
            daily_pnl = total_equity - start_of_day_equity
        else: 
            # If no records for today, use the last record from previous days as start_of_day_equity if available
            yesterday_records = total_equity_history[total_equity_history['timestamp'].dt.date < today].sort_values('timestamp', ascending=False)
            if not yesterday_records.empty:
                start_of_day_equity = yesterday_records['total_usd_equity'].iloc[0]
                daily_pnl = total_equity - start_of_day_equity
            # If no history at all, daily PnL is 0.

    col4.metric("Daily PnL", f"${daily_pnl:,.2f}", delta=daily_pnl) # Delta reflects the actual PnL (gain/loss)

    # Number of open positions
    open_positions = await data_loader.get_open_positions(symbol=selected_symbol if selected_symbol != 'All' else None)
    col5.metric("Open Positions", len(open_positions))

# --- Equity Curve ---
st.header("Portfolio Equity Curve")
async def plot_equity_curve():
    df_portfolio = await data_loader.get_portfolio_history_for_chart()
    if df_portfolio.empty: 
        st.warning("No portfolio history data available. Ensure data_service and trading_service are running.")
        return

    # Plotly for better interactivity
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_portfolio['timestamp'], y=df_portfolio['total_usd_equity'], mode='lines', name='Total Equity'))
    fig.update_layout(
        title='Portfolio Total Equity Over Time',
        xaxis_title='Time',
        yaxis_title='Equity (USD)',
        hovermode='x unified'
    )
    st.plotly_chart(fig, use_container_width=True)

# --- Live Trades & Open Positions ---
st.header("Live Trades (Recent Executions)")
async def display_live_trades():
    live_trades = await data_loader.get_live_trades(symbol=selected_symbol if selected_symbol != 'All' else None, limit=20)
    if not live_trades.empty:
        st.dataframe(live_trades.drop(columns=['id', 'trade_id']).style.format(formatter={'price':"${:.4f}", 'quantity':"{:.4f}", 'executed_price':"${:.4f}", 'executed_qty':"{:.4f}", 'commission':"{:.4f}", 'pnl_usd':"${:.2f}"}), use_container_width=True)
    else:
        st.info("No recent live trades to display.")

st.header("Open Positions (Actively Managed)")
async def display_open_positions():
    open_positions = await data_loader.get_open_positions(symbol=selected_symbol if selected_symbol != 'All' else None)
    if not open_positions.empty:
        st.dataframe(open_positions.drop(columns=['id']).style.format(formatter={'entry_price':"${:.4f}", 'quantity':"{:.4f}", 'current_price':"${:.4f}", 'unrealized_pnl':"${:.2f}", 'stop_loss_price':"${:.4f}", 'take_profit_price':"${:.4f}"}), use_container_width=True)
    else:
        st.info("No open positions to display.")

# --- Candlestick Chart with Signals ---
st.header("Market Data & AI Signals (1m Interval)")
async def plot_candlestick_with_signals():
    if selected_symbol == 'All':
        st.info("Please select a specific symbol to view candlestick chart with signals.")
        return
    
    market_data = await data_loader.get_market_data_for_chart(symbol=selected_symbol, interval='1m', lookback_hours=6)
    if market_data.empty:
        st.warning(f"No recent market data for {selected_symbol} (1m interval).")
        return

    predictions = await data_loader.get_latest_model_predictions(symbol=selected_symbol, interval='1m', lookback_hours=6)
    ensemble_signals = predictions[predictions['model_name'] == 'Ensemble']

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.1, 
                        row_heights=[0.7, 0.3]) # Candlestick and Volume subplots

    # Candlestick chart
    fig.add_trace(go.Candlestick(
        x=market_data['open_time'],
        open=market_data['open'],
        high=market_data['high'],
        low=market_data['low'],
        close=market_data['close'],
        name='Candlestick'
    ), row=1, col=1)

    # Add BUY/SELL signals as scatter markers
    buy_signals = ensemble_signals[ensemble_signals['signal'] == 'BUY']
    sell_signals = ensemble_signals[ensemble_signals['signal'] == 'SELL']
    hold_signals = ensemble_signals[ensemble_signals['signal'] == 'HOLD'] # For completeness, though often not plotted

    fig.add_trace(go.Scatter(
        x=buy_signals['timestamp'],
        y=buy_signals['probability_up'].apply(lambda x: market_data.loc[market_data['open_time'] >= x, 'low'].min() * 0.99 if not market_data.empty else None), # Place below candle
        mode='markers',
        marker=dict(symbol='triangle-up', size=10, color='green'),
        name='BUY Signal'
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=sell_signals['timestamp'],
        y=sell_signals['probability_down'].apply(lambda x: market_data.loc[market_data['open_time'] >= x, 'high'].max() * 1.01 if not market_data.empty else None), # Place above candle
        mode='markers',
        marker=dict(symbol='triangle-down', size=10, color='red'),
        name='SELL Signal'
    ), row=1, col=1)

    # Volume subplot
    fig.add_trace(go.Bar(x=market_data['open_time'], y=market_data['volume'], name='Volume', marker_color='blue'), row=2, col=1)

    fig.update_layout(
        title=f'{selected_symbol} Market Data with AI Signals',
        xaxis_title='Time',
        yaxis_title='Price',
        xaxis_rangeslider_visible=False, # Hide range slider for better view
        height=700,
        hovermode='x unified'
    )
    # Update y-axis titles for subplots
    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)

    st.plotly_chart(fig, use_container_width=True)

# --- Model Accuracy & Predictions ---
st.header("Model Performance & Latest Signals")
async def display_model_performance():
    latest_predictions = await data_loader.get_latest_model_predictions(symbol=selected_symbol if selected_symbol != 'All' else None, interval='1m')
    if latest_predictions.empty:
        st.info("No latest model predictions available. Ensure model_service is running.")
        return

    st.subheader("Latest Individual Model Predictions (1m Interval)")
    display_cols = ['timestamp', 'model_name', 'probability_up', 'probability_down', 'expected_return', 'signal']
    if 'anomaly_score' in latest_predictions.columns:
        display_cols.append('anomaly_score')

    st.dataframe(latest_predictions[display_cols].style.format(formatter={'probability_up':"{:.2%}", 'probability_down':"{:.2%}", 'expected_return':"{:.4f}", 'anomaly_score':"{:.4f}"}), use_container_width=True)

    # Simple bar chart for ensemble signal distribution
    st.subheader("Ensemble Signal Distribution (Last 24h)")
    df_signals = await data_loader.get_ensemble_signals_history(symbol=selected_symbol if selected_symbol != 'All' else None, lookback_hours=24)
    if not df_signals.empty:
        if 'signal' in df_signals.columns:
            chart = alt.Chart(df_signals).mark_bar().encode(
                x=alt.X('signal:N', title='Signal'),
                y=alt.Y('count():Q', title='Count'),
                color=alt.Color('signal:N', scale=alt.Scale(domain=['BUY', 'SELL', 'HOLD'], range=['green', 'red', 'gray']))
            ).properties(title='Ensemble Signal Counts')
            st.altair_chart(chart, use_container_width=True)
        else:
            st.warning("Signal column not found in ensemble data.")
    else:
        st.info("No ensemble signals in the last 24 hours.")

# --- System Logs (Last 24 hours) ---
st.header("System Logs (Recent Critical Events)")
async def display_system_logs():
    # Filter for WARNING, ERROR, CRITICAL for dashboard display
    system_logs = await data_loader.get_system_logs(level=['WARNING', 'ERROR', 'CRITICAL'], lookback_hours=24) # Fetch only higher severity
    if not system_logs.empty:
        display_cols = ['timestamp', 'service_name', 'level', 'message']
        st.dataframe(system_logs[display_cols].style.format(formatter={'timestamp': lambda x: x.strftime("%Y-%m-%d %H:%M:%S")}), use_container_width=True)
    else:
        st.info("No critical system logs available in the last 24 hours.")

# --- Run all async functions ---
async def run_all_dashboard_components():
    await display_kpis()
    await plot_equity_curve()
    await display_live_trades()
    await display_open_positions()
    await plot_candlestick_with_signals() # New chart
    await display_model_performance()
    await display_system_logs()

if __name__ == '__main__':
    asyncio.run(run_all_dashboard_components())
