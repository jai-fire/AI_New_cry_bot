#!/bin/bash

# AI Trading Bot - System Verification Script
# Verifies all components are properly configured and ready

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Counters
PASSED=0
FAILED=0
WARNINGS=0

# Functions
print_header() {
    echo -e "\n${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}\n"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
    ((PASSED++))
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
    ((FAILED++))
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
    ((WARNINGS++))
}

# Start verification
print_header "AI Trading Bot - System Verification"

# 1. Check Docker
print_header "1. Checking Docker Installation"
if command -v docker &> /dev/null; then
    DOCKER_VERSION=$(docker --version)
    print_success "Docker installed: $DOCKER_VERSION"
else
    print_error "Docker not installed"
fi

if command -v docker-compose &> /dev/null; then
    COMPOSE_VERSION=$(docker-compose --version)
    print_success "Docker Compose installed: $COMPOSE_VERSION"
else
    print_error "Docker Compose not installed"
fi

# 2. Check Environment File
print_header "2. Checking Environment Configuration"
if [ -f ".env" ]; then
    print_success ".env file exists"
    
    if grep -q "BINANCE_API_KEY" .env; then
        if grep -q "BINANCE_API_KEY=" .env && [ -n "$(grep 'BINANCE_API_KEY=' .env | cut -d'=' -f2)" ]; then
            print_success "BINANCE_API_KEY configured"
        else
            print_warning "BINANCE_API_KEY is empty"
        fi
    else
        print_error "BINANCE_API_KEY not found in .env"
    fi
    
    if grep -q "BINANCE_API_SECRET" .env; then
        if grep -q "BINANCE_API_SECRET=" .env && [ -n "$(grep 'BINANCE_API_SECRET=' .env | cut -d'=' -f2)" ]; then
            print_success "BINANCE_API_SECRET configured"
        else
            print_warning "BINANCE_API_SECRET is empty"
        fi
    else
        print_error "BINANCE_API_SECRET not found in .env"
    fi
    
    if grep -q "POSTGRES_PASSWORD" .env; then
        print_success "POSTGRES_PASSWORD configured"
    else
        print_warning "POSTGRES_PASSWORD not configured (using default)"
    fi
else
    print_error ".env file not found"
    print_warning "Run: cp .env.example .env"
fi

# 3. Check Required Files
print_header "3. Checking Required Files"
REQUIRED_FILES=(
    "docker-compose.yml"
    "Dockerfile"
    "requirements.txt"
    ".env.example"
    "backend/main.py"
    "backend/config_manager.py"
    "backend/web_server.py"
    "backend/shared/exchange_factory.py"
    "backend/model_service/models/attention_model.py"
    "backend/model_service/models/hybrid_model.py"
    "backend/model_service/models/advanced_ensemble.py"
    "backend/backtesting/backtest_engine.py"
    "backend/dashboard_service/main_dashboard.py"
    "backend/dashboard_service/settings_page.py"
    "db/schema.sql"
)

for file in "${REQUIRED_FILES[@]}"; do
    if [ -f "$file" ]; then
        print_success "Found: $file"
    else
        print_error "Missing: $file"
    fi
done

# 4. Check Python Dependencies
print_header "4. Checking Python Dependencies"
if [ -f "requirements.txt" ]; then
    print_success "requirements.txt found"
    
    # Check for key dependencies
    KEY_DEPS=("tensorflow" "pandas" "numpy" "streamlit" "psycopg2" "redis" "xgboost" "lightgbm")
    for dep in "${KEY_DEPS[@]}"; do
        if grep -q "$dep" requirements.txt; then
            print_success "Dependency found: $dep"
        else
            print_warning "Dependency not found: $dep"
        fi
    done
else
    print_error "requirements.txt not found"
fi

# 5. Check Docker Images
print_header "5. Checking Docker Images"
if docker image ls | grep -q "python"; then
    print_success "Python base image available"
