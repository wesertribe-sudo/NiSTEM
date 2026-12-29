@echo off
setlocal
cd /d "%~dp0"

set "CPU_EXE=.venv\Scripts\pythonw.exe"
set "GPU_EXE=.venv-gpu\Scripts\pythonw.exe"
set "GPU_READY=.venv-gpu\gpu-ready.txt"

if not exist "%CPU_EXE%" if not exist "%GPU_EXE%" (
  echo NiSTEM is not set up yet. Double-click setup.bat first.
  pause
  exit /b 1
)

if exist "%GPU_EXE%" if exist "%CPU_EXE%" (
  echo.
  echo Choose the processing device:
  echo   1. CPU (works on all PCs)
  echo   2. NVIDIA GPU with CUDA
  choice /C 12 /N /M "Choose 1 or 2: "
  if errorlevel 2 goto run_gpu
  goto run_cpu
)

if exist "%GPU_EXE%" (
  goto run_gpu
) else (
  goto run_cpu
)

:run_gpu
start "NiSTEM" "%GPU_EXE%" stem_extract.py
exit /b 0

:run_cpu
start "NiSTEM" "%CPU_EXE%" stem_extract.py
exit /b 0
