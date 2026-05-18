@echo off
REM OTA Power Gym - Production Setup
REM Run this once to set up the application

setlocal enabledelayedexpansion

REM Get the directory where this script is located
set SCRIPT_DIR=%~dp0
set PROJECT_DIR=%SCRIPT_DIR%..

echo.
echo ========================================
echo OTA Power Gym - Production Setup
echo ========================================
echo.

REM Check Python installation
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.9+ from python.org
    pause
    exit /b 1
)

echo ✓ Python found
echo.

REM Create virtual environment if it doesn't exist
if not exist "%PROJECT_DIR%\venv" (
    echo Creating Virtual Environment...
    cd /d "%PROJECT_DIR%"
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
    echo ✓ Virtual Environment created
    echo.
)

REM Activate virtual environment
echo Activating Virtual Environment...
call "%PROJECT_DIR%\venv\Scripts\activate.bat"
echo ✓ Virtual Environment activated
echo.

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip --quiet
echo ✓ pip upgraded
echo.

REM Install dependencies
echo Installing Dependencies (this may take 2-3 minutes)...
cd /d "%PROJECT_DIR%"
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo ✓ Dependencies installed
echo.

REM Initialize database
echo Initializing Database...
python manage.py migrate --noinput
if errorlevel 1 (
    echo WARNING: Database migration had issues, continuing...
)
python manage.py seed_plans
if errorlevel 1 (
    echo WARNING: Seed data had issues, continuing...
)
echo ✓ Database initialized
echo.

REM Collect static files
echo Collecting Static Files...
python manage.py collectstatic --noinput --clear
if errorlevel 1 (
    echo WARNING: Static file collection had issues, continuing...
)
echo ✓ Static files collected
echo.

echo ========================================
echo ✓ Setup Complete!
echo ========================================
echo.
echo You can now:
echo  - Double-click RUN_PRODUCTION.bat to start
echo  - Or run "python launcher/production_launcher.py"
echo.
pause
