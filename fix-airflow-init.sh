#!/bin/bash
# Fix Airflow Init Error - Recovery Script

set -e  # Exit on error

echo "============================================"
echo "Airflow Init Error Recovery Script"
echo "============================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Step 1: Stop all services
echo -e "${YELLOW}Step 1: Stopping all services...${NC}"
docker compose down
echo -e "${GREEN}✓ Services stopped${NC}"
echo ""

# Step 2: Set environment variable
echo -e "${YELLOW}Step 2: Setting AIRFLOW_UID...${NC}"
echo "AIRFLOW_UID=$(id -u)" > .env
echo -e "${GREEN}✓ AIRFLOW_UID set to $(id -u)${NC}"
echo ""

# Step 3: Create directories
echo -e "${YELLOW}Step 3: Creating required directories...${NC}"
mkdir -p logs plugins config data
chmod 755 logs plugins config data
echo -e "${GREEN}✓ Directories created${NC}"
echo ""

# Step 4: Build custom image
echo -e "${YELLOW}Step 4: Building custom Docker image (this takes 2-3 minutes)...${NC}"
echo "This is the CRITICAL step that was likely missing!"
docker compose build
echo -e "${GREEN}✓ Custom image built successfully${NC}"
echo ""

# Step 5: Verify image
echo -e "${YELLOW}Step 5: Verifying image was created...${NC}"
if docker images | grep -q "weather-data-product-airflow"; then
    echo -e "${GREEN}✓ Image 'weather-data-product-airflow' found${NC}"
else
    echo -e "${RED}✗ Image not found! Build may have failed.${NC}"
    exit 1
fi
echo ""

# Step 6: Start PostgreSQL
echo -e "${YELLOW}Step 6: Starting PostgreSQL...${NC}"
docker compose up -d postgres
echo "Waiting for PostgreSQL to be healthy (30 seconds)..."
sleep 30
if docker compose ps postgres | grep -q "healthy"; then
    echo -e "${GREEN}✓ PostgreSQL is healthy${NC}"
else
    echo -e "${YELLOW}⚠ PostgreSQL may still be starting, continuing anyway...${NC}"
fi
echo ""

# Step 7: Run airflow-init
echo -e "${YELLOW}Step 7: Running airflow-init...${NC}"
docker compose up airflow-init
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Airflow initialization completed successfully${NC}"
else
    echo -e "${RED}✗ Airflow initialization failed${NC}"
    echo "Check logs with: docker compose logs airflow-init"
    exit 1
fi
echo ""

# Step 8: Start all services
echo -e "${YELLOW}Step 8: Starting all Airflow services...${NC}"
docker compose up -d
echo -e "${GREEN}✓ Services started${NC}"
echo ""

# Step 9: Verify
echo -e "${YELLOW}Step 9: Verifying deployment...${NC}"
echo "Waiting 30 seconds for services to start..."
sleep 30
echo ""
docker compose ps
echo ""

# Final check
echo "============================================"
echo -e "${GREEN}Recovery Complete!${NC}"
echo "============================================"
echo ""
echo "Next steps:"
echo "1. Check services are running: docker compose ps"
echo "2. Access Airflow UI: http://localhost:8080"
echo "3. Login: airflow / airflow"
echo ""
echo "If you still have issues:"
echo "- Check logs: docker compose logs -f"
echo "- See AIRFLOW_TROUBLESHOOTING.md"
echo ""
