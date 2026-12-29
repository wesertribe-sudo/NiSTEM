@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Run setup.bat and choose CPU before building the release executable.
  pause
  exit /b 1
)

set "CPU_PYTHON=%~dp0.venv\Scripts\python.exe"
set "GPU_PYTHON=%~dp0.venv-gpu\Scripts\python.exe"

echo Installing PyInstaller into build environments...
"%CPU_PYTHON%" -m pip install -r requirements-build.txt
if errorlevel 1 goto failed
if exist "%GPU_PYTHON%" (
  "%GPU_PYTHON%" -m pip install -r requirements-build.txt
  if errorlevel 1 goto failed
)

call :build_cpu
call :build_gpu
call :build_dual
goto done

:build_cpu
set "PYTHON=%CPU_PYTHON%"
set "EXE_NAME=NiSTEM-CPU"
set "ZIP_NAME=NiSTEM-CPU-windows-x64"
set "LOCK=cpu"
goto do_build

:build_gpu
if not exist "%GPU_PYTHON%" (
  echo .venv-gpu not found; skipping GPU release.
  goto :eof
)
set "PYTHON=%GPU_PYTHON%"
set "EXE_NAME=NiSTEM-GPU"
set "ZIP_NAME=NiSTEM-GPU-windows-x64"
set "LOCK=cuda"
goto do_build

:build_dual
if not exist "%GPU_PYTHON%" (
  echo .venv-gpu not found; skipping dual release.
  goto :eof
)
set "PYTHON=%GPU_PYTHON%"
set "EXE_NAME=NiSTEM"
set "ZIP_NAME=NiSTEM-windows-x64"
set "LOCK=auto"
goto do_build

:do_build
echo.
echo Building %EXE_NAME% release...
"%PYTHON%" -c "import sys; print(sys.base_prefix)" > "%TEMP%\nistem-pyroot.txt"
set /p "PYROOT=" < "%TEMP%\nistem-pyroot.txt"
del "%TEMP%\nistem-pyroot.txt"
if not exist "%PYROOT%\tcl\tcl8.6\init.tcl" (
  echo Python Tcl runtime was not found under "%PYROOT%\tcl".
  goto failed
)

"%PYTHON%" -m PyInstaller --noconfirm --clean --onedir --windowed --name %EXE_NAME% --icon "%~dp0nistem.ico" --runtime-hook "%~dp0tk_runtime_hook.py" --add-data "%PYROOT%\Lib\tkinter;tkinter" --add-binary "%PYROOT%\DLLs\_tkinter.pyd;." --add-binary "%PYROOT%\DLLs\tcl86t.dll;." --add-binary "%PYROOT%\DLLs\tk86t.dll;." --add-data "%PYROOT%\tcl\tcl8.6;tcl8.6" --add-data "%PYROOT%\tcl\tk8.6;tk8.6" --add-data "%~dp0nistem.ico;." --collect-all audio_separator --collect-all imageio_ffmpeg --distpath release\dist --workpath release\build\%EXE_NAME% stem_extract.py
if errorlevel 1 goto failed

"%PYTHON%" -c "import imageio_ffmpeg, pathlib, shutil; shutil.copy2(imageio_ffmpeg.get_ffmpeg_exe(), pathlib.Path('release/dist/%EXE_NAME%/ffmpeg.exe'))"
if errorlevel 1 goto failed

if "%LOCK%"=="auto" (
  if exist "release\dist\%EXE_NAME%\.nistem_device" del "release\dist\%EXE_NAME%\.nistem_device"
) else (
  echo %LOCK%>"release\dist\%EXE_NAME%\.nistem_device"
)

"%PYTHON%" -c "import shutil; shutil.make_archive('release/%ZIP_NAME%', 'zip', 'release/dist', '%EXE_NAME%')"
if errorlevel 1 goto failed

echo   release\dist\%EXE_NAME%\%EXE_NAME%.exe
goto :eof

:failed
echo.
echo Release build failed. Read the error above before retrying.
pause
exit /b 1

:done
echo.
echo All release builds finished:
echo   release\dist\NiSTEM-CPU\NiSTEM-CPU.exe
echo   release\dist\NiSTEM-GPU\NiSTEM-GPU.exe
echo   release\dist\NiSTEM\NiSTEM.exe
echo   release\NiSTEM-CPU-windows-x64.zip
echo   release\NiSTEM-GPU-windows-x64.zip
echo   release\NiSTEM-windows-x64.zip
pause
exit /b 0
