#!/bin/bash

# Task Loop Test Runner Script

echo "Running Task Loop Tests..."
echo "=========================="
echo ""

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run Python tests
echo "Running Python unit tests..."
python -m pytest tests/ -v --tb=short

# Check if tests passed
if [ $? -eq 0 ]; then
    echo ""
    echo "✓ All tests passed!"
else
    echo ""
    echo "✗ Some tests failed!"
    exit 1
fi

echo ""
echo "Test run complete!"

