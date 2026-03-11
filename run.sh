#!/bin/bash

# AI Trading Bot - Run Script
# This script starts the Streamlit dashboard

echo "🤖 AI Trading Bot - Starting Dashboard"
echo "======================================"
echo ""

# Check if streamlit is installed
if ! command -v streamlit &> /dev/null; then
    echo "❌ Streamlit is not installed"
    echo "Install with: pip install streamlit"
    exit 1
fi

echo "✅ Starting Streamlit dashboard..."
echo ""
echo "📊 Dashboard will open at: http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop"
echo ""

streamlit run app.py --server.port=8501 --server.address=0.0.0.0
