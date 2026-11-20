@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 exit /b 1
)

set "EVENTHUB_PYTHON=.venv\Scripts\python.exe"
"%EVENTHUB_PYTHON%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 exit /b 1

"%EVENTHUB_PYTHON%" manage.py migrate --noinput
if errorlevel 1 exit /b 1

if /i "%~1"=="--demo" (
    "%EVENTHUB_PYTHON%" manage.py seed_demo
    if errorlevel 1 exit /b 1
)

"%EVENTHUB_PYTHON%" manage.py runserver
exit /b %errorlevel%
