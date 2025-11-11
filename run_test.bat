@echo off
REM Task Loop Test Runner Script for Windows

echo Running Task Loop Tests...
echo ==========================
echo.

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

REM Run Python tests
echo Running Python unit tests...
python -m pytest tests\ -v --tb=short

REM Check if tests passed
if errorlevel 1 (
    echo.
    echo Some tests failed!
    exit /b 1
) else (
    echo.
    echo All tests passed!
)

echo.
echo Test run complete!
pause

