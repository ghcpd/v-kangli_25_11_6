@echo off
REM Test Runner Script for Task Loop (Windows)

echo === Task Loop Test Suite ===

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

REM Check if pytest is installed
pytest --version >nul 2>&1
if errorlevel 1 (
    echo Installing pytest...
    pip install pytest pytest-cov
)

REM Run tests with coverage
echo.
echo Running tests with coverage...
pytest tests/ -v --cov=app --cov-report=html --cov-report=term

echo.
echo === Test Run Complete ===
echo Coverage report generated in: htmlcov\index.html
pause
