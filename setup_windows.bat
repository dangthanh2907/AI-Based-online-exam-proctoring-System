@echo off
setlocal
cd /d "%~dp0"
set DJANGO_DEBUG=1
echo === PROCTORAI SETUP WINDOWS ===
py -3.11 --version >nul 2>&1
if errorlevel 1 (
  echo [LOI] Can Python 3.11 64-bit va Python Launcher.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Dang tao .venv. Buoc nay co the im lang vai phut, KHONG bam Ctrl+C...
  py -3.11 -m venv .venv
  if errorlevel 1 (echo [LOI] Khong tao duoc .venv.& pause & exit /b 1)
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 (pause & exit /b 1)
pip install -r requirements.txt
if errorlevel 1 (pause & exit /b 1)
pip install vendor\dlib-19.24.1-cp311-cp311-win_amd64.whl
if errorlevel 1 (pause & exit /b 1)
python -m pip install --force-reinstall torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 (pause & exit /b 1)
pip install -r requirements-ai.txt
if errorlevel 1 (pause & exit /b 1)
python manage.py migrate
if errorlevel 1 (pause & exit /b 1)
python manage.py seed_demo
python manage.py check
python -c "from ai_core.pipeline import ProctoringPipeline; p=ProctoringPipeline(); print('AI PIPELINE READY'); p.release_all()"
if errorlevel 1 (pause & exit /b 1)
echo === HOAN TAT ===
echo Chay run_windows.bat de mo website.
pause