else
    print_warning "Python base image not found (will be downloaded during build)"
fi

# 6. Check Ports
print_header "6. Checking Port Availability"
PORTS=(8501 5432 6379)
for port in "${PORTS[@]}"; do
    if ! netstat -tuln 2>/dev/null | grep -q ":$port "; then
        print_success "Port $port is available"
    else
        print_warning "Port $port is already in use"
    fi
done

# 7. Check Documentation
print_header "7. Checking Documentation"
DOCS=(
    "README.md"
    "START_HERE.md"
    "COMPLETE_STARTUP_GUIDE.md"
    "DEPLOYMENT_CHECKLIST.md"
    "ARCHITECTURE.md"
    "docs/API.md"
)

for doc in "${DOCS[@]}"; do
    if [ -f "$doc" ]; then
        print_success "Found: $doc"
    else
        print_warning "Missing: $doc"
    fi
done

# 8. Check Scripts
print_header "8. Checking Scripts"
SCRIPTS=(
    "scripts/quickstart.sh"
    "scripts/install.sh"
    "start_trading_bot.sh"
)

for script in "${SCRIPTS[@]}"; do
    if [ -f "$script" ]; then
        print_success "Found: $script"
        if [ -x "$script" ]; then
            print_success "Script is executable: $script"
        else
            print_warning "Script is not executable: $script (run: chmod +x $script)"
        fi
    else
        print_warning "Missing: $script"
    fi
done

# 9. Check Database Schema
print_header "9. Checking Database Schema"
if [ -f "db/schema.sql" ]; then
    print_success "Database schema found"
    
    SCHEMA_TABLES=("trades" "portfolio_history" "predictions" "market_data")
    for table in "${SCHEMA_TABLES[@]}"; do
        if grep -q "CREATE TABLE.*$table" db/schema.sql; then
            print_success "Table schema found: $table"
        else
            print_warning "Table schema not found: $table"
        fi
    done
else
    print_error "Database schema not found"
fi

# 10. Check Backend Structure
print_header "10. Checking Backend Structure"
BACKEND_DIRS=(
    "backend/data_service"
    "backend/model_service"
    "backend/trading_service"
    "backend/dashboard_service"
    "backend/shared"
    "backend/backtesting"
)

for dir in "${BACKEND_DIRS[@]}"; do
    if [ -d "$dir" ]; then
        print_success "Found: $dir"
    else
        print_error "Missing: $dir"
    fi
done

# 11. Check Model Files
print_header "11. Checking AI Model Files"
MODEL_FILES=(
    "backend/model_service/models/lstm_model.py"
    "backend/model_service/models/gru_model.py"
    "backend/model_service/models/transformer_model.py"
    "backend/model_service/models/attention_model.py"
    "backend/model_service/models/cnn_model.py"
    "backend/model_service/models/tree_models.py"
    "backend/model_service/models/statistical_models.py"
    "backend/model_service/models/advanced_ensemble.py"
)

for file in "${MODEL_FILES[@]}"; do
    if [ -f "$file" ]; then
        print_success "Found: $file"
    else
        print_warning "Missing: $file"
    fi
done

# 12. Summary
print_header "Verification Summary"
echo -e "${GREEN}Passed: $PASSED${NC}"
echo -e "${RED}Failed: $FAILED${NC}"
echo -e "${YELLOW}Warnings: $WARNINGS${NC}"

# Final status
if [ $FAILED -eq 0 ]; then
    echo -e "\n${GREEN}✓ System verification PASSED${NC}"
    echo -e "\n${BLUE}Next steps:${NC}"
    echo "1. Edit .env with your API keys"
    echo "2. Run: ./scripts/quickstart.sh"
    echo "3. Open: http://localhost:8501"
    exit 0
else
    echo -e "\n${RED}✗ System verification FAILED${NC}"
    echo -e "\n${BLUE}Please fix the errors above and try again.${NC}"
    exit 1
fi
