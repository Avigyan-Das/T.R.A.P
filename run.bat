@echo off
title TRAP Protocol - QKD Manifold Healer
setlocal

echo ============================================================
echo   TRAP Protocol: QKD Manifold Healer - System Startup
echo ============================================================
echo.

:: 1. Run the Python Backend Simulation
echo [1/3] Running Python Backend Pipeline...
echo      (Training Neural Healer and generating results_real.txt)
python main_pipeline.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [!] Python script failed. Please check if you have numpy and torch installed.
    pause
    exit /b %ERRORLEVEL%
)

:: 2. Start Local Dashboard Server (Background)
echo.
echo [2/3] Starting Local Dashboard Server on port 8000...
start /b python -m http.server 8000 --directory dashboard > nul 2>&1

:: 3. Launch Dashboard in Chrome
echo [3/3] Launching Dashboard in Chrome...
timeout /t 2 /nobreak > nul
start chrome "http://localhost:8000/index.html"

echo.
echo ============================================================
echo   System is now LIVE at http://localhost:8000
echo   You can close this window to stop the server.
echo ============================================================
echo.

:: Keep window open to maintain the server
pause
