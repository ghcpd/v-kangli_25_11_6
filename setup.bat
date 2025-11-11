@echo off
REM Task Loop Setup Script for Windows

echo Setting up Task Loop...

REM Check Python version
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is required but not installed. Aborting.
    exit /b 1
)

REM Create virtual environment
echo Creating virtual environment...
python -m venv venv

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Create data directories
echo Creating data directories...
if not exist "data" mkdir data
if not exist "data\documents" mkdir data\documents

echo.
echo Setup complete!
echo.
echo To start the application:
echo   venv\Scripts\activate
echo   python app.py
echo.
echo Or use Docker:
echo   docker build -t task-loop .
echo   docker run -p 5000:5000 task-loop

pause

