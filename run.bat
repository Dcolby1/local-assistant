@echo off
title Local Assistant
echo Starting Local Assistant...
echo.

:: Check if the exe exists in this folder
if exist "LocalAssistant.exe" (
    start "" "LocalAssistant.exe"
    exit /b 0
)

:: Otherwise run from Python
python main.py
