@echo off
setlocal
cd /d "%~dp0"
set DJANGO_DEBUG=1
if not exist ".venv\Scripts\python.exe" (echo [LOI] Chua co .venv.& pause & exit /b 1)
".venv\Scripts\python.exe" -c "import torch,cv2,dlib,numpy,onnxruntime,ultralytics; from ai_core.pipeline import ProctoringPipeline; p=ProctoringPipeline(); print('Torch:',torch.__version__); print('OpenCV:',cv2.__version__); print('AI PIPELINE READY'); p.release_all()"
pause
