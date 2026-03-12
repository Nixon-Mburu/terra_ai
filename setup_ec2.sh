#!/bin/bash

# Reality Composer - One-Command EC2 Setup
# This script sets up your EC2 backend automatically

echo "🚀 Setting up Reality Composer EC2 Backend..."
echo ""

# Your EC2 credentials
EC2_KEY="/home/nixon-wainaina/Documents/EC2 instance pem/reality_composer_key.pem"
EC2_HOST="54.221.105.199"
EC2_USER="ubuntu"

# Verify key file exists
if [ ! -f "$EC2_KEY" ]; then
    echo "❌ SSH Key not found at: $EC2_KEY"
    exit 1
fi

echo "✓ SSH Key found: $EC2_KEY"
echo "✓ EC2 Host: $EC2_HOST"
echo ""

# Test SSH connection
echo "📡 Testing SSH connection..."
if ssh -i "$EC2_KEY" "$EC2_USER@$EC2_HOST" "echo 'SSH working!'" 2>/dev/null; then
    echo "✓ SSH connection successful"
else
    echo "❌ SSH connection failed"
    exit 1
fi

echo ""
echo "📋 Running EC2 setup script..."
echo ""

# Run setup on EC2
ssh -i "$EC2_KEY" "$EC2_USER@$EC2_HOST" << 'EOF'
cd ~/reality_composer/backend/server_backend
python3 setup.py
EOF

SETUP_STATUS=$?

echo ""
if [ $SETUP_STATUS -eq 0 ]; then
    echo "✅ EC2 Setup Complete!"
    echo ""
    echo "📚 Next Steps:"
    echo "1. Start Local Backend:"
    echo "   cd ~/Documents/reality_composer/backend && python app.py"
    echo ""
    echo "2. Start EC2 Backend:"
    echo "   ssh -i \"$EC2_KEY\" $EC2_USER@$EC2_HOST"
    echo "   cd ~/reality_composer/backend/server_backend && python app.py"
    echo ""
    echo "3. Start Frontend:"
    echo "   cd ~/Documents/reality_composer/frontend && npm run dev"
    echo ""
else
    echo "❌ EC2 Setup Failed"
    exit 1
fi
