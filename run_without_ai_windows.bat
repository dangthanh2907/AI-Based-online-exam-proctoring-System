@echo off
setlocal
cd /d "%~dp0"
set DJANGO_DEBUG=1
if not exist ".venv\Scripts\python.exe" (echo [LOI] Chua co .venv.& pause & exit /b 1)
set PROCTORING_AI_ENABLED=0
".venv\Scripts\python.exe" manage.py migrate --noinput
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
pause
