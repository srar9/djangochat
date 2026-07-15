#!/bin/bash
# Start the Django chat server using Daphne (ASGI for WebSocket support)
# This script is invoked with proper detachment to keep the server alive.

cd /home/z/my-project/chatapp

# Kill any existing daphne processes
pkill -f daphne 2>/dev/null
sleep 1

# Start daphne as a truly detached daemon
exec /home/z/.venv/bin/daphne -b 0.0.0.0 -p 8000 chatapp.asgi:application
