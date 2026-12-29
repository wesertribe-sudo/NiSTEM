@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
  echo NiSTEM needs Python 3.11, 3.12, or 3.13. Install Python from python.org and enable the Python Launcher.
  pause
  exit /b 1
)

echo.
echo Choose the processing setup:
echo   1. CPU (works on all PCs)
echo   2. NVIDIA GPU with CUDA (uses the GPU for the four-stem model when supported)
choice /C 12 /N /M "Choose 1 or 2: "
if errorlevel 2 goto choose_gpu
set "ENV_DIR=.venv"
set "REQUIREMENTS=requirements.txt"
set "READY_MARKER="
if exist ".venv-gpu\gpu-ready.txt" del ".venv-gpu\gpu-ready.txt"
goto install

:choose_gpu
where nvidia-smi >nul 2>nul
if errorlevel 1 goto gpu_unavailable
set "ENV_DIR=.venv-gpu"
set "REQUIREMENTS=requirements-gpu.txt"
set "READY_MARKER=.venv-gpu\gpu-ready.txt"
if exist "%READY_MARKER%" del "%READY_MARKER%"
goto install

:gpu_unavailable
echo NVIDIA GPU/driver was not detected. CPU setup will be used.
set "ENV_DIR=.venv"
set "REQUIREMENTS=requirements.txt"
set "READY_MARKER="

:install
set "PYTHON_CMD="
py -3.13 --version >nul 2>nul
if not errorlevel 1 set "PYTHON_CMD=py -3.13"
if not defined PYTHON_CMD (
  py -3.12 --version >nul 2>nul
  if not errorlevel 1 set "PYTHON_CMD=py -3.12"
)
if not defined PYTHON_CMD (
  py -3.11 --version >nul 2>nul
  if not errorlevel 1 set "PYTHON_CMD=py -3.11"
)
if not defined PYTHON_CMD (
  echo Python 3.11, 3.12, or 3.13 was not found. Install one from python.org, then run setup again.
  pause
  exit /b 1
)

if not exist "%ENV_DIR%\Scripts\python.exe" (
  %PYTHON_CMD% -m venv "%ENV_DIR%"
  if errorlevel 1 goto failed
)

if defined READY_MARKER "%ENV_DIR%\Scripts\python.exe" -m pip uninstall -y onnxruntime-gpu
"%ENV_DIR%\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
"%ENV_DIR%\Scripts\python.exe" -m pip install -r "%REQUIREMENTS%"
if errorlevel 1 goto failed
"%ENV_DIR%\Scripts\python.exe" -c "import imageio_ffmpeg, pathlib, shutil, sys; shutil.copy2(imageio_ffmpeg.get_ffmpeg_exe(), pathlib.Path(sys.executable).parent / 'ffmpeg.exe')"
if errorlevel 1 goto failed
if defined READY_MARKER (
  "%ENV_DIR%\Scripts\python.exe" -m pip install --force-reinstall --no-deps "torch==2.16.0" --index-url https://download.pytorch.org/whl/cu132
  if errorlevel 1 goto failed
  "%ENV_DIR%\Scripts\python.exe" -c "import torch; print('PyTorch:', torch.__version__); print('CUDA available:', torch.cuda.is_available()); raise SystemExit(0 if torch.cuda.is_available() else 1)"
  if errorlevel 1 goto failed
)
if defined READY_MARKER echo ready>"%READY_MARKER%"

echo.
echo Setup finished. Double-click run.bat to open NiSTEM.
if defined READY_MARKER echo CUDA setup complete. NVIDIA GPU acceleration is verified and enabled.
if not defined READY_MARKER echo CPU setup selected.
pause
exit /b 0

:failed
if defined READY_MARKER if exist "%READY_MARKER%" del "%READY_MARKER%"
echo.
echo Setup did not finish. Check your internet connection and try again.
if defined READY_MARKER echo The CUDA check failed. Choose CPU setup if your NVIDIA driver is not CUDA 13.2 compatible.
pause
exit /b 1
