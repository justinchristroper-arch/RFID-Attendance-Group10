@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo Run SETUP.bat first.
 pause
 exit /b 1
)
.venv\Scripts\python -m backend.control DIAGNOSTIC
if errorlevel 1 (
 pause
 exit /b 1
)
if not defined CAMPUS_TEST pause
