@echo off
title SentinelAI - Starting...
cd /d "%~dp0"

echo ============================================
echo   SentinelAI - Autonomous Cybersecurity AI
echo ============================================
echo.

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo Python was not found on this computer.
    echo.
    echo Please install Python first from https://python.org/downloads
    echo During install, make sure to check "Add Python to PATH".
    echo.
    pause
    exit /b 1
)

echo Installing required packages the first time you run this...
echo (this may take a minute or two)
python -m pip install -r requirements.txt --quiet --disable-pip-version-check
echo.

echo Starting SentinelAI...
echo A browser window will open automatically.
echo To stop SentinelAI, close this window.
echo.

start "" http://127.0.0.1:5000
python webapp.py

pause
