# NiSTEM v2.1

A small desktop app that separates audio files locally into **drums, bass,
vocals, and other**, then saves WAV stems in folders ready for manual transfer.
It runs locally on Windows. The app shows selected files, the processing
device, live separation output, and a readable run status.
Runtime, model-cache, log, and default output paths resolve from the NiSTEM
folder, so the app does not depend on its previous folder name.

## Start it

1. Install Python 3.11, 3.12, or 3.13 for Windows if you do not already have it.
2. Double-click `setup.bat`. Choose CPU for any PC, or NVIDIA CUDA if your PC
   has an NVIDIA graphics card and current drivers. Setup installs a private
   Python environment in this folder.
3. Double-click `run.bat`.
4. Add one or more audio files, choose an output folder, and click
   **Separate stems**.
5. Copy the WAV files from the created per-song folders wherever you want them.

## Build a Windows release

Run `build_release.bat` after setup has installed the CPU environment. It
creates `release/dist/NiSTEM/NiSTEM.exe` and the upload-ready archive
`release/NiSTEM-v2.1-windows-x64.zip`. The executable is packaged with its
Python runtime and dependencies; the model downloads on first use.

Setup needs internet access to install packages, including a bundled FFmpeg
binary and, for CUDA mode, a CUDA-enabled PyTorch build. The first separation
needs internet access to download the Demucs model; later separations use the
cached model. Audio processing runs on the
PC. CPU mode works on any PC. NVIDIA CUDA mode installs and checks a CUDA
enabled PyTorch build before it is marked ready. It can be faster, but the
app uses mixed precision on CUDA to improve throughput. Actual speed depends
on the PC and track. AMD and Intel GPU acceleration is
not available for this four-stem Demucs model in the current Windows setup,
so those systems use CPU mode.

Supported input formats include WAV, MP3, FLAC, M4A, AAC, OGG, and OPUS. Output
is WAV at 44.1 kHz. Each input gets its own folder inside `Separated Stems`.

## Troubleshooting

- If `setup.bat` says Python is missing, install Python 3.11, 3.12, or 3.13
  from python.org and run setup again.
- If setup fails during package installation, check the internet connection,
  then run `setup.bat` again.
- If a separation fails, try a WAV input and make sure there is enough free
  disk space for the model and the output stems. Setup includes FFmpeg, so no
  separate FFmpeg install should be needed. NiSTEM shows the last
  error lines and saves a full log under `logs` in this folder; click
  **Open run log** for the full details.

## Components

NiSTEM uses [Audio Separator](https://pypi.org/project/audio-separator/)
and its `htdemucs` model for four-stem separation. The model is downloaded by
Audio Separator on first use. Its current Windows GPU path uses NVIDIA CUDA;
its DirectML support does not support the Demucs architecture used here. Check
the upstream project for current compatibility, license, and model details.
