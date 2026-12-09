@echo off
setlocal
title AgriAI launcher

REM ============================================================
REM  Starts the API and the web app, waits until both answer,
REM  then opens the browser. Keep it in the project folder,
REM  next to backend\ and frontend\, and it finds them on its own.
REM ============================================================

cd /d "%~dp0"

if not exist "backend\app\main.py" (
  echo Could not find backend\app\main.py next to this file.
  echo Keep start-agriai.bat in the project folder, next to backend and frontend.
  pause
  exit /b 1
)
if not exist "backend\.venv\Scripts\activate.bat" (
  echo Could not find backend\.venv — the Python environment is missing.
  echo Create it with:  py -3.12 -m venv .venv
  pause
  exit /b 1
)
if not exist "frontend\node_modules" (
  echo frontend\node_modules is missing. Run "npm install" in frontend\ first.
  pause
  exit /b 1
)

echo Starting the prediction API...
start "AgriAI API" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\activate && uvicorn app.main:app --port 8000"

echo Starting the web app...
start "AgriAI web" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo Waiting for both to come up. The API loads the yield model on
echo startup, which takes a few seconds the first time.
echo.

set /a tries=0
:waitloop
set /a tries+=1
if %tries% gtr 90 goto timeout
timeout /t 2 /nobreak >nul

curl -s -o nul http://127.0.0.1:8000/health
if errorlevel 1 (
  echo   API not ready yet...
  goto waitloop
)

curl -s -o nul http://127.0.0.1:3000
if errorlevel 1 (
  echo   Web app not ready yet...
  goto waitloop
)

echo.
echo Both are up. Opening the browser.
start "" http://localhost:3000
echo.
echo Leave the two windows named "AgriAI API" and "AgriAI web" open
echo while you use the app. Closing them stops it.
timeout /t 4 /nobreak >nul
exit /b 0

:timeout
echo.
echo Gave up waiting after three minutes. Check the two windows that
echo opened — whichever one shows an error is the problem.
pause
exit /b 1
