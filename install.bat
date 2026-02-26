@echo off
title Local Assistant - Installer
color 0B

echo ============================================================
echo         Local Assistant - First Time Setup
echo ============================================================
echo.
echo This will install everything needed to run Local Assistant.
echo.
pause

:: ── Check Python ─────────────────────────────────────────────
echo.
echo [1/4] Checking for Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo   ERROR: Python is not installed or not on PATH.
    echo   Please install Python 3.10+ from https://www.python.org/downloads/
    echo   Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)
python --version
echo   OK

:: ── Install Python dependencies ──────────────────────────────
echo.
echo [2/4] Installing Python dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo   WARNING: Some packages may have failed. Trying with --user flag...
    pip install --user -r requirements.txt
)
echo   OK

:: ── Check Ollama ─────────────────────────────────────────────
echo.
echo [3/4] Checking for Ollama...
ollama --version >nul 2>&1
if %errorlevel% neq 0 (
    echo   Ollama is not installed.
    echo   Opening download page...
    start https://ollama.com/download
    echo.
    echo   Please install Ollama, then re-run this installer.
    echo.
    pause
    exit /b 1
)
echo   OK

:: ── Pull the LLM model ──────────────────────────────────────
echo.
echo [4/4] Pulling Llama 3.1 8B model (this may take a while on first run)...
ollama pull llama3.1:8b
if %errorlevel% neq 0 (
    echo   WARNING: Could not pull model. Make sure Ollama is running.
    echo   You can pull it manually later with: ollama pull llama3.1:8b
)

:: ── Done ─────────────────────────────────────────────────────
echo.
echo ============================================================
echo   Setup complete! You can now run the assistant:
echo.
echo     Double-click  run.bat
echo         or
echo     python main.py
echo.
echo   Make sure Ollama is running first (it usually starts
echo   automatically after installation).
echo ============================================================
echo.
pause
