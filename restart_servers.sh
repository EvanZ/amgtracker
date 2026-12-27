#!/bin/bash

set -euo pipefail

echo "🔄 Restarting servers..."

# Helper to stop processes bound to a specific port
kill_port() {
  local port=$1
  local pids
  pids=$(lsof -ti tcp:"$port" -sTCP:LISTEN 2>/dev/null || true)

  if [[ -n "$pids" ]]; then
    echo "Stopping processes on port $port (PIDs: $pids)..."
    kill $pids 2>/dev/null || true
  else
    echo "No processes found on port $port."
  fi
}

# A live reloader process does not guarantee that the application is ready.
wait_for_server() {
  local name=$1 url=$2 pid=$3 log=$4
  local attempt
  for ((attempt = 0; attempt < 30; attempt++)); do
    if ! kill -0 "$pid" 2>/dev/null; then
      break
    fi
    if curl --noproxy '*' --fail --silent --output /dev/null --max-time 1 "$url"; then
      echo "✅ $name is ready at $url"
      return 0
    fi
    sleep 1
  done
  echo "❌ $name did not become ready at $url"
  echo "Last 50 lines of $log:"
  tail -n 50 "$log" || true
  return 1
}

# Resolve project directories
PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"
BACKEND_LOG="$BACKEND_DIR/server.log"
FRONTEND_LOG="$FRONTEND_DIR/client.log"

# Choose Python from venv if available
if [[ -x "$PROJECT_ROOT/venv/bin/python" ]]; then
  PYTHON_BIN="$PROJECT_ROOT/venv/bin/python"
else
  PYTHON_BIN="python3"
fi

# Kill any existing Python servers
echo "Stopping Python server on port 8080..."
kill_port 8080

# Wait a moment to ensure the port is freed
sleep 2

# Start Python server on port 8080 using module execution to avoid PATH issues
echo "Starting Python server on port 8080..."
cd "$BACKEND_DIR"
nohup "$PYTHON_BIN" -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8080 > "$BACKEND_LOG" 2>&1 < /dev/null &
PYTHON_PID=$!

# Kill any existing Node.js servers
echo "Stopping Node.js server on port 5173..."
kill_port 5173

# Wait a moment to ensure the port is freed
sleep 2

# Start Node.js server on port 5173
echo "Starting Node.js server on port 5173..."
cd "$FRONTEND_DIR"
nohup npm run dev -- --host 127.0.0.1 --port 5173 --strictPort > "$FRONTEND_LOG" 2>&1 < /dev/null &
NODE_PID=$!

wait_for_server "Python server" "http://127.0.0.1:8080/" "$PYTHON_PID" "$BACKEND_LOG"
wait_for_server "Frontend" "http://127.0.0.1:5173/" "$NODE_PID" "$FRONTEND_LOG"

echo "✨ All servers restarted successfully!"
echo "Open http://127.0.0.1:5173/ in your browser."
