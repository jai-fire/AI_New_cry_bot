// API Communication Module

const API_BASE_URL = 'http://localhost:8000/api';

class TradingBotAPI {
    constructor(baseURL = API_BASE_URL) {
        this.baseURL = baseURL;
        this.token = localStorage.getItem('auth_token');
    }

    // Helper method for API calls
    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };

        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }

        try {
            const response = await fetch(url, {
                ...options,
                headers
            });

            if (!response.ok) {
                throw new Error(`API Error: ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('API Request Error:', error);
            throw error;
        }
    }

    // Dashboard Endpoints
    async getDashboardMetrics() {
        return this.request('/dashboard/metrics');
    }

    async getEquityCurve(days = 100) {
        return this.request(`/dashboard/equity-curve?days=${days}`);
    }

    async getDailyReturns(days = 30) {
        return this.request(`/dashboard/daily-returns?days=${days}`);
    }

    async getOpenPositions() {
        return this.request('/dashboard/positions');
    }

    async getRecentTrades(limit = 10) {
        return this.request(`/dashboard/trades?limit=${limit}`);
    }

    async getModelPerformance() {
        return this.request('/dashboard/model-performance');
    }

    // Trading Endpoints
    async getActiveSymbols() {
        return this.request('/trading/symbols');
    }

    async placeOrder(symbol, side, quantity, orderType, price = null) {
        return this.request('/trading/order', {
            method: 'POST',
            body: JSON.stringify({
                symbol,
                side,
                quantity,
                orderType,
                price
            })
        });
    }

    async closePosition(symbol, quantity) {
        return this.request('/trading/close-position', {
            method: 'POST',
            body: JSON.stringify({ symbol, quantity })
        });
    }

    async getAccountBalance() {
        return this.request('/trading/balance');
    }

    // Analysis Endpoints
    async getPriceData(symbol, interval, limit = 100) {
        return this.request(`/analysis/price?symbol=${symbol}&interval=${interval}&limit=${limit}`);
    }

    async getIndicators(symbol, interval) {
        return this.request(`/analysis/indicators?symbol=${symbol}&interval=${interval}`);
    }

    async getPredictions(symbol, interval) {
        return this.request(`/analysis/predictions?symbol=${symbol}&interval=${interval}`);
    }

    // Backtesting Endpoints
    async runBacktest(symbol, startDate, endDate, interval) {
        return this.request('/backtesting/run', {
            method: 'POST',
            body: JSON.stringify({
                symbol,
                startDate,
                endDate,
                interval
            })
        });
    }

    async getBacktestResults(backtestId) {
        return this.request(`/backtesting/results/${backtestId}`);
    }

    // Settings Endpoints
    async getSettings() {
        return this.request('/settings');
    }

    async updateExchangeSettings(exchange, apiKey, apiSecret, testnet) {
        return this.request('/settings/exchange', {
            method: 'PUT',
            body: JSON.stringify({
                exchange,
                apiKey,
                apiSecret,
                testnet
            })
        });
    }

    async updateTradingSettings(settings) {
        return this.request('/settings/trading', {
            method: 'PUT',
            body: JSON.stringify(settings)
        });
    }

    async updateModelSettings(settings) {
        return this.request('/settings/models', {
            method: 'PUT',
            body: JSON.stringify(settings)
        });
    }

    async updateDataSettings(settings) {
        return this.request('/settings/data', {
            method: 'PUT',
            body: JSON.stringify(settings)
        });
    }

    async updateNotificationSettings(settings) {
        return this.request('/settings/notifications', {
            method: 'PUT',
            body: JSON.stringify(settings)
        });
    }

    // Logs Endpoints
    async getLogs(level = 'INFO', limit = 100) {
        return this.request(`/logs?level=${level}&limit=${limit}`);
    }

    async clearLogs() {
        return this.request('/logs/clear', {
            method: 'DELETE'
        });
    }

    // System Endpoints
    async getSystemStatus() {
        return this.request('/system/status');
    }

    async getSystemHealth() {
        return this.request('/system/health');
    }
}

// Create global API instance
const api = new TradingBotAPI();

// Auto-refresh data
setInterval(async () => {
    try {
        const metrics = await api.getDashboardMetrics();
        updateDashboardMetrics(metrics);
    } catch (error) {
        console.error('Failed to refresh metrics:', error);
    }
}, 5000); // Refresh every 5 seconds

// Update dashboard metrics
function updateDashboardMetrics(metrics) {
    if (metrics.totalEquity) {
        document.querySelector('.metric-value').textContent = 
            '$' + metrics.totalEquity.toLocaleString('en-US', { maximumFractionDigits: 2 });
    }
    if (metrics.dailyPnL) {
        const pnlElement = document.querySelectorAll('.metric-value')[1];
        if (pnlElement) {
            pnlElement.textContent = '$' + metrics.dailyPnL.toLocaleString('en-US', { maximumFractionDigits: 2 });
        }
    }
}

// Export for use in other modules
window.TradingBotAPI = TradingBotAPI;
window.api = api;
