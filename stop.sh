#!/bin/bash

echo "🛑 Stopping Multi-Tenant AI SaaS Application..."
echo ""

# Check if PIDs file exists
if [ -f ".pids" ]; then
    while read pid; do
        if ps -p $pid > /dev/null; then
            echo "Stopping process $pid..."
            kill $pid 2>/dev/null
        fi
    done < .pids
    rm .pids
    echo "✅ All services stopped!"
else
    echo "No running services found (no .pids file)"
    echo ""
    echo "Attempting to stop any Python/Node processes..."
    pkill -f "uvicorn main:app" 2>/dev/null
    pkill -f "next dev" 2>/dev/null
    echo "✅ Done!"
fi

echo ""
