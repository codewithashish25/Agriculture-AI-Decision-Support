@echo off
title Stop AgriAI

REM Frees ports 8000 and 3000 by ending whatever is listening on them.
REM Use this if a previous run was closed badly and the ports are stuck.

echo Stopping anything on port 8000 (API)...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do taskkill /f /pid %%a >nul 2>&1

echo Stopping anything on port 3000 (web app)...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :3000 ^| findstr LISTENING') do taskkill /f /pid %%a >nul 2>&1

echo Done.
timeout /t 2 /nobreak >nul
