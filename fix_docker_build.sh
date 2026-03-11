#!/bin/bash

# Fix Docker Build Issues
# This script resolves common Docker build problems

set -e

echo "🔧 Fixing Docker Build Issues..."
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}Step 1: Cleaning up old Docker images and containers${NC}"
docker-compose down -v 2>/dev/null || true
docker system prune -f 2>/dev/null || true
echo -e "${GREEN}✓ Cleanup complete${NC}"
echo ""

echo -e "${BLUE}Step 2: Rebuilding Docker images with no cache${NC}"
docker-compose build --no-cache
echo -e "${GREEN}✓ Build complete${NC}"
echo ""

echo -e "${BLUE}Step 3: Starting services${NC}"
docker-compose up -d
echo -e "${GREEN}✓ Services started${NC}"
echo ""

echo -e "${BLUE}Step 4: Verifying services${NC}"
docker-compose ps
echo ""

echo -e "${GREEN}✓ Docker build fixed successfully!${NC}"
echo ""
echo "Next steps:"
echo "1. Wait 30 seconds for services to initialize"
echo "2. Check logs: docker-compose logs -f"
echo "3. Access dashboard: http://localhost:8501"
