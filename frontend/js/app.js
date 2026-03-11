// Main Application JavaScript

// Page Navigation
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', (e) => {
        e.preventDefault();
        
        // Remove active class from all items
        document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
        item.classList.add('active');
        
        // Get page name
        const pageName = item.getAttribute('data-page');
        
        // Update page title
        document.getElementById('page-title').textContent = 
            pageName.charAt(0).toUpperCase() + pageName.slice(1);
        
        // Hide all pages
        document.querySelectorAll('.page').forEach(page => page.classList.remove('active'));
        
        // Show selected page
        document.getElementById(pageName).classList.add('active');
    });
});

// Settings Tabs
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        const tabName = btn.getAttribute('data-tab');
        
        // Remove active class from all tabs
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        
        // Add active class to clicked tab
        btn.classList.add('active');
        document.getElementById(tabName + '-tab').classList.add('active');
    });
});

// Trade Form
const tradeForm = document.getElementById('tradeForm');
if (tradeForm) {
    const orderTypeSelect = document.getElementById('orderType');
    const priceGroup = document.getElementById('priceGroup');
    
    orderTypeSelect.addEventListener('change', () => {
        if (orderTypeSelect.value === 'Limit') {
            priceGroup.style.display = 'block';
        } else {
            priceGroup.style.display = 'none';
        }
    });
    
    tradeForm.addEventListener('submit', (e) => {
        e.preventDefault();
        
        const symbol = document.getElementById('tradeSymbol').value;
        const side = document.querySelector('input[name="side"]:checked').value;
        const quantity = document.getElementById('quantity').value;
        const orderType = document.getElementById('orderType').value;
        
        console.log('Trade Order:', { symbol, side, quantity, orderType });
        alert(`Order placed: ${side} ${quantity} ${symbol}`);
        
        // Reset form
        tradeForm.reset();
    });
}

// Risk Slider
const riskSlider = document.querySelector('input[type="range"]');
if (riskSlider) {
    riskSlider.addEventListener('input', (e) => {
        document.getElementById('riskValue').textContent = e.target.value + '%';
    });
}

// Backtest Button
const backtestBtn = document.querySelector('.backtest-controls .btn-primary');
if (backtestBtn) {
    backtestBtn.addEventListener('click', () => {
        const symbol = document.getElementById('backtestSymbol').value;
        const startDate = document.getElementById('startDate').value;
        const endDate = document.getElementById('endDate').value;
        const interval = document.getElementById('backtestInterval').value;
        
        console.log('Running backtest:', { symbol, startDate, endDate, interval });
        alert('Backtesting in progress...');
    });
}

// Analyze Button
const analyzeBtn = document.querySelector('.analysis-controls .btn-secondary');
if (analyzeBtn) {
    analyzeBtn.addEventListener('click', () => {
        const symbol = document.getElementById('analysisSymbol').value;
        const interval = document.getElementById('analysisInterval').value;
        
        console.log('Analyzing:', { symbol, interval });
        alert('Analysis in progress...');
    });
}

// Settings Form Submissions
document.querySelectorAll('.settings-form').forEach(form => {
    form.addEventListener('submit', (e) => {
        e.preventDefault();
        alert('Settings saved successfully!');
    });
});

// Clear Logs Button
const clearLogsBtn = document.querySelector('.logs-controls .btn-secondary');
if (clearLogsBtn) {
    clearLogsBtn.addEventListener('click', () => {
        if (confirm('Are you sure you want to clear all logs?')) {
            document.getElementById('logsBody').innerHTML = '';
            alert('Logs cleared!');
        }
    });
}

// Log Level Filter
const logLevelSelect = document.getElementById('logLevel');
if (logLevelSelect) {
    logLevelSelect.addEventListener('change', (e) => {
        const level = e.target.value;
        console.log('Filtering logs by level:', level);
    });
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    console.log('Dashboard initialized');
});
