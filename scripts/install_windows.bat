@echo off
REM =============================================================================
REM Stock AI Trading Tool - Windows Installation Script
REM =============================================================================
REM This script sets up the Stock AI Trading Tool on Windows 11
REM 
REM Prerequisites:
REM   - Python 3.8+ (https://www.python.org/downloads/)
REM   - Git (optional, for cloning)
REM   - Docker Desktop (optional, for containerized setup)
REM
REM Usage:
REM   1. Open Command Prompt as Administrator
REM   2. Navigate to project directory
REM   3. Run: install_windows.bat
REM =============================================================================

echo ========================================
echo Stock AI Trading Tool - Windows Setup
echo ========================================
echo.

REM Check Python installation
echo Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)
python --version
echo [OK] Python found
echo.

REM Check pip
echo Checking pip...
pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] pip is not installed
    pause
    exit /b 1
)
echo [OK] pip found
echo.

REM Create virtual environment
echo Creating virtual environment...
if exist "venv" (
    echo Virtual environment already exists
) else (
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
)
echo [OK] Virtual environment ready
echo.

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo [ERROR] Failed to activate virtual environment
    pause
    exit /b 1
)
echo [OK] Virtual environment activated
echo.

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip
echo.

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)
echo [OK] Dependencies installed
echo.

REM Create data directories
echo Creating data directories...
if not exist "stock_ai\data" mkdir stock_ai\data
if not exist "stock_ai\models" mkdir stock_ai\models
if not exist "stock_ai\data\csv_backup" mkdir stock_ai\data\csv_backup
if not exist "logs" mkdir logs
echo [OK] Directories created
echo.

REM Create .env file from template
if not exist ".env" (
    echo Creating .env file from template...
    copy .env.example .env
    echo [OK] .env file created - please edit with your credentials
) else (
    echo [OK] .env file already exists
)
echo.

REM Instructions for Ollama
echo ========================================
echo OLLAMA INSTALLATION (Required for LLM)
echo ========================================
echo.
echo 1. Download Ollama from: https://ollama.com/download/windows
echo 2. Install Ollama
echo 3. Open a new terminal and run: ollama pull llama3
echo 4. Keep Ollama running in background
echo.

REM Test run
echo ========================================
echo TESTING INSTALLATION
echo ========================================
echo.
echo Running test import...
python -c "from stock_ai.config import CONFIG; print('Import test: OK')"
if %errorlevel% neq 0 (
    echo [ERROR] Test failed
    pause
    exit /b 1
)
echo.

echo ========================================
echo INSTALLATION COMPLETE!
echo ========================================
echo.
echo To run the tool:
echo   1. Open Command Prompt
echo   2. Navigate to: %cd%
echo   3. Activate: venv\Scripts\activate
echo   4. Run: python main.py --once
echo.
echo For continuous monitoring:
echo   python main.py
echo.
echo For Task Scheduler setup, run:
echo   setup_task_scheduler.bat
echo.
pause
