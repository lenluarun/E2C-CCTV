#!/bin/bash

echo "Starting IBVAP System..."

# Check Python version
python3 --version > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "Python 3 is required but not found."
    exit 1
fi

echo "Setting up backend..."
cd backend

# Create venv if it doesn't exist
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi

# Activate venv and install requirements
source venv/bin/activate
pip install -r requirements.txt

# Start backend in the background
echo "Starting FastAPI backend on port 8000..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

echo "Setting up frontend..."
cd ../frontend

# Install node modules if missing
if [ ! -d "node_modules" ]; then
    npm install
fi

# Start frontend in the background
echo "Starting React frontend on port 5173..."
npm run dev &
FRONTEND_PID=$!

echo ""
echo "====================================================="
echo "IBVAP System is running!"
echo "Backend API: http://localhost:8000"
echo "Frontend UI: http://localhost:5173"
echo "Press Ctrl+C to stop all services."
echo "====================================================="

# Trap Ctrl+C and kill background processes
trap "echo 'Stopping services...'; kill $BACKEND_PID $FRONTEND_PID; exit" SIGINT SIGTERM

# Wait for background processes
wait
