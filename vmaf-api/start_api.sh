#!/bin/bash

echo "=========================================="
echo "Starting VMAF Testing API"
echo "=========================================="
echo ""

# Check if dependencies are installed
if ! python3 -c "import fastapi" 2>/dev/null; then
    echo "Installing dependencies..."
    pip3 install -r requirements.txt
fi

echo "Starting FastAPI server..."
echo ""
echo "📍 API URL: http://localhost:8000"
echo "📚 Documentation: http://localhost:8000/docs"
echo "🌐 Frontend: Open frontend_example.html in your browser"
echo ""
echo "Press Ctrl+C to stop the server"
echo "=========================================="
echo ""

python3 -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
