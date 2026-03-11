// Chart.js Configuration and Initialization

// Chart defaults
Chart.defaults.font.family = "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif";
Chart.defaults.color = '#666666';

// Equity Chart
const equityCtx = document.getElementById('equityChart');
if (equityCtx) {
    const dates = generateDates(100);
    const equityData = generateEquityData(100);
    
    new Chart(equityCtx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [{
                label: 'Equity',
                data: equityData,
                borderColor: '#1f77b4',
                backgroundColor: 'rgba(31, 119, 180, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointRadius: 0,
                pointHoverRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: false,
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

// Returns Chart
const returnsCtx = document.getElementById('returnsChart');
if (returnsCtx) {
    const dates = generateDates(30);
    const returnsData = generateReturnsData(30);
    const colors = returnsData.map(r => r > 0 ? '#2ca02c' : '#d62728');
    
    new Chart(returnsCtx, {
        type: 'bar',
        data: {
            labels: dates,
            datasets: [{
                label: 'Daily Return',
                data: returnsData,
                backgroundColor: colors,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

// Price Chart
const priceCtx = document.getElementById('priceChart');
if (priceCtx) {
    const dates = generateDates(100);
    const priceData = generatePriceData(100);
    
    new Chart(priceCtx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [{
                label: 'Price',
                data: priceData,
                borderColor: '#1f77b4',
                backgroundColor: 'rgba(31, 119, 180, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointRadius: 0,
                pointHoverRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: false,
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

// Backtest Chart
const backtestCtx = document.getElementById('backtestChart');
if (backtestCtx) {
    const dates = generateDates(100);
    const backtestData = generateBacktestData(100);
    
    new Chart(backtestCtx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [{
                label: 'Equity',
                data: backtestData,
                borderColor: '#2ca02c',
                backgroundColor: 'rgba(44, 160, 44, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointRadius: 0,
                pointHoverRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: false,
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

// Helper Functions
function generateDates(count) {
    const dates = [];
    const now = new Date();
    for (let i = count - 1; i >= 0; i--) {
        const date = new Date(now);
        date.setDate(date.getDate() - i);
        dates.push(date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }));
    }
    return dates;
}

function generateEquityData(count) {
    const data = [];
    let value = 10000;
    for (let i = 0; i < count; i++) {
        value += (Math.random() - 0.48) * 200;
        data.push(Math.round(value * 100) / 100);
    }
    return data;
}

function generateReturnsData(count) {
    const data = [];
    for (let i = 0; i < count; i++) {
        data.push((Math.random() - 0.5) * 0.04);
    }
    return data;
}

function generatePriceData(count) {
    const data = [];
    let value = 43000;
    for (let i = 0; i < count; i++) {
        value += (Math.random() - 0.5) * 100;
        data.push(Math.round(value * 100) / 100);
    }
    return data;
}

function generateBacktestData(count) {
    const data = [];
    let value = 10000;
    for (let i = 0; i < count; i++) {
        value += (Math.random() - 0.45) * 150;
        data.push(Math.round(value * 100) / 100);
    }
    return data;
}
