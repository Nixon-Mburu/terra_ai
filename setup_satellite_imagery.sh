#!/bin/bash

# Reality Composer - Satellite Imagery Setup & Test Script
# This script sets up and tests the satellite imagery functionality

set -e

echo "🚀 Reality Composer - Satellite Imagery Setup"
echo "=============================================="
echo ""

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Change to backend directory
cd "$(dirname "$0")/backend"

echo "📦 Step 1: Checking Python environment..."
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}✗ Python 3 is not installed${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Python 3 found${NC}"

echo ""
echo "📦 Step 2: Installing Python dependencies..."
if [ ! -d "model" ]; then
    python3 -m venv model
    echo -e "${GREEN}✓ Virtual environment created${NC}"
fi

source model/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo -e "${GREEN}✓ Python dependencies installed${NC}"

echo ""
echo "🔑 Step 3: Verifying GEE credentials..."
if [ ! -f "gee-credentials.json" ]; then
    echo -e "${RED}✗ gee-credentials.json not found${NC}"
    exit 1
fi
echo -e "${GREEN}✓ GEE credentials file found${NC}"

echo ""
echo "🔑 Step 4: Verifying .env configuration..."
if [ ! -f ".env" ]; then
    echo -e "${RED}✗ .env file not found${NC}"
    exit 1
fi
echo -e "${GREEN}✓ .env file found${NC}"

echo ""
echo "🧪 Step 5: Testing Earth Engine initialization..."
python3 << EOF
import sys
import os

# Test EE initialization
try:
    from earth.satellite_imagery import _initialize_ee
    _initialize_ee()
    print("${GREEN}✓ Earth Engine initialized successfully${NC}")
except Exception as e:
    print(f"${RED}✗ Earth Engine initialization failed: {e}${NC}")
    sys.exit(1)

# Test satellite imagery function
try:
    from earth.satellite_imagery import get_imagery
    result = get_imagery(lat=-1.2921, lon=36.8219, zoom=13)
    if result.get('success'):
        print("${GREEN}✓ Satellite imagery API test passed${NC}")
        print(f"  Tile URL: {result['tile_url'][:80]}...")
    else:
        print(f"${RED}✗ Satellite imagery API test failed: {result.get('error')}${NC}")
        sys.exit(1)
except Exception as e:
    print(f"${RED}✗ Satellite imagery test failed: {e}${NC}")
    sys.exit(1)
EOF

echo ""
echo "🌐 Step 6: Starting backend server..."
echo -e "${YELLOW}Note: Server will start in background mode${NC}"
echo -e "${YELLOW}Use 'pkill -f app.py' to stop the server${NC}"
echo ""

# Check if server is already running
if lsof -Pi :5000 -sTCP:LISTEN -t >/dev/null ; then
    echo -e "${YELLOW}⚠️  Port 5000 is already in use${NC}"
    echo "   You may need to stop the existing server first"
    echo "   Run: pkill -f app.py"
else
    echo "Starting Flask backend on http://localhost:5000..."
    python3 app.py &
    SERVER_PID=$!
    echo -e "${GREEN}✓ Backend server started (PID: $SERVER_PID)${NC}"
    
    # Wait for server to be ready
    sleep 3
    
    # Test the satellite imagery endpoint
    echo ""
    echo "🧪 Step 7: Testing satellite imagery endpoint..."
    RESPONSE=$(curl -s "http://localhost:5000/api/satellite-imagery?lat=-1.2921&lon=36.8219&zoom=13")
    
    if echo "$RESPONSE" | grep -q '"success": true'; then
        echo -e "${GREEN}✓ Satellite imagery endpoint test passed${NC}"
        echo "   Sample response:"
        echo "$RESPONSE" | python3 -m json.tool | head -20
    else
        echo -e "${RED}✗ Satellite imagery endpoint test failed${NC}"
        echo "   Response: $RESPONSE"
    fi
fi

echo ""
echo "=============================================="
echo -e "${GREEN}🎉 Setup Complete!${NC}"
echo ""
echo "Next steps:"
echo "1. Open a new terminal and navigate to the frontend directory"
echo "2. Run: npm install"
echo "3. Run: npm run dev"
echo "4. Open http://localhost:5173 in your browser"
echo "5. Enter a location and click 'Generate Infrastructure'"
echo ""
echo "Backend API: http://localhost:5000"
echo "Frontend Dev: http://localhost:5173"
echo ""
echo "To stop the backend server:"
echo "  pkill -f app.py"
echo ""
