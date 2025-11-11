#!/bin/bash

# Task Loop Setup Script

echo "Setting up Task Loop..."

# Check Python version
python3 --version || { echo "Python 3 is required but not installed. Aborting."; exit 1; }

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Create data directories
echo "Creating data directories..."
mkdir -p data/documents

# Set permissions
chmod +x run_test.sh

echo "Setup complete!"
echo ""
echo "To start the application:"
echo "  source venv/bin/activate"
echo "  python app.py"
echo ""
echo "Or use Docker:"
echo "  docker build -t task-loop ."
echo "  docker run -p 5000:5000 task-loop"

