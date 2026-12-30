@echo off
rem Launch the Daily Journal using the project's virtual environment.
rem Double-click this file, or run it from a terminal.
cd /d "%~dp0"
set "PY=%~dp0..\venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Could not find the virtual environment at "%PY%".
  echo Create it from the Uni-project folder with:  python -m venv venv  ^&^&  venv\Scripts\pip install flask
  pause
  exit /b 1
)
echo Starting Daily Journal...  open http://127.0.0.1:5000  in your browser.
echo Press CTRL+C in this window to stop it.
"%PY%" app.py
pause
