#!/bin/bash
# Task Loop Setup Script

set -e

echo "=== Task Loop Setup ==="

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $python_version"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
else
    echo "Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate || . venv/Scripts/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Create data directory
mkdir -p data

# Initialize database
echo "Initializing database..."
python3 -c "
from app import create_app, db
from config.config import DevelopmentConfig
app = create_app(DevelopmentConfig.__dict__)
with app.app_context():
    db.create_all()
    print('Database initialized successfully!')
"

echo ""
echo "=== Setup Complete ==="
echo "To start the application:"
echo "  1. Activate virtual environment: source venv/bin/activate"
echo "  2. Run: python run.py"
echo "  3. Visit: http://localhost:5000"
