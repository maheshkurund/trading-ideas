@echo off
REM =============================================================================
REM Stock AI Trading Tool - Windows Run Script
REM =============================================================================
REM Quick launcher for Stock AI Trading Tool on Windows
REM =============================================================================

set SCRIPT_DIR=%~dp0
set PROJECT_DIR=%SCRIPT_DIR%..

cd /d "%PROJECT_DIR%"

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run with arguments
if "%1"=="" (
    echo Running Stock AI Trading Tool...
    python main.py
) else (
    python main.py %*
)
