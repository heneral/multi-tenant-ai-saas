#!/bin/bash

echo "🚀 Setting up Multi-Tenant AI SaaS Frontend..."
echo ""

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 18+ first."
    exit 1
fi

echo "✓ Node.js version: $(node --version)"
echo ""

# Navigate to frontend directory
cd "$(dirname "$0")/frontend" || exit

# Create .env.local if it doesn't exist
if [ ! -f .env.local ]; then
    echo "📝 Creating .env.local file..."
    cp .env.local.example .env.local
    echo "✓ Created .env.local"
else
    echo "✓ .env.local already exists"
fi
echo ""

# Install dependencies
echo "📦 Installing dependencies..."
npm install

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Frontend setup complete!"
    echo ""
    echo "Next steps:"
    echo "1. Make sure backend is running on http://localhost:8000"
    echo "2. Run: cd frontend && npm run dev"
    echo "3. Open http://localhost:3000 in your browser"
    echo ""
else
    echo ""
    echo "❌ Installation failed. Please check the errors above."
    exit 1
fi
