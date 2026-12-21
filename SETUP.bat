@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
if not exist .venv\Scripts\python.exe goto fail
.venv\Scripts\python -m pip install -r requirements.txt || goto fail
.venv\Scripts\pio pkg install -d firmware || goto fail
echo CampusTap ready. Open START.bat
exit /b 0
:fail
echo Setup failed. Check Python 3.10 and internet access.
pause
exit /b 1
