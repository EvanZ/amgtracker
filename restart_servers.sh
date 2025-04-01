#!/bin/bash

echo "🔄 Restarting servers..."

# Kill any existing Python servers
echo "Stopping Python servers..."
pkill -f uvicorn

# Wait a moment to ensure the port is freed
sleep 2

# Start Python server on port 8000
echo "Starting Python server on port 8000..."
cd backend
uvicorn api.main:app --reload --port 8000 > server.log 2>&1 &
PYTHON_PID=$!

# Kill any existing Node.js servers
echo "Stopping Node.js servers..."
pkill -f vite

# Wait a moment to ensure the port is freed
sleep 2

# Start Node.js server on port 5173
echo "Starting Node.js server on port 5173..."
cd ../frontend
npm run dev -- --port 5173 > client.log 2>&1 &
NODE_PID=$!

# Wait a moment to check if servers started successfully
sleep 2

# Check if servers are running
if ps -p $PYTHON_PID > /dev/null; then
    echo "✅ Python server started successfully on port 8000"
else
    echo "❌ Failed to start Python server"
    exit 1
fi

if ps -p $NODE_PID > /dev/null; then
    echo "✅ Node.js server started successfully on port 5173"
else
    echo "❌ Failed to start Node.js server"
    exit 1
fi

echo "✨ All servers restarted successfully!" 