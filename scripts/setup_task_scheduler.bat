@echo off
REM =============================================================================
REM Stock AI Trading Tool - Windows Task Scheduler Setup
REM =============================================================================
REM Creates a scheduled task to run Stock AI Trading Tool automatically
REM 
REM Run as Administrator
REM =============================================================================

echo ========================================
echo Stock AI - Task Scheduler Setup
echo ========================================
echo.

REM Get current directory
set SCRIPT_DIR=%~dp0
set PROJECT_DIR=%SCRIPT_DIR%..

REM Check for admin rights
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Please run this script as Administrator
    echo Right-click and select "Run as administrator"
    pause
    exit /b 1
)

echo Creating scheduled task...
echo.

REM Create the scheduled task
REM Runs at system startup and every 5 minutes during market hours
schtasks /create /tn "StockAI-Trading" ^
    /tr "\"%PROJECT_DIR%\venv\Scripts\python.exe\" \"%PROJECT_DIR%\main.py\"" ^
    /sc daily ^
    /st 09:10 ^
    /ri 5 ^
    /du 06:30 ^
    /f

if %errorlevel% neq 0 (
    echo [ERROR] Failed to create scheduled task
    pause
    exit /b 1
)

echo.
echo [OK] Scheduled task created successfully!
echo.
echo Task Details:
echo   Name: StockAI-Trading
echo   Schedule: Daily at 09:10 AM
echo   Repeat: Every 5 minutes for 6.5 hours (until 3:40 PM)
echo.
echo To manage the task:
echo   - Open Task Scheduler (taskschd.msc)
echo   - Find "StockAI-Trading" under Task Scheduler Library
echo.
echo To run manually:
echo   schtasks /run /tn "StockAI-Trading"
echo.
echo To delete:
echo   schtasks /delete /tn "StockAI-Trading" /f
echo.

pause
