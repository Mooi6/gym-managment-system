@echo off
REM OTA Power Gym - Production Launcher
REM Double-click this file to start the application

setlocal enabledelayedexpansion

REM Get the directory where this script is located
set SCRIPT_DIR=%~dp0
set PROJECT_DIR=%SCRIPT_DIR%..

REM Check if virtual environment exists
if not exist "%PROJECT_DIR%\venv" (
    echo.
    echo ===================================
    echo ERROR: Virtual Environment Missing
    echo ===================================
    echo.
    echo Please run SETUP_PRODUCTION.bat first
    echo Or contact your system administrator
    echo.
    pause
    exit /b 1
)

REM Activate virtual environment and ensure dependencies are installed
cd /d "%PROJECT_DIR%"
call venv\Scripts\activate.bat

REM Quick check: is Waitress installed?
python -m pip show waitress >nul 2>&1
if errorlevel 1 (
    echo Installing Waitress...
    python -m pip install waitress>=2.1 whitenoise>=6.6 --quiet
)

REM Run production launcher
python launcher\production_launcher.py

REM If we reach here, app crashed
echo.
echo ===================================
echo Application Stopped
echo ===================================
echo If you see errors above, take a screenshot and contact support
pause
