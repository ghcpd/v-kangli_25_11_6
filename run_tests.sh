#!/bin/bash
# Test Runner Script for Task Loop

set -e

echo "=== Task Loop Test Suite ==="

# Activate virtual environment if it exists
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
elif [ -f "venv/Scripts/activate" ]; then
    source venv/Scripts/activate
fi

# Check if pytest is installed
if ! command -v pytest &> /dev/null; then
    echo "Installing pytest..."
    pip install pytest pytest-cov
fi

# Run tests with coverage
echo ""
echo "Running tests with coverage..."
pytest tests/ -v --cov=app --cov-report=html --cov-report=term

echo ""
echo "=== Test Run Complete ==="
echo "Coverage report generated in: htmlcov/index.html"
