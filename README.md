# NiSTEM v2.2

NiSTEM is a Windows desktop app that separates audio locally into **drums, bass, vocals, and other**, then saves WAV stems in per-song folders ready for manual transfer.

The app shows the selected files, processing device, live separation output, and run status. Runtime, model-cache, log, and default output paths resolve from the NiSTEM folder, so the app does not depend on its previous folder name.

## Start the app from source

1. Install Python 3.11, 3.12, or 3.13 for Windows, with the Python Launcher (`py`) available on `PATH`.
2. Double-click `setup.bat`. Choose CPU for a broadly compatible setup, or NVIDIA CUDA for an NVIDIA GPU with a compatible driver.
3. Double-click `run.bat`.
4. Add one or more audio files, choose an output folder, and click **Separate stems**.
5. Copy the WAV files from the created per-song folders wherever you need them.

Setup needs internet access to install packages, download FFmpeg, and—when CUDA is selected—install a CUDA-enabled PyTorch build. The first separation also needs internet access to download the Demucs model. Later runs use the cached model.

## Build Windows releases

Run `build_release.bat` from the project folder. The script installs the pinned PyInstaller version from `requirements-build.txt`, then builds the releases available from the configured environments:

| Release | Environment | Device behavior | Executable | ZIP |
|---|---|---|---|---|
| CPU | `.venv` | CPU only | `release\dist\NiSTEM-CPU\NiSTEM-CPU.exe` | `release\NiSTEM-CPU-v2.2-windows-x64.zip` |
| GPU | `.venv-gpu` | NVIDIA CUDA only | `release\dist\NiSTEM-GPU\NiSTEM-GPU.exe` | `release\NiSTEM-GPU-v2.2-windows-x64.zip` |
| Dual | `.venv-gpu` | User-selectable Auto / CPU / NVIDIA CUDA | `release\dist\NiSTEM\NiSTEM.exe` | `release\NiSTEM-v2.2-windows-x64.zip` |

The CPU release is built from `.venv`. The GPU and Dual releases are built from `.venv-gpu`. **To produce all three releases, both environments must exist.** The batch file always attempts the CPU build; if `.venv-gpu` is missing, it skips the GPU and Dual builds.

The versioned ZIP names above assume `APP_VERSION` is set to `2.2` and the three `ZIP_NAME` values in `build_release.bat` include `%APP_VERSION%`. The build script does not automatically read `APP_VERSION` from `stem_extract.py`; keep the version values in sync.

Each release is packaged with PyInstaller in `onedir` mode. The build bundles the app’s Python runtime and dependencies, Tk/Tcl, Audio Separator, and FFmpeg. The Demucs model is **not** bundled; it downloads on first separation and is cached for later runs.

### Device behavior

- **CPU:** Uses CPU-only PyTorch and always runs on the CPU.
- **GPU:** Uses the CUDA environment and is locked to NVIDIA CUDA.
- **Dual:** Uses the CUDA environment and offers **Auto / CPU / NVIDIA CUDA (GPU)**. Auto selects CUDA when available and falls back to CPU.

The device lock is controlled by `.nistem_device` beside the executable: `cpu` locks the CPU release, `cuda` locks the GPU release, and `auto` or no marker leaves the device selector available. You can edit this file beside a built executable to change its device lock.

### Build output

After a successful full build, the executables and ZIP archives are under `release\dist` and `release`, respectively. The script uses `--clean`, so each of the three builds re-collects dependencies; building all variants can take noticeably longer than building one.

## Processing and compatibility

Audio processing runs on the PC. CPU mode works without an NVIDIA GPU. NVIDIA CUDA mode may be faster, depending on the PC and the audio track. This Windows setup does not provide AMD or Intel GPU acceleration for the four-stem Demucs model.

Supported input formats include WAV, MP3, FLAC, M4A, AAC, OGG, and OPUS. Output is WAV at 44.1 kHz. Each input gets its own folder inside `Separated Stems`.

## Troubleshooting

- **Python is missing:** Install Python 3.11, 3.12, or 3.13 from python.org, ensure the Python Launcher is available, then run `setup.bat` again.
- **The GPU or Dual release is skipped:** Check that `.venv-gpu\Scripts\python.exe` exists. The CPU release also requires `.venv\Scripts\python.exe`.
- **Package installation fails:** Check the internet connection and rerun `setup.bat`.
- **Separation fails:** Try a WAV input and check that there is enough free disk space for the model and output stems.
- **FFmpeg errors:** Setup and the release build include FFmpeg; a separate FFmpeg installation should not be needed.

NiSTEM shows the last error lines and saves the full run log under `logs` in the NiSTEM folder. Click **Open run log** to view it.

## Components

NiSTEM uses [Audio Separator](https://pypi.org/project/audio-separator/) and its `htdemucs` model for four-stem separation. Audio Separator downloads the model on first use. Its current Windows GPU path uses NVIDIA CUDA; its DirectML support does not support the Demucs architecture used here. Check the upstream project for current compatibility, license, and model details.
