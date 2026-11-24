@echo off
title DriveGuard AI - Vehicle Safety Platform
echo ========================================================
echo   DRIVEGUARD AI - EMBERS'26 VEHICLE SAFETY PLATFORM
echo ========================================================
echo.
cd /d "%~dp0"

REM Verify Python 3.11 virtual environment
if not exist ".venv311\Scripts\activate.bat" (
    echo [ERROR] Virtual environment .venv311 was not found in this folder.
    echo Please ensure .venv311 is installed.
    pause
    exit /b 1
)

REM Activate virtual environment
call .venv311\Scripts\activate.bat

REM Isolate Ultralytics runtime config to local workspace
set YOLO_CONFIG_DIR=%CD%\.yolo

echo [INFO] Starting DriveGuard AI on http://localhost:8501 ...
echo [INFO] Local Network Access URL: http://10.165.224.122:8501
echo.

REM Automatically launch browser
start http://localhost:8501

REM Run Streamlit application
streamlit run app.py --server.port 8501 --server.headless false

pause
