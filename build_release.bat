@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
  echo Run setup.bat and choose CPU before building the release executable.
  pause
  exit /b 1
)

"%PYTHON%" -c "import sys; print(sys.base_prefix)" > "%TEMP%\nistem-python-root.txt"
set /p "PYROOT=" < "%TEMP%\nistem-python-root.txt"
del "%TEMP%\nistem-python-root.txt"
if not exist "%PYROOT%\tcl\tcl8.6\init.tcl" (
  echo Python Tcl runtime was not found under "%PYROOT%\tcl".
  goto failed
)

"%PYTHON%" -m pip install -r requirements-build.txt
if errorlevel 1 goto failed

"%PYTHON%" -m PyInstaller --noconfirm --clean --onedir --windowed --name NiSTEM --runtime-hook "%~dp0tk_runtime_hook.py" --add-data "%PYROOT%\Lib\tkinter;tkinter" --add-binary "%PYROOT%\DLLs\_tkinter.pyd;." --add-binary "%PYROOT%\DLLs\tcl86t.dll;." --add-binary "%PYROOT%\DLLs\tk86t.dll;." --add-data "%PYROOT%\tcl\tcl8.6;tcl8.6" --add-data "%PYROOT%\tcl\tk8.6;tk8.6" --collect-all audio_separator --collect-all imageio_ffmpeg --distpath release\dist --workpath release\build stem_extract.py
if errorlevel 1 goto failed

"%PYTHON%" -c "import imageio_ffmpeg, pathlib, shutil; shutil.copy2(imageio_ffmpeg.get_ffmpeg_exe(), pathlib.Path('release/dist/NiSTEM/ffmpeg.exe'))"
if errorlevel 1 goto failed

"%PYTHON%" -c "import shutil; shutil.make_archive('release/NiSTEM-v2.1-windows-x64', 'zip', 'release/dist', 'NiSTEM')"
if errorlevel 1 goto failed

echo.
echo Release build finished:
echo   release\dist\NiSTEM\NiSTEM.exe
echo   release\NiSTEM-v2.1-windows-x64.zip
pause
exit /b 0

:failed
echo.
echo Release build failed. Read the error above before retrying.
pause
exit /b 1
