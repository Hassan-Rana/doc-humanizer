@echo off
title Doc Humanizer
cd /d "%~dp0"
echo ============================================
echo   Doc Humanizer - installing / starting
echo ============================================
where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo Python was not found. Install Python 3.10 or newer from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during installation. Then run this file again.
  pause
  exit /b 1
)
echo Installing the required packages (first run only takes a minute)...
python -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo Package installation failed. Check your internet connection and try again.
  pause
  exit /b 1
)
where ollama >nul 2>nul
if errorlevel 1 (
  echo.
  echo NOTE: Ollama is not installed, so the local AI model is not available yet.
  echo       You can still use "Rules only" in the app, or install Ollama from https://ollama.com
  echo       and then run:  ollama pull llama3.1:8b
  echo.
) else (
  echo Checking the local model llama3.1:8b ^(downloads about 5 GB the first time^)...
  ollama pull llama3.1:8b
)
echo.
echo Starting the app in your browser...
python -m streamlit run app.py
pause
