@echo off
title Local Assistant - Installer
echo.
echo  ============================================
echo    Local Assistant - One-Click Installer
echo  ============================================
echo.
echo  This will install everything you need:
echo    - Python (if not installed)
echo    - Ollama AI runtime (if not installed)
echo    - All required libraries
echo    - The AI language model
echo.
echo  You may be prompted to allow administrator
echo  access for installing Python and Ollama.
echo.
pause

:: Launch the PowerShell installer with elevated rights
powershell -ExecutionPolicy Bypass -File "%~dp0setup.ps1"

echo.
pause
