@echo off
title DriveGuard AI - Mobile Safety Server
echo ========================================================
echo   DRIVEGUARD AI - MOBILE SAFETY SERVER ^& PWA
echo ========================================================
echo.
cd /d "%~dp0"

REM Verify Python 3.11 virtual environment
if not exist ".venv311\Scripts\activate.bat" (
    echo [ERROR] Virtual environment .venv311 was not found in this folder.
    pause
    exit /b 1
)

call .venv311\Scripts\activate.bat
set YOLO_CONFIG_DIR=%CD%\.yolo

echo [INFO] Starting Mobile PWA Server on http://localhost:8000/mobile/ ...
echo [INFO] Connect Android / Smartphone via Wi-Fi at:
echo        http://10.165.224.122:8000/mobile/
echo.

start http://localhost:8000/mobile/
python server.py

pause
