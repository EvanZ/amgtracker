#!/bin/bash

set -euo pipefail

echo "Stopping servers..."

# Kill any existing Python servers
echo "Stopping Python server..."
pkill -f "uvicorn .*api.main:app" || true

# Kill any existing Node.js servers
echo "Stopping Node.js server..."
pkill -f "vite" || true

echo "Done."
