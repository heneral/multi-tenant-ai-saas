#!/bin/bash

echo "🚀 Starting Multi-Tenant AI SaaS Application"
echo "============================================="
echo ""

# Check if we're in the right directory
if [ ! -f "main.py" ]; then
    echo "❌ Error: Please run this script from the project root directory"
    exit 1
fi

# Check for backend dependencies
if [ ! -d "venv" ]; then
    echo "⚠️  Virtual environment not found. Creating one..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# Check for .env file
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found. Copying from .env.example..."
    cp .env.example .env
    echo "📝 Please edit .env and add your API keys!"
    echo ""
fi

# Check for frontend dependencies
if [ ! -d "frontend/node_modules" ]; then
    echo "⚠️  Frontend dependencies not installed."
    echo "Installing now..."
    cd frontend && npm install && cd ..
fi

echo "✅ All checks passed!"
echo ""
echo "Starting services..."
echo ""

# Start backend in background
echo "🔧 Starting Backend (http://localhost:8000)..."
uvicorn main:app --reload > backend.log 2>&1 &
BACKEND_PID=$!
echo "Backend PID: $BACKEND_PID"

# Wait a bit for backend to start
sleep 3

# Start frontend in background
echo "🎨 Starting Frontend (http://localhost:3000)..."
cd frontend
npm run dev > ../frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..
echo "Frontend PID: $FRONTEND_PID"

echo ""
echo "✅ Services started!"
echo ""
echo "📊 Access the application:"
echo "   • Frontend:  http://localhost:3000"
echo "   • Backend:   http://localhost:8000"
echo "   • API Docs:  http://localhost:8000/docs"
echo ""
echo "📝 Logs:"
echo "   • Backend:   tail -f backend.log"
echo "   • Frontend:  tail -f frontend.log"
echo ""
echo "🛑 To stop services:"
echo "   kill $BACKEND_PID $FRONTEND_PID"
echo ""
echo "💡 Tip: Open http://localhost:3000 in your browser to get started!"
echo ""

# Save PIDs to file for easy stopping
echo "$BACKEND_PID" > .pids
echo "$FRONTEND_PID" >> .pids
