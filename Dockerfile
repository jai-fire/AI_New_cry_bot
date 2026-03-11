FROM python:3.11-slim as base

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Upgrade pip, setuptools, and wheel first
RUN pip install --upgrade pip setuptools wheel

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create models directory
RUN mkdir -p /app/models

# ============================================
# Data Service
# ============================================
FROM base as data_service

ENV SERVICE_NAME=data_service

CMD ["python", "-m", "backend.data_service.main"]

# ============================================
# Model Service
# ============================================
FROM base as model_service

ENV SERVICE_NAME=model_service

CMD ["python", "-m", "backend.model_service.main"]

# ============================================
# Trading Service
# ============================================
FROM base as trading_service

ENV SERVICE_NAME=trading_service

CMD ["python", "-m", "backend.trading_service.main"]

# ============================================
# Dashboard
# ============================================
FROM base as dashboard

ENV SERVICE_NAME=dashboard

EXPOSE 8501

CMD ["streamlit", "run", "backend/dashboard_service/main_dashboard.py", "--server.port=8501", "--server.address=0.0.0.0"]

# ============================================
# Production (All-in-one)
# ============================================
FROM base as production

ENV SERVICE_NAME=production

EXPOSE 8501

CMD ["python", "backend/main.py"]
