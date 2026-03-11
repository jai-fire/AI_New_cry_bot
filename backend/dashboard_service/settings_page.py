"""
Comprehensive Settings Page for GUI
Handles all configuration through Streamlit interface
"""
import streamlit as st
import json
from typing import Dict, Any
import logging
from backend.config_manager import ConfigManager

logger = logging.getLogger(__name__)


class SettingsPage:
    """Settings management page"""
    
    def __init__(self):
        self.config_manager = ConfigManager()
    
    def render(self):
        """Render settings page"""
        st.set_page_config(page_title="Settings", layout="wide")
        
        st.title("⚙️ Trading Bot Settings")
        
        # Create tabs for different settings
        tabs = st.tabs([
            "Exchange", "Trading", "Models", "Data", 
            "Notifications", "Backtesting", "Advanced"
        ])
        
        with tabs[0]:
            self._render_exchange_settings()
        
        with tabs[1]:
            self._render_trading_settings()
        
        with tabs[2]:
            self._render_model_settings()
        
        with tabs[3]:
            self._render_data_settings()
        
        with tabs[4]:
            self._render_notification_settings()
        
        with tabs[5]:
            self._render_backtesting_settings()
        
        with tabs[6]:
            self._render_advanced_settings()
    
    def _render_exchange_settings(self):
        """Exchange configuration"""
        st.subheader("Exchange Configuration")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            exchange_name = st.selectbox(
                "Select Exchange",
                ["binance", "coinbase", "kraken", "bybit", "okx", "kucoin"]
            )
        
        with col2:
            if st.button("Add Exchange"):
                st.session_state.show_add_exchange = True
        
        if st.session_state.get('show_add_exchange'):
            st.write("---")
            st.subheader("Add New Exchange")
            
            col1, col2 = st.columns(2)
            
            with col1:
                api_key = st.text_input("API Key", type="password")
                testnet = st.checkbox("Use Testnet")
            
            with col2:
                api_secret = st.text_input("API Secret", type="password")
                market_type = st.selectbox("Market Type", ["spot", "futures", "margin"])
            
            if st.button("Save Exchange"):
                exchange_config = {
                    'name': exchange_name,
                    'api_key': api_key,
                    'api_secret': api_secret,
                    'testnet': testnet,
                    'market_type': market_type,
                    'enabled': True
                }
                self.config_manager.add_exchange(exchange_config)
                st.success(f"Exchange {exchange_name} configured!")
                st.session_state.show_add_exchange = False
        
        # Display configured exchanges
        st.write("---")
        st.subheader("Configured Exchanges")
        
        for exchange in self.config_manager.config.get('exchanges', []):
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.write(f"**{exchange['name'].upper()}**")
                st.caption(f"Market: {exchange.get('market_type', 'spot')}")
            
            with col2:
                if exchange.get('testnet'):
                    st.info("Testnet")
                else:
                    st.warning("Live")
            
            with col3:
                if st.button("Remove", key=f"remove_{exchange['name']}"):
                    self.config_manager.config['exchanges'] = [
                        e for e in self.config_manager.config['exchanges']
                        if e['name'] != exchange['name']
                    ]
                    self.config_manager.save_config()
                    st.rerun()
    
    def _render_trading_settings(self):
        """Trading parameters"""
        st.subheader("Trading Parameters")
        
        trading_config = self.config_manager.get_trading_config()
        
        col1, col2 = st.columns(2)
        
        with col1:
            risk_per_trade = st.slider(
                "Risk Per Trade (%)",
                min_value=0.1,
                max_value=5.0,
                value=trading_config.risk_per_trade * 100,
                step=0.1
            ) / 100
            
            max_positions = st.slider(
                "Max Open Positions",
                min_value=1,
                max_value=20,
                value=trading_config.max_positions
            )
            
            stop_loss_mult = st.slider(
                "Stop Loss Multiplier (x ATR)",
                min_value=0.5,
                max_value=5.0,
                value=trading_config.stop_loss_multiplier,
                step=0.1
            )
        
        with col2:
            max_daily_loss = st.slider(
                "Max Daily Loss (%)",
                min_value=1.0,
                max_value=20.0,
                value=trading_config.max_daily_loss * 100,
                step=0.5
            ) / 100
            
            take_profit_mult = st.slider(
                "Take Profit Multiplier (x ATR)",
                min_value=0.5,
                max_value=10.0,
                value=trading_config.take_profit_multiplier,
                step=0.1
            )
            
            max_leverage = st.slider(
                "Max Leverage",
                min_value=1.0,
                max_value=10.0,
                value=trading_config.max_leverage,
                step=0.5
            )
        
        col1, col2 = st.columns(2)
        
        with col1:
            order_type = st.selectbox(
                "Order Type",
                ["market", "limit"],
                index=0 if trading_config.order_type == "market" else 1
            )
            
            position_sizing = st.selectbox(
                "Position Sizing",
                ["kelly", "fixed", "dynamic"],
                index=["kelly", "fixed", "dynamic"].index(trading_config.position_sizing)
            )
        
        with col2:
            slippage = st.slider(
                "Slippage Tolerance (%)",
                min_value=0.01,
                max_value=1.0,
                value=trading_config.slippage_tolerance * 100,
                step=0.01
            ) / 100
            
            min_volume = st.number_input(
                "Min Volume (USD)",
                min_value=100.0,
                value=trading_config.min_volume_usd,
                step=100.0
            )
        
        if st.button("Save Trading Settings"):
            self.config_manager.update_trading_config(
                risk_per_trade=risk_per_trade,
                max_positions=max_positions,
                max_daily_loss=max_daily_loss,
                stop_loss_multiplier=stop_loss_mult,
                take_profit_multiplier=take_profit_mult,
                position_sizing=position_sizing,
                order_type=order_type,
                slippage_tolerance=slippage,
                min_volume_usd=min_volume,
                max_leverage=max_leverage
            )
            st.success("Trading settings saved!")
    
    def _render_model_settings(self):
        """Model configuration"""
        st.subheader("AI Model Configuration")
        
        model_config = self.config_manager.get_model_config()
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.write("**Enabled Models**")
            
            all_models = [
                'lstm', 'gru', 'transformer', 'attention', 'wavenet',
                'xgboost', 'lightgbm', 'catboost', 'random_forest',
                'svm', 'arima', 'garch', 'hybrid'
            ]
            
            enabled_models = st.multiselect(
                "Select Models to Use",
                all_models,
                default=model_config.enabled_models
            )
        
        with col2:
            ensemble_method = st.selectbox(
                "Ensemble Method",
                ["weighted_average", "voting", "stacking"],
                index=["weighted_average", "voting", "stacking"].index(model_config.ensemble_method)
            )
        
        st.write("---")
        st.write("**Model Weights**")
        
        weights = {}
        cols = st.columns(3)
        
        for idx, model in enumerate(enabled_models):
            with cols[idx % 3]:
                weight = st.slider(
                    f"{model.upper()} Weight",
                    min_value=0.0,
                    max_value=1.0,
                    value=model_config.model_weights.get(model, 1.0 / len(enabled_models)),
                    step=0.01,
                    key=f"weight_{model}"
                )
                weights[model] = weight
        
        # Normalize weights
        total_weight = sum(weights.values())
        if total_weight > 0:
            weights = {k: v / total_weight for k, v in weights.items()}
        
        col1, col2 = st.columns(2)
        
        with col1:
            retrain_hours = st.slider(
                "Retrain Interval (hours)",
                min_value=1,
                max_value=24,
                value=model_config.retrain_interval_hours
            )
            
            confidence_threshold = st.slider(
                "Confidence Threshold",
                min_value=0.5,
                max_value=0.95,
                value=model_config.confidence_threshold,
                step=0.01
            )
        
        with col2:
            use_meta_learning = st.checkbox(
                "Use Meta-Learning",
                value=model_config.use_meta_learning
            )
            
            use_transfer_learning = st.checkbox(
                "Use Transfer Learning",
                value=model_config.use_transfer_learning
            )
        
        if st.button("Save Model Settings"):
            self.config_manager.update_model_config(
                enabled_models=enabled_models,
                ensemble_method=ensemble_method,
                model_weights=weights,
                retrain_interval_hours=retrain_hours,
                confidence_threshold=confidence_threshold,
                use_meta_learning=use_meta_learning,
                use_transfer_learning=use_transfer_learning
            )
            st.success("Model settings saved!")
    
    def _render_data_settings(self):
        """Data collection settings"""
        st.subheader("Data Collection Settings")
        
        data_config = self.config_manager.get_data_config()
        
        col1, col2 = st.columns(2)
        
        with col1:
            intervals = st.multiselect(
                "Timeframe Intervals",
                ["1m", "5m", "15m", "1h", "4h", "1d"],
                default=data_config.intervals
            )
            
            collection_interval = st.slider(
                "Data Collection Interval (minutes)",
                min_value=1,
                max_value=60,
                value=data_config.data_collection_interval_minutes
            )
        
        with col2:
            scanner_interval = st.slider(
                "Coin Scanner Interval (minutes)",
                min_value=1,
                max_value=60,
                value=data_config.coin_scanner_interval_minutes
            )
            
            feature_engineering = st.checkbox(
                "Enable Feature Engineering",
                value=data_config.feature_engineering_enabled
            )
        
        if st.button("Save Data Settings"):
            self.config_manager.update_data_config(
                intervals=intervals,
                data_collection_interval_minutes=collection_interval,
                coin_scanner_interval_minutes=scanner_interval,
                feature_engineering_enabled=feature_engineering
            )
            st.success("Data settings saved!")
    
    def _render_notification_settings(self):
        """Notification configuration"""
        st.subheader("Notification Settings")
        
        notif_config = self.config_manager.get_notification_config()
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Telegram Notifications**")
            telegram_enabled = st.checkbox(
                "Enable Telegram",
                value=notif_config.get('telegram_enabled', False)
            )
            
            if telegram_enabled:
                telegram_token = st.text_input(
                    "Telegram Bot Token",
                    value=notif_config.get('telegram_token', ''),
                    type="password"
                )
                telegram_chat_id = st.text_input(
                    "Telegram Chat ID",
                    value=notif_config.get('telegram_chat_id', '')
                )
        
        with col2:
            st.write("**Email Notifications**")
            email_enabled = st.checkbox(
                "Enable Email",
                value=notif_config.get('email_enabled', False)
            )
            
            if email_enabled:
                email_address = st.text_input(
                    "Email Address",
                    value=notif_config.get('email_address', '')
                )
        
        if st.button("Save Notification Settings"):
            self.config_manager.update_notification_config(
                telegram_enabled=telegram_enabled,
                telegram_token=telegram_token if telegram_enabled else '',
                telegram_chat_id=telegram_chat_id if telegram_enabled else '',
                email_enabled=email_enabled,
                email_address=email_address if email_enabled else ''
            )
            st.success("Notification settings saved!")
    
    def _render_backtesting_settings(self):
        """Backtesting configuration"""
        st.subheader("Backtesting Settings")
        
        backtest_config = self.config_manager.get_backtesting_config()
        
        col1, col2 = st.columns(2)
        
        with col1:
            initial_capital = st.number_input(
                "Initial Capital (USD)",
                min_value=100.0,
                value=backtest_config.get('initial_capital', 10000.0),
                step=100.0
            )
            
            commission = st.slider(
                "Commission (%)",
                min_value=0.0,
                max_value=1.0,
                value=backtest_config.get('commission', 0.001) * 100,
                step=0.001
            ) / 100
        
        with col2:
            slippage = st.slider(
                "Slippage (%)",
                min_value=0.0,
                max_value=1.0,
                value=backtest_config.get('slippage', 0.0005) * 100,
                step=0.0001
            ) / 100
        
        if st.button("Save Backtesting Settings"):
            self.config_manager.config['backtesting'] = {
                'enabled': True,
                'initial_capital': initial_capital,
                'commission': commission,
                'slippage': slippage
            }
            self.config_manager.save_config()
            st.success("Backtesting settings saved!")
    
    def _render_advanced_settings(self):
        """Advanced settings"""
        st.subheader("Advanced Settings")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Configuration Management**")
            
            if st.button("Export Configuration"):
                config_json = json.dumps(self.config_manager.config, indent=2)
                st.download_button(
                    label="Download Config",
                    data=config_json,
                    file_name="trading_bot_config.json",
                    mime="application/json"
                )
        
        with col2:
            st.write("**Import Configuration**")
            
            uploaded_file = st.file_uploader("Upload Config File", type="json")
            if uploaded_file:
                try:
                    config_data = json.load(uploaded_file)
                    self.config_manager.config = config_data
                    self.config_manager.save_config()
                    st.success("Configuration imported!")
                except Exception as e:
                    st.error(f"Error importing config: {e}")
        
        st.write("---")
        st.write("**System Information**")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Config File", str(self.config_manager.config_file))
        
        with col2:
            st.metric("Exchanges", len(self.config_manager.config.get('exchanges', [])))
        
        with col3:
            st.metric("Enabled Models", len(self.config_manager.get_model_config().enabled_models))


if __name__ == "__main__":
    settings = SettingsPage()
    settings.render()
