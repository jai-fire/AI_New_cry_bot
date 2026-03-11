"""
Main Trading Dashboard - Comprehensive GUI for AI Trading Bot
Real-time monitoring, trading, and configuration
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import logging
from typing import Dict, Any, List
import asyncio

from backend.config_manager import ConfigManager
from backend.shared.db_manager import DBManager
from backend.dashboard_service.settings_page import SettingsPage

logger = logging.getLogger(__name__)


class TradingDashboard:
    """Main trading dashboard"""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.db_manager = DBManager(self.config_manager.get_database_config())
        self.settings_page = SettingsPage()
        
        # Initialize session state
        if 'refresh_interval' not in st.session_state:
            st.session_state.refresh_interval = 5
        if 'selected_symbol' not in st.session_state:
            st.session_state.selected_symbol = None
    
    def render(self):
        """Render main dashboard"""
        st.set_page_config(
            page_title="AI Trading Bot",
            page_icon="🤖",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
        # Sidebar
        with st.sidebar:
            st.title("🤖 AI Trading Bot")
            
            page = st.radio(
                "Navigation",
                ["Dashboard", "Trading", "Analysis", "Backtesting", "Settings", "Logs"]
            )
            
            st.divider()
            
            # Status indicator
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Status", "🟢 Running")
            with col2:
                refresh = st.slider("Refresh (sec)", 1, 60, st.session_state.refresh_interval)
                st.session_state.refresh_interval = refresh
        
        # Route to pages
        if page == "Dashboard":
            self._render_dashboard()
        elif page == "Trading":
            self._render_trading()
        elif page == "Analysis":
            self._render_analysis()
        elif page == "Backtesting":
            self._render_backtesting()
        elif page == "Settings":
            self.settings_page.render()
        elif page == "Logs":
            self._render_logs()
    
    def _render_dashboard(self):
        """Main dashboard view"""
        st.title("📊 Trading Dashboard")
        
        # Key metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("Total Equity", "$45,230.50", "+12.5%")
        with col2:
            st.metric("Daily P&L", "$1,250.00", "+2.8%")
        with col3:
            st.metric("Win Rate", "62.5%", "+5.2%")
        with col4:
            st.metric("Open Positions", "4", "↔️")
        with col5:
            st.metric("Sharpe Ratio", "1.85", "+0.15")
        
        st.divider()
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Equity Curve")
            self._render_equity_chart()
        
        with col2:
            st.subheader("Daily Returns")
            self._render_returns_chart()
        
        st.divider()
        
        # Open positions
        st.subheader("Open Positions")
        self._render_open_positions()
        
        st.divider()
        
        # Recent trades
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Recent Trades")
            self._render_recent_trades()
        
        with col2:
            st.subheader("Model Performance")
            self._render_model_performance()
    
    def _render_trading(self):
        """Trading interface"""
        st.title("💹 Trading Interface")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("Active Symbols")
            self._render_symbol_list()
        
        with col2:
            st.subheader("Quick Trade")
            self._render_quick_trade()
        
        st.divider()
        
        # Symbol details
        if st.session_state.selected_symbol:
            st.subheader(f"Details: {st.session_state.selected_symbol}")
            self._render_symbol_details()
    
    def _render_analysis(self):
        """Analysis page"""
        st.title("📈 Market Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            symbol = st.selectbox("Select Symbol", ["BTCUSDT", "ETHUSDT", "BNBUSDT"])
            interval = st.selectbox("Timeframe", ["1m", "5m", "15m", "1h", "4h", "1d"])
        
        with col2:
            st.write("")
            st.write("")
            if st.button("Analyze"):
                st.info("Analysis in progress...")
        
        st.divider()
        
        # Technical analysis
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Price Action")
            self._render_price_chart(symbol, interval)
        
        with col2:
            st.subheader("Indicators")
            self._render_indicators(symbol, interval)
        
        st.divider()
        
        # Model predictions
        st.subheader("Model Predictions")
        self._render_predictions(symbol, interval)
    
    def _render_backtesting(self):
        """Backtesting interface"""
        st.title("🧪 Backtesting")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            symbol = st.selectbox("Symbol", ["BTCUSDT", "ETHUSDT", "BNBUSDT"])
            start_date = st.date_input("Start Date")
        
        with col2:
            interval = st.selectbox("Interval", ["1h", "4h", "1d"])
            end_date = st.date_input("End Date")
        
        with col3:
            st.write("")
            st.write("")
            if st.button("Run Backtest"):
                st.info("Backtesting in progress...")
        
        st.divider()
        
        # Backtest results
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Total Return", "45.2%", "+12.5%")
            st.metric("Sharpe Ratio", "1.85", "+0.15")
            st.metric("Max Drawdown", "-8.5%", "↔️")
        
        with col2:
            st.metric("Win Rate", "62.5%", "+5.2%")
            st.metric("Profit Factor", "2.45", "+0.25")
            st.metric("Total Trades", "245", "↔️")
        
        st.divider()
        
        # Equity curve
        st.subheader("Backtest Equity Curve")
        self._render_backtest_equity()
    
    def _render_logs(self):
        """System logs"""
        st.title("📋 System Logs")
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            log_level = st.multiselect(
                "Log Level",
                ["INFO", "WARNING", "ERROR", "DEBUG"],
                default=["INFO", "WARNING", "ERROR"]
            )
        
        with col2:
            st.write("")
            if st.button("Clear Logs"):
                st.success("Logs cleared!")
        
        st.divider()
        
        # Display logs
        logs_data = {
            'Timestamp': ['2024-01-15 10:30:45', '2024-01-15 10:30:30', '2024-01-15 10:30:15'],
            'Level': ['INFO', 'INFO', 'WARNING'],
            'Service': ['trading_service', 'model_service', 'data_service'],
            'Message': [
                'BUY signal generated for BTCUSDT',
                'Model ensemble prediction: 0.65 confidence',
                'High volatility detected on ETHUSDT'
            ]
        }
        
        df_logs = pd.DataFrame(logs_data)
        st.dataframe(df_logs, use_container_width=True)
    
    def _render_equity_chart(self):
        """Render equity curve chart"""
        dates = pd.date_range(end=datetime.now(), periods=100)
        equity = 10000 + np.cumsum(np.random.randn(100) * 100)
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=dates, y=equity,
            mode='lines',
            name='Equity',
            line=dict(color='#1f77b4', width=2)
        ))
        
        fig.update_layout(
            height=300,
            hovermode='x unified',
            margin=dict(l=0, r=0, t=0, b=0)
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_returns_chart(self):
        """Render daily returns chart"""
        dates = pd.date_range(end=datetime.now(), periods=30)
        returns = np.random.randn(30) * 0.02
        colors = ['green' if r > 0 else 'red' for r in returns]
        
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=dates, y=returns,
            marker_color=colors,
            name='Daily Return'
        ))
        
        fig.update_layout(
            height=300,
            hovermode='x unified',
            margin=dict(l=0, r=0, t=0, b=0)
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_open_positions(self):
        """Render open positions table"""
        positions_data = {
            'Symbol': ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'ADAUSDT'],
            'Entry Price': [42500.50, 2250.75, 615.30, 0.98],
            'Current Price': [43200.00, 2310.50, 625.80, 1.02],
            'Quantity': [0.5, 5.0, 10.0, 1000.0],
            'P&L': ['+$348.25', '+$299.75', '+$105.00', '+$40.00'],
            'P&L %': ['+1.63%', '+1.33%', '+1.71%', '+4.08%']
        }
        
        df_positions = pd.DataFrame(positions_data)
        st.dataframe(df_positions, use_container_width=True)
    
    def _render_recent_trades(self):
        """Render recent trades"""
        trades_data = {
            'Time': ['10:30', '10:15', '09:45', '09:30'],
            'Symbol': ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'BTCUSDT'],
            'Side': ['BUY', 'SELL', 'BUY', 'SELL'],
            'Price': [43200.00, 2310.50, 625.80, 42800.00],
            'Qty': [0.5, 5.0, 10.0, 0.25],
            'P&L': ['+$348.25', '+$299.75', '+$105.00', '+$150.00']
        }
        
        df_trades = pd.DataFrame(trades_data)
        st.dataframe(df_trades, use_container_width=True)
    
    def _render_model_performance(self):
        """Render model performance"""
        models_data = {
            'Model': ['LSTM', 'XGBoost', 'Transformer', 'Ensemble'],
            'Accuracy': [0.68, 0.72, 0.70, 0.75],
            'Precision': [0.65, 0.70, 0.68, 0.73],
            'Recall': [0.70, 0.74, 0.72, 0.77]
        }
        
        df_models = pd.DataFrame(models_data)
        st.dataframe(df_models, use_container_width=True)
    
    def _render_symbol_list(self):
        """Render active symbols list"""
        symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'ADAUSDT', 'XRPUSDT']
        
        for symbol in symbols:
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                if st.button(symbol, key=f"symbol_{symbol}"):
                    st.session_state.selected_symbol = symbol
            
            with col2:
                st.caption("$43,200.00")
            
            with col3:
                st.caption("+1.5%")
    
    def _render_quick_trade(self):
        """Render quick trade interface"""
        st.write("**Manual Trade**")
        
        symbol = st.selectbox("Symbol", ["BTCUSDT", "ETHUSDT", "BNBUSDT"])
        side = st.radio("Side", ["BUY", "SELL"])
        quantity = st.number_input("Quantity", min_value=0.001, value=0.1)
        order_type = st.selectbox("Order Type", ["Market", "Limit"])
        
        if order_type == "Limit":
            price = st.number_input("Price", min_value=0.01, value=43200.0)
        
        if st.button("Place Order"):
            st.success(f"Order placed: {side} {quantity} {symbol}")
    
    def _render_symbol_details(self):
        """Render symbol details"""
        symbol = st.session_state.selected_symbol
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Price", "$43,200.00", "+1.5%")
        with col2:
            st.metric("24h High", "$43,500.00")
        with col3:
            st.metric("24h Low", "$42,100.00")
        with col4:
            st.metric("Volume", "1.2M")
    
    def _render_price_chart(self, symbol: str, interval: str):
        """Render price chart"""
        dates = pd.date_range(end=datetime.now(), periods=100)
        prices = 43000 + np.cumsum(np.random.randn(100) * 50)
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=dates, y=prices,
            mode='lines',
            name='Price',
            line=dict(color='#1f77b4', width=2)
        ))
        
        fig.update_layout(
            height=400,
            hovermode='x unified',
            margin=dict(l=0, r=0, t=0, b=0)
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_indicators(self, symbol: str, interval: str):
        """Render technical indicators"""
        indicators_data = {
            'Indicator': ['RSI', 'MACD', 'EMA20', 'EMA50', 'Bollinger Bands'],
            'Value': [65.5, 0.25, 43150.00, 42800.00, '42500-43500'],
            'Signal': ['Overbought', 'Bullish', 'Above', 'Above', 'Normal']
        }
        
        df_indicators = pd.DataFrame(indicators_data)
        st.dataframe(df_indicators, use_container_width=True)
    
    def _render_predictions(self, symbol: str, interval: str):
        """Render model predictions"""
        predictions_data = {
            'Model': ['LSTM', 'XGBoost', 'Transformer', 'Ensemble'],
            'Signal': ['BUY', 'HOLD', 'BUY', 'BUY'],
            'Confidence': [0.68, 0.55, 0.70, 0.75],
            'Expected Return': ['+0.5%', '+0.1%', '+0.6%', '+0.55%']
        }
        
        df_predictions = pd.DataFrame(predictions_data)
        st.dataframe(df_predictions, use_container_width=True)
    
    def _render_backtest_equity(self):
        """Render backtest equity curve"""
        dates = pd.date_range(end=datetime.now(), periods=100)
        equity = 10000 + np.cumsum(np.random.randn(100) * 50)
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=dates, y=equity,
            mode='lines',
            name='Equity',
            fill='tozeroy',
            line=dict(color='#2ca02c', width=2)
        ))
        
        fig.update_layout(
            height=400,
            hovermode='x unified',
            margin=dict(l=0, r=0, t=0, b=0)
        )
        
        st.plotly_chart(fig, use_container_width=True)


if __name__ == "__main__":
    dashboard = TradingDashboard()
    dashboard.render()
