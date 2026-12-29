@echo off
setlocal
cd /d "%~dp0"
if exist ".venv-gpu\gpu-ready.txt" if exist ".venv-gpu\Scripts\pythonw.exe" (
  start "NiSTEM" ".venv-gpu\Scripts\pythonw.exe" stem_extract.py
  exit /b 0
)
if not exist ".venv\Scripts\pythonw.exe" (
  echo NiSTEM is not set up yet. Double-click setup.bat first.
  pause
  exit /b 1
)
start "NiSTEM" ".venv\Scripts\pythonw.exe" stem_extract.py
