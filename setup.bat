@echo off
REM Task Loop Setup Script for Windows

echo === Task Loop Setup ===

REM Check Python version
python --version
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    exit /b 1
)

REM Create virtual environment
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
) else (
    echo Virtual environment already exists
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Create data directory
if not exist "data" mkdir data

REM Initialize database
echo Initializing database...
python -c "from app import create_app, db; from config.config import DevelopmentConfig; app = create_app(DevelopmentConfig.__dict__); ctx = app.app_context(); ctx.push(); db.create_all(); print('Database initialized successfully!')"

echo.
echo === Setup Complete ===
echo To start the application:
echo   1. Activate virtual environment: venv\Scripts\activate.bat
echo   2. Run: python run.py
echo   3. Visit: http://localhost:5000
pause
