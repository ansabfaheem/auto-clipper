@echo off
title AutoClip V3 Pro - Local AI Clipper
echo ===================================================
echo           AutoClip V3 Pro - Local Server
echo   AI Short-Form Factory for TikTok, Reels and Shorts
echo ===================================================
echo.

cd /d "%~dp0"

echo [1/3] Verifying Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python was not found on your system.
    echo Please install Python 3.10+ from https://www.python.org and check "Add Python to PATH".
    pause
    exit /b
)

echo [2/3] Checking port 8000 availability...
netstat -ano | findstr :8000 | findstr LISTENING >nul 2>&1
if %errorlevel% equ 0 (
    echo Port 8000 is currently occupied. Freeing port 8000...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
        taskkill /F /PID %%a >nul 2>&1
    )
    timeout /t 1 /nobreak >nul
)

echo [3/3] Starting AutoClip V3 server...
echo Server running at: http://127.0.0.1:8000
echo Opening web interface in your default browser...

start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8000"

python -m uvicorn app:app --host 127.0.0.1 --port 8000

pause
