#!/bin/bash

# AI Trading Bot - Start Dashboard
# Starts the HTML/CSS/JavaScript dashboard with Flask backend

echo "🤖 AI Trading Bot - Starting Dashboard"
echo "======================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed"
    exit 1
fi

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r frontend/requirements.txt

# Start Flask server
echo ""
echo "✅ Starting Flask server..."
echo ""
echo "📊 Dashboard available at: http://localhost:5000"
echo "📡 API available at: http://localhost:5000/api"
echo ""
echo "Press Ctrl+C to stop"
echo ""

cd backend
python3 web_server.py
