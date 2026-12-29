# Building NiSTEM

NiSTEM is a single-file (`stem_extract.py`) Tkinter application packaged with
[PyInstaller](https://pyinstaller.org/) into a `onedir` Windows release.

## Prerequisites

- Windows 10/11
- Python 3.11, 3.12, or 3.13 (with the Python Launcher `py` on PATH)
- Internet access (setup downloads packages and the separation model on first run)

Run `setup.bat` once before building. It creates a private virtual environment
and downloads FFmpeg:

```
setup.bat
```

Choose **CPU** (works everywhere) or **NVIDIA GPU with CUDA** (requires an
NVIDIA card and CUDA-compatible driver).

## Build the release executable

```
build_release.bat
```

The build script does the following:

1. Installs `pyinstaller==6.22.3` from `requirements-build.txt` into the setup
   environment.
2. Runs PyInstaller with `--onedir --windowed`, bundling Tk/Tcl, FFmpeg,
   `audio_separator`, and `imageio_ffmpeg`.
3. Copies the FFmpeg binary next to the executable.
4. Zips the `dist` folder into an upload-ready archive.

## Release variants

`build_release.bat` always produces **three** releases:

| Release | EXE | ZIP | Backend |
|---------|-----|-----|---------|
| CPU | `release\dist\NiSTEM-CPU\NiSTEM-CPU.exe` | `release\NiSTEM-CPU-windows-x64.zip` | CPU only |
| GPU | `release\dist\NiSTEM-GPU\NiSTEM-GPU.exe` | `release\NiSTEM-GPU-windows-x64.zip` | NVIDIA CUDA only |
| Dual | `release\dist\NiSTEM\NiSTEM.exe` | `release\NiSTEM-windows-x64.zip` | CPU + CUDA, user-selectable |

Each release embeds `nistem.ico` as the window and taskbar icon, and uses the Windows native ("winnative"/classic) theme for a traditional desktop-app look.

### CPU release
Built from the `.venv` (CPU) environment. Torch is CPU-only, so CUDA is never
available and the app runs on the CPU.

### GPU release
Built from the `.venv-gpu` (CUDA) environment. The app is locked to NVIDIA CUDA;
the device selector is disabled and separation always uses the GPU.

### Dual release
Built from the `.venv-gpu` (CUDA) environment but **not locked**. On first launch
the app detects whether an NVIDIA CUDA device is available and shows a device
selector so the user can choose **Auto / CPU / NVIDIA CUDA (GPU)**. Auto picks
CUDA when present and falls back to CPU otherwise.

## How the device lock works

The app reads a marker file next to the executable:

`APP_DIR\.nistem_device`

Contents:

- `cpu` — force CPU (selector disabled)
- `cuda` — force NVIDIA CUDA (selector disabled)
- `auto` or missing — user-selectable Auto / CPU / CUDA

`build_release.bat` writes this marker for each variant:

- CPU release → `cpu`
- GPU release → `cuda`
- Dual release → `auto` (no marker file)

You can edit `.nistem_device` beside an already-built EXE to change its locked
device without rebuilding.

## Output

After a successful build:

```
release\dist\NiSTEM-CPU\NiSTEM-CPU.exe
release\dist\NiSTEM-GPU\NiSTEM-GPU.exe
release\dist\NiSTEM\NiSTEM.exe
release\NiSTEM-CPU-windows-x64.zip
release\NiSTEM-GPU-windows-x64.zip
release\NiSTEM-windows-x64.zip
```

Run an EXE directly, or distribute the corresponding ZIP. Each release extracts
the model on first separation and caches it under `models\`.

## Rebuild

Re-run `build_release.bat` whenever you change `stem_extract.py`, dependencies,
or the release version. The script passes `--noconfirm --clean` to PyInstaller
so stale build artifacts are removed automatically.
