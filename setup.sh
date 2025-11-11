#!/bin/bash

# Hybrid Task Management System - Quick Setup Script
# This script automates the setup process

set -e  # Exit on error

echo "🎯 Task Management System - Setup Script"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if running from project root
if [ ! -d "backend_c" ] || [ ! -d "flask_app" ]; then
    echo -e "${RED}❌ Error: Please run this script from the project root directory${NC}"
    echo "Expected structure:"
    echo "  project_root/"
    echo "    ├── backend_c/"
    echo "    └── flask_app/"
    exit 1
fi

# Step 1: Check dependencies
echo -e "${BLUE}📋 Step 1: Checking dependencies...${NC}"

if ! command -v gcc &> /dev/null; then
    echo -e "${RED}❌ GCC not found. Please install: sudo apt-get install gcc${NC}"
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python3 not found. Please install Python 3.8+${NC}"
    exit 1
fi

if ! command -v pkg-config &> /dev/null || ! pkg-config --exists sqlite3; then
    echo -e "${RED}❌ SQLite3 development libraries not found${NC}"
    echo "Install with: sudo apt-get install libsqlite3-dev"
    exit 1
fi

echo -e "${GREEN}✅ All dependencies found${NC}"
echo ""

# Step 2: Compile C Backend
echo -e "${BLUE}🔨 Step 2: Compiling C backend...${NC}"

cd backend_c

if [ -f "backend.so" ]; then
    echo "⚠️  backend.so already exists. Removing old version..."
    rm backend.so
fi

# Try Makefile first
if [ -f "Makefile" ]; then
    make
else
    # Fallback to manual compilation
    echo "Makefile not found, compiling manually..."
    gcc -shared -fPIC -o backend.so backend_interface.c -lsqlite3
fi

if [ -f "backend.so" ]; then
    echo -e "${GREEN}✅ C backend compiled successfully${NC}"
    ls -lh backend.so
else
    echo -e "${RED}❌ Failed to compile C backend${NC}"
    exit 1
fi

cd ..
echo ""

# Step 3: Create Python virtual environment
echo -e "${BLUE}🐍 Step 3: Setting up Python environment...${NC}"

cd flask_app

if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo -e "${GREEN}✅ Virtual environment created${NC}"
else
    echo "⚠️  Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate

# Install requirements
echo "Installing Python dependencies..."
pip install --upgrade pip > /dev/null 2>&1
pip install -r ../requirements.txt

echo -e "${GREEN}✅ Python dependencies installed${NC}"
echo ""

# Step 4: Create directory structure
echo -e "${BLUE}📁 Step 4: Verifying directory structure...${NC}"

mkdir -p templates/admin
mkdir -p templates/faculty
mkdir -p static/js
mkdir -p static/css

echo -e "${GREEN}✅ Directory structure verified${NC}"
echo ""

# Step 5: Check if database exists
if [ -f "organization.db" ]; then
    echo -e "${BLUE}ℹ️  Database already exists at: flask_app/organization.db${NC}"
    echo "To reset, delete it manually: rm flask_app/organization.db"
else
    echo -e "${GREEN}✅ Database will be created on first run${NC}"
fi

echo ""
echo "=========================================="
echo -e "${GREEN}🎉 Setup Complete!${NC}"
echo "=========================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Start the application:"
echo -e "   ${BLUE}cd flask_app && source venv/bin/activate && python app.py${NC}"
echo ""
echo "2. Open your browser:"
echo -e "   ${BLUE}http://localhost:5000${NC}"
echo ""
echo "3. First-time setup:"
echo -e "   ${BLUE}http://localhost:5000/setup${NC}"
echo "   Create your admin account"
echo ""
echo "4. Login as admin:"
echo "   Email: admin@org.com"
echo "   Password: (the one you set)"
echo ""
echo "=========================================="
echo ""
echo "📚 Documentation:"
echo "   - README.md           : General overview"
echo "   - INTEGRATION_GUIDE.md: Detailed integration flow"
echo ""
echo "🐛 Troubleshooting:"
echo "   - Check backend.so exists: ls -la backend_c/backend.so"
echo "   - Check Python packages: pip list"
echo "   - View logs: tail -f flask_app/app.log (if logging enabled)"
echo ""
echo "🚀 Happy coding!"