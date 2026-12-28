@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  set "PY=.venv\Scripts\python.exe"
) else if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
  set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
) else (
  set "PY=python"
)
"%PY%" -c "import flask, numpy, sklearn, threadpoolctl, reportlab, docx, matplotlib, pycountry, scipy" >nul 2>&1
if errorlevel 1 (
  echo Installing CyberEmpath dependencies from requirements.txt. Internet is required.
  "%PY%" -m pip install -r requirements.txt
  if errorlevel 1 (
    echo Installation failed. Check internet access and Python installation.
    pause
    exit /b 1
  )
)
"%PY%" -B app.py
if errorlevel 1 pause
