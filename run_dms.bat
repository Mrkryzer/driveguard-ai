@echo off
echo ============================================================
echo   DRIVEGUARD AI - FastAPI + React PWA Server Launcher
echo ============================================================
cd /d "%~dp0"
set YOLO_CONFIG_DIR=%cd%\.yolo
if not exist "frontend\dist\index.html" (
    echo Building React PWA frontend...
    call npm --prefix frontend run build
)
echo Starting DriveGuard AI Backend + PWA on http://localhost:8000 ...
start "" http://localhost:8000
".venv311\Scripts\python.exe" -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
pause
