@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo [LOI] Chua co .venv.& pause & exit /b 1)
".venv\Scripts\python.exe" main_webcam.py
pause
