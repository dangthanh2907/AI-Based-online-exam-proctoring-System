@echo off
setlocal
cd /d "%~dp0"
set DJANGO_DEBUG=1
if not exist ".venv\Scripts\python.exe" (
  echo [LOI] Chua co moi truong .venv. Hay chay setup_windows.bat truoc.
  pause
  exit /b 1
)
set PROCTORING_AI_ENABLED=1
echo Dang kiem tra thu vien va model AI...
".venv\Scripts\python.exe" -c "import torch; from ai_core.pipeline import ProctoringPipeline; p=ProctoringPipeline() ; print('Torch:',torch.__version__); print('AI PIPELINE READY'); p.release_all()"
if errorlevel 1 (
  echo [LOI] AI chua san sang. Chay check_ai_windows.bat de xem chi tiet.
  pause
  exit /b 1
)
echo AI OK.
echo Mo website tai http://127.0.0.1:8000
".venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 (pause & exit /b 1)
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
pause
