#!/bin/bash

# Quick Start Script for Life Coach Pro Platform
# Run this script to set up and launch the application

echo "🏋️ Life Coach Pro Platform - Quick Start"
echo "============================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed. Please install Python 3.10+ first.${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Python found: $(python3 --version)${NC}"
echo ""

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}📦 Creating virtual environment...${NC}"
    python3 -m venv venv
    echo -e "${GREEN}✅ Virtual environment created${NC}"
else
    echo -e "${GREEN}✅ Virtual environment already exists${NC}"
fi
echo ""

# Activate virtual environment
echo -e "${YELLOW}🔧 Activating virtual environment...${NC}"
source venv/bin/activate
echo -e "${GREEN}✅ Virtual environment activated${NC}"
echo ""

# Install dependencies
echo -e "${YELLOW}📥 Installing dependencies...${NC}"
pip install -r backend/requirements.txt > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Dependencies installed successfully${NC}"
else
    echo -e "${RED}❌ Failed to install dependencies${NC}"
    exit 1
fi
echo ""

# Check if models exist
echo -e "${YELLOW}🔍 Checking for ML models...${NC}"
if [ -f "data/models/kmeans_segmentation_model.pkl" ]; then
    echo -e "${GREEN}✅ Models found${NC}"
else
    echo -e "${YELLOW}⚠️  Models not found. Please ensure all .pkl and .joblib files are in data/models/${NC}"
fi
echo ""

# Check if dataset exists
echo -e "${YELLOW}🔍 Checking for datasets...${NC}"
if [ -f "data/raw/nutrition_dataset_final_12k.csv" ]; then
    echo -e "${GREEN}✅ Dataset found${NC}"
else
    echo -e "${YELLOW}⚠️  Dataset not found. Please ensure nutrition_dataset_final_12k.csv is in data/raw/${NC}"
fi
echo ""

# Kill any process on port 5001
echo -e "${YELLOW}🧹 Cleaning up port 5001...${NC}"
lsof -ti:5001 | xargs kill -9 2>/dev/null || true
echo -e "${GREEN}✅ Port 5001 is ready${NC}"
echo ""

# Start the application
echo -e "${GREEN}🚀 Starting Life Coach Pro Platform...${NC}"
echo ""
echo "============================================"
echo "🌐 Server will be available at:"
echo "   http://127.0.0.1:5001 (local)"
echo "   http://192.168.1.8:5001 (network)"
echo ""
echo "Press CTRL+C to stop the server"
echo "============================================"
echo ""

cd backend/api
python app.py
