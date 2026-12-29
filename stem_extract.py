from __future__ import annotations

import os
import queue
import re
import subprocess
import sys
import threading
import time
import traceback
import ctypes
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

try:  # Windows DPI awareness before Tk creates the root window
    ctypes.windll.shcore.SetProcessDpiAwareness(1)  # per-monitor v2
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


APP_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)
DEFAULT_OUTPUT = APP_DIR / "Separated Stems"
MODEL = "htdemucs.yaml"
APP_VERSION = "2.2"
SUPPORTED = (
    ("Audio files", "*.wav *.mp3 *.flac *.m4a *.aac *.ogg *.opus"),
    ("All files", "*.*"),
)


class NiSTEMApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"NiSTEM v{APP_VERSION}")
        self.geometry("900x700")
        self.minsize(720, 620)
        try:
            self.iconbitmap(APP_DIR / "nistem.ico")
        except Exception:
            pass

        style = ttk.Style(self)
        if "winnative" in style.theme_names():
            style.theme_use("winnative")
        elif "classic" in style.theme_names():
            style.theme_use("classic")
        style.configure("NiSTEM.Title.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("NiSTEM.Subtitle.TLabel", font=("Segoe UI", 9))
        style.configure("NiSTEM.Primary.TButton", font=("Segoe UI", 9), padding=(10, 6))
        style.configure("NiSTEM.TButton", font=("Segoe UI", 9), padding=(8, 5))
        style.configure("NiSTEM.Treeview", rowheight=24, font=("Segoe UI", 9))
        style.configure("NiSTEM.Treeview.Heading", font=("Segoe UI", 9, "bold"))

        self.files: list[Path] = []
        self.messages: queue.Queue[tuple[str, str]] = queue.Queue()
        self.worker: threading.Thread | None = None
        self.process: subprocess.Popen[str] | None = None
        self.run_log_path: Path | None = None
        self.cancel_requested = False
        self.busy = False

        self.output_var = tk.StringVar(value=str(DEFAULT_OUTPUT))
        self.status_var = tk.StringVar(value="Add audio files to get started.")
        self.file_count_var = tk.StringVar(value="No files selected")
        self.device_mode = tk.StringVar(value="auto")
        self._cuda_available_cache: bool | None = None
        self.device_var = tk.StringVar(value=self._device_name())
        self.total_files = 0
        self.completed_files = 0
        self.start_time = 0.0
        self.file_start_time = 0.0
        self.file_durations: list[float] = []
        self.progress_var = tk.DoubleVar(value=0.0)
        self.progress_detail_var = tk.StringVar(value="")
        self._build_ui()
        self.after(100, self._poll_messages)
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _cuda_available(self) -> bool:
        if self._cuda_available_cache is not None:
            return self._cuda_available_cache
        try:
            import torch  # type: ignore[import-not-found]

            self._cuda_available_cache = bool(torch.cuda.is_available())
        except Exception:
            self._cuda_available_cache = False
        return self._cuda_available_cache

    def _device_lock(self) -> str | None:
        lock_path = APP_DIR / ".nistem_device"
        try:
            value = lock_path.read_text(encoding="utf-8").strip().lower()
        except OSError:
            return None
        return value if value in ("cpu", "cuda", "auto") else None

    def _device_name(self) -> str:
        mode = self.device_mode.get()
        if mode == "cpu":
            return "CPU"
        if mode == "cuda":
            return "NVIDIA CUDA"
        return "NVIDIA CUDA" if self._cuda_available() else "CPU"

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=(22, 18))
        root.pack(fill="both", expand=True)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)
        root.rowconfigure(7, weight=3)

        header = ttk.Frame(root)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(
            header,
            text=f"NiSTEM v{APP_VERSION}",
            style="NiSTEM.Title.TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="Separate a mix into drums, bass, vocals, and other.",
            style="NiSTEM.Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))
        self.device_badge = tk.Label(
            header,
            textvariable=self.device_var,
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6,
            relief="flat",
        )
        self.device_badge.grid(row=0, column=1, rowspan=2, sticky="e", padx=(12, 0))
        self._style_device_badge()

        ttk.Separator(root).grid(row=1, column=0, sticky="ew", pady=(10, 12))

        files_frame = ttk.LabelFrame(root, text="  Audio files  ", padding=(12, 10))
        files_frame.grid(row=2, column=0, sticky="nsew", pady=(0, 0))
        files_frame.columnconfigure(0, weight=1)
        files_frame.rowconfigure(0, weight=1)
        self.file_tree = ttk.Treeview(
            files_frame,
            columns=("name", "format", "folder"),
            show="headings",
            selectmode="extended",
            style="NiSTEM.Treeview",
        )
        self.file_tree.heading("name", text="File")
        self.file_tree.heading("format", text="Format")
        self.file_tree.heading("folder", text="Source folder")
        self.file_tree.column("name", width=260, minwidth=180, stretch=True)
        self.file_tree.column("format", width=90, minwidth=70, stretch=False, anchor="center")
        self.file_tree.column("folder", width=380, minwidth=180, stretch=True)
        self.file_tree.grid(row=0, column=0, sticky="nsew")

        y_scroll = ttk.Scrollbar(files_frame, orient="vertical", command=self.file_tree.yview)
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll = ttk.Scrollbar(files_frame, orient="horizontal", command=self.file_tree.xview)
        x_scroll.grid(row=1, column=0, sticky="ew", pady=(3, 0))
        self.file_tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.empty_hint = ttk.Label(
            files_frame,
            text="Add audio files to see them here. You can select multiple files.",
            anchor="center",
        )
        self.empty_hint.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(5, 0))

        file_actions = ttk.Frame(files_frame)
        file_actions.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.add_button = ttk.Button(
            file_actions,
            text="Add audio files…",
            style="NiSTEM.Primary.TButton",
            command=self._add_files,
        )
        self.add_button.pack(side="left")
        self.remove_button = ttk.Button(
            file_actions,
            text="Remove selected",
            style="NiSTEM.TButton",
            command=self._remove_files,
        )
        self.remove_button.pack(side="left", padx=(8, 0))
        self.clear_button = ttk.Button(
            file_actions,
            text="Clear list",
            style="NiSTEM.TButton",
            command=self._clear_files,
        )
        self.clear_button.pack(side="left", padx=(8, 0))
        ttk.Label(file_actions, textvariable=self.file_count_var).pack(side="right", padx=(8, 0))

        output_frame = ttk.LabelFrame(root, text="  Save stems in  ", padding=(12, 10))
        output_frame.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        output_frame.columnconfigure(0, weight=1)
        self.output_entry = ttk.Entry(output_frame, textvariable=self.output_var)
        self.output_entry.grid(row=0, column=0, sticky="ew")
        self.browse_output_button = ttk.Button(
            output_frame, text="Browse…", style="NiSTEM.TButton", command=self._choose_output
        )
        self.browse_output_button.grid(row=0, column=1, padx=(8, 0))

        device_frame = ttk.LabelFrame(root, text="  Device  ", padding=(12, 8))
        device_frame.grid(row=4, column=0, sticky="ew", pady=(10, 0))
        device_frame.columnconfigure(0, weight=1)
        self.device_auto_radio = ttk.Radiobutton(
            device_frame,
            text="Auto (detect)",
            variable=self.device_mode,
            value="auto",
            command=self._refresh_device,
        )
        self.device_auto_radio.grid(row=0, column=0, sticky="w")
        self.device_cpu_radio = ttk.Radiobutton(
            device_frame,
            text="CPU",
            variable=self.device_mode,
            value="cpu",
            command=self._refresh_device,
        )
        self.device_cpu_radio.grid(row=0, column=1, sticky="w", padx=(18, 0))
        self.device_cuda_radio = ttk.Radiobutton(
            device_frame,
            text="NVIDIA CUDA (GPU)",
            variable=self.device_mode,
            value="cuda",
            command=self._refresh_device,
        )
        self.device_cuda_radio.grid(row=0, column=2, sticky="w", padx=(18, 0))
        self._refresh_device()

        actions = ttk.Frame(root)
        actions.grid(row=5, column=0, sticky="ew", pady=(10, 0))
        self.start_button = ttk.Button(
            actions,
            text="Separate stems",
            style="NiSTEM.Primary.TButton",
            command=self._start,
        )
        self.start_button.pack(side="left")
        self.cancel_button = ttk.Button(
            actions,
            text="Cancel",
            style="NiSTEM.TButton",
            command=self._cancel,
            state="disabled",
        )
        self.cancel_button.pack(side="left", padx=(8, 0))
        self.log_button = ttk.Button(
            actions,
            text="Open run log",
            style="NiSTEM.TButton",
            command=self._open_log,
            state="disabled",
        )
        self.log_button.pack(side="right")
        self.open_button = ttk.Button(
            actions,
            text="Open output folder",
            style="NiSTEM.TButton",
            command=self._open_output,
        )
        self.open_button.pack(side="right", padx=(0, 8))

        progress_row = ttk.Frame(root)
        progress_row.grid(row=6, column=0, sticky="ew", pady=(10, 2))
        progress_row.columnconfigure(0, weight=1)
        self.progress = ttk.Progressbar(
            progress_row,
            mode="determinate",
            maximum=100,
            variable=self.progress_var,
        )
        self.progress.grid(row=0, column=0, sticky="ew")
        ttk.Label(progress_row, textvariable=self.progress_detail_var, anchor="w").grid(
            row=1, column=0, sticky="ew", pady=(3, 0)
        )
        ttk.Label(progress_row, textvariable=self.status_var, anchor="w").grid(
            row=2, column=0, sticky="ew", pady=(1, 0)
        )

        activity_frame = ttk.LabelFrame(root, text="  Activity  ", padding=(10, 8))
        activity_frame.grid(row=7, column=0, sticky="nsew", pady=(8, 0))
        activity_frame.columnconfigure(0, weight=1)
        activity_frame.rowconfigure(0, weight=1)
        self.activity = ScrolledText(
            activity_frame,
            height=7,
            wrap="word",
            font=("Consolas", 9),
            state="disabled",
            relief="flat",
            borderwidth=0,
            padx=8,
            pady=6,
        )
        self.activity.grid(row=0, column=0, sticky="nsew")
        self._append_activity(
            f"Ready in {self.device_var.get()} mode. The first run downloads the separation model."
        )

    def _style_device_badge(self) -> None:
        if self.device_var.get() == "NVIDIA CUDA":
            self.device_badge.configure(background="#e5f4e9", foreground="#176b37")
        else:
            self.device_badge.configure(background="#e9eef8", foreground="#315487")

    def _refresh_device(self) -> None:
        lock = self._device_lock()
        mode = self.device_mode.get()
        if lock:
            mode = lock
            self.device_mode.set(mode)
        self.device_var.set(self._device_name())
        self._style_device_badge()
        show_selector = not lock
        cuda_ok = self._cuda_available()
        self.device_auto_radio.configure(state="normal" if show_selector else "disabled")
        self.device_cpu_radio.configure(state="normal" if show_selector else "disabled")
        self.device_cuda_radio.configure(
            state="normal" if (show_selector and cuda_ok) else "disabled"
        )
        if self.device_mode.get() == "cuda" and not cuda_ok:
            self.device_mode.set("cpu")
            self.device_var.set(self._device_name())
            self._style_device_badge()

    def _append_activity(self, text: str) -> None:
        self.activity.configure(state="normal")
        self.activity.insert(tk.END, text.rstrip() + "\n")
        self.activity.see(tk.END)
        self.activity.configure(state="disabled")

    def _refresh_file_tree(self) -> None:
        self.file_tree.delete(*self.file_tree.get_children())
        for index, path in enumerate(self.files):
            self.file_tree.insert(
                "",
                tk.END,
                iid=str(index),
                values=(path.name, path.suffix[1:].upper() or "Audio", str(path.parent)),
            )
        count = len(self.files)
        self.file_count_var.set(f"{count} file{'s' if count != 1 else ''} selected")
        if count:
            self.empty_hint.grid_remove()
        else:
            self.empty_hint.grid()
        self.start_button.configure(state="normal" if count and not self.busy else "disabled")

    def _add_files(self) -> None:
        chosen = filedialog.askopenfilenames(title="Choose audio files", filetypes=SUPPORTED)
        existing = {str(path).casefold() for path in self.files}
        for item in chosen:
            path = Path(item)
            key = str(path).casefold()
            if key not in existing:
                self.files.append(path)
                existing.add(key)
        self._refresh_file_tree()
        if chosen:
            self.status_var.set(f"{len(self.files)} file{'s' if len(self.files) != 1 else ''} ready.")

    def _remove_files(self) -> None:
        selected = {int(iid) for iid in self.file_tree.selection()}
        if selected:
            self.files = [path for index, path in enumerate(self.files) if index not in selected]
            self._refresh_file_tree()
            self.status_var.set(f"{len(self.files)} file{'s' if len(self.files) != 1 else ''} selected.")

    def _clear_files(self) -> None:
        self.files.clear()
        self._refresh_file_tree()
        self.status_var.set("Add audio files to get started.")

    def _choose_output(self) -> None:
        initial = Path(self.output_var.get()).expanduser()
        initial_dir = initial if initial.is_dir() else initial.parent
        chosen = filedialog.askdirectory(title="Choose output folder", initialdir=initial_dir)
        if chosen:
            self.output_var.set(chosen)

    def _set_busy(self, busy: bool) -> None:
        self.busy = busy
        state = "disabled" if busy else "normal"
        for button in (
            self.add_button,
            self.remove_button,
            self.clear_button,
            self.browse_output_button,
        ):
            button.configure(state=state)
        self.output_entry.configure(state=state)
        self.start_button.configure(state="disabled" if busy or not self.files else "normal")
        self.cancel_button.configure(state="normal" if busy else "disabled")
        if busy:
            self.progress.configure(mode="determinate", maximum=100)
            self.progress_var.set(0.0)
        else:
            self.progress_var.set(100.0)

    def _start(self) -> None:
        if not self.files:
            messagebox.showinfo("No audio selected", "Add one or more audio files first.")
            return
        output_root = Path(self.output_var.get()).expanduser()
        if not output_root.is_absolute():
            messagebox.showerror("Invalid output folder", "Choose an absolute output folder path.")
            return
        try:
            output_root.mkdir(parents=True, exist_ok=True)
            log_dir = APP_DIR / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            messagebox.showerror("Cannot prepare folders", str(error))
            return

        self.cancel_requested = False
        self.total_files = len(self.files)
        self.completed_files = 0
        self.start_time = time.monotonic()
        self.file_durations.clear()
        self.run_log_path = log_dir / f"separation_{datetime.now():%Y%m%d_%H%M%S}.log"
        self.log_button.configure(state="disabled")
        self.activity.configure(state="normal")
        self.activity.delete("1.0", tk.END)
        self.activity.configure(state="disabled")
        self._append_activity(f"Starting separation of {len(self.files)} file(s).")
        self._set_busy(True)
        self.status_var.set("Starting…")
        self.worker = threading.Thread(
            target=self._separate,
            args=(list(self.files), output_root),
            daemon=True,
        )
        self.worker.start()

    def _separate(self, files: list[Path], output_root: Path) -> None:
        gpu_ready = APP_DIR / ".venv-gpu" / "gpu-ready.txt"
        env_dir = ".venv-gpu" if gpu_ready.exists() else ".venv"
        python = APP_DIR / env_dir / "Scripts" / "python.exe"
        runtime_dir = APP_DIR if getattr(sys, "frozen", False) else python.parent
        ffmpeg_executable = runtime_dir / "ffmpeg.exe"
        use_gpu = (
            self.device_mode.get() == "cuda"
            or (self.device_mode.get() == "auto" and self._cuda_available())
        )
        if not getattr(sys, "frozen", False) and not python.exists():
            self.messages.put(("error", "NiSTEM's Python environment is missing. Run setup.bat again."))
            return
        if not ffmpeg_executable.exists():
            self.messages.put(("error", "FFmpeg is missing from this setup. Run setup.bat again."))
            return

        completed: list[Path] = []
        failures: list[str] = []
        assert self.run_log_path is not None
        try:
            log_file = self.run_log_path.open("w", encoding="utf-8")
        except OSError as error:
            self.messages.put(("error", f"Cannot create the run log: {error}"))
            return

        log_file.write(f"NiSTEM run started: {datetime.now().isoformat(timespec='seconds')}\n")
        log_file.write(f"Processing mode: {'NVIDIA CUDA' if use_gpu else 'CPU'}\n")
        log_file.write(f"Python: {python}\nFFmpeg: {ffmpeg_executable}\nModel: {MODEL}\n\n")
        log_file.flush()

        for index, source in enumerate(files, start=1):
            if self.cancel_requested:
                break
            safe_name = "".join("_" if char in '<>:\"/\\|?*' else char for char in source.stem).strip(" .")
            destination = output_root / (safe_name or f"audio_{index}")
            try:
                destination.mkdir(parents=True, exist_ok=True)
            except OSError as error:
                failures.append(f"{source.name}: cannot create output folder ({error})")
                log_file.write(f"Output folder error: {error}\n")
                log_file.flush()
                continue

            self.file_start_time = time.monotonic()
            total = len(files)
            base = (index - 1) / total * 100
            self.messages.put(("status", f"Separating {index} of {total}: {source.name}"))
            self.messages.put(("log", f"\n[{index}/{total}] {source.name}"))
            self.messages.put(("progress", base))
            log_file.write(f"\n--- {source} ---\n")
            log_file.flush()
            cli_args = [
                str(source),
                "--model_filename",
                MODEL,
                "--output_format",
                "WAV",
                "--output_dir",
                str(destination),
                "--model_file_dir",
                str(APP_DIR / "models"),
                "--log_level",
                "info",
            ]
            if use_gpu:
                cli_args.append("--use_autocast")
            worker_log_path = self.run_log_path.with_name(
                f"{self.run_log_path.stem}_{index}.worker.log"
            )
            if getattr(sys, "frozen", False):
                worker_log_path.write_text("", encoding="utf-8")
                command = [sys.executable, "--nistem-worker", str(worker_log_path), *cli_args]
            else:
                command = [
                    str(python),
                    "-c",
                    "from audio_separator.utils.cli import main; main()",
                    *cli_args,
                ]
            try:
                self.process = subprocess.Popen(
                    command,
                    cwd=APP_DIR,
                    stdout=subprocess.DEVNULL if getattr(sys, "frozen", False) else subprocess.PIPE,
                    stderr=subprocess.DEVNULL if getattr(sys, "frozen", False) else subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    env={
                        **os.environ,
                        "PYTHONUTF8": "1",
                        "PATH": str(runtime_dir) + os.pathsep + os.environ.get("PATH", ""),
                    },
                )
                if getattr(sys, "frozen", False):
                    with worker_log_path.open("r", encoding="utf-8", errors="replace") as worker_log:
                        while True:
                            line = worker_log.readline()
                            if line:
                                line = line.strip()
                                if line:
                                    log_file.write(line + "\n")
                                    log_file.flush()
                                    self._emit_log(line, base, total)
                            elif self.process.poll() is not None:
                                break
                            else:
                                time.sleep(0.15)
                else:
                    assert self.process.stdout is not None
                    for line in self.process.stdout:
                        line = line.strip()
                        if line:
                            log_file.write(line + "\n")
                            log_file.flush()
                            self._emit_log(line, base, total)
                result = self.process.wait()
                self.process = None
                if worker_log_path.exists():
                    worker_log_path.unlink()
                if result == 0:
                    completed.append(destination)
                    self.file_durations.append(time.monotonic() - self.file_start_time)
                elif self.cancel_requested:
                    break
                else:
                    failures.append(f"{source.name} (exit code {result})")
                    self.messages.put(("log", f"Failed with exit code {result}."))
            except OSError as error:
                self.process = None
                failures.append(f"{source.name}: {error}")
                log_file.write(f"Process error: {error}\n")
                log_file.flush()
                self.messages.put(("log", f"Process error: {error}"))

        log_file.close()
        failures_text = "\n".join(failures)
        self.messages.put(
            ("done", f"{len(completed)}|{failures_text}|{self.cancel_requested}|{self.run_log_path}")
        )

    def _cancel(self) -> None:
        self.cancel_requested = True
        if self.process is not None:
            self.process.terminate()
        self.status_var.set("Stopping…")
        self.cancel_button.configure(state="disabled")

    def _emit_log(self, line: str, base: float, total: int) -> None:
        self.messages.put(("log", line))
        pct = self._parse_percent(line)
        if pct is not None:
            self.messages.put(("progress", min(100.0, base + pct / total)))

    @staticmethod
    def _parse_percent(line: str) -> int | None:
        match = re.search(r"\b(\d{1,3})\s*%", line)
        if match:
            value = int(match.group(1))
            if 0 <= value <= 100:
                return value
        return None

    @staticmethod
    def _format_seconds(seconds: float) -> str:
        seconds = max(0, int(seconds))
        minutes, secs = divmod(seconds, 60)
        return f"{minutes}:{secs:02d}"

    def _refresh_progress_detail(self) -> None:
        elapsed = time.monotonic() - self.start_time if self.start_time else 0.0
        fraction = self.progress_var.get() / 100.0
        parts = [f"Elapsed {self._format_seconds(elapsed)}"]
        if 0.0 < fraction < 1.0:
            remaining = elapsed / fraction - elapsed
            parts.append(f"ETA {self._format_seconds(remaining)}")
        self.progress_detail_var.set(" • ".join(parts))

    def _poll_messages(self) -> None:
        try:
            while True:
                kind, value = self.messages.get_nowait()
                if kind == "status":
                    self.status_var.set(value)
                    self._refresh_progress_detail()
                elif kind == "progress":
                    self.progress_var.set(float(value))
                    self._refresh_progress_detail()
                elif kind == "log":
                    self._append_activity(value)
                elif kind == "error":
                    self._set_busy(False)
                    messagebox.showerror("Setup required", value)
                elif kind == "done":
                    count_text, failed_text, cancelled_text, log_path = value.split("|", 3)
                    count = int(count_text)
                    failed = failed_text.splitlines() if failed_text else []
                    cancelled = cancelled_text == "True"
                    self.progress_var.set(100.0)
                    self.progress_detail_var.set(
                        f"Elapsed {self._format_seconds(time.monotonic() - self.start_time)}"
                    )
                    self._set_busy(False)
                    self.cancel_requested = False
                    self.log_button.configure(state="normal")
                    if failed:
                        summary = f"Separated {count} file(s). {len(failed)} file(s) had errors."
                        self.status_var.set("Finished with errors. See Activity for details.")
                        self._append_activity("\n" + summary)
                        self._append_activity(f"Full log: {log_path}")
                        messagebox.showwarning(
                            "Separation finished with errors",
                            summary + f"\n\nOpen run log for details:\n{log_path}",
                        )
                    elif cancelled:
                        self.status_var.set(f"Cancelled. {count} completed file(s) were saved.")
                        self._append_activity(self.status_var.get())
                    else:
                        self.status_var.set(f"Done. {count} file(s) separated.")
                        self._append_activity(f"\n{self.status_var.get()} Output: {self.output_var.get()}")
                        if count:
                            messagebox.showinfo(
                                "Separation complete",
                                f"Separated {count} file(s). WAV stems are in per-song folders under:\n\n"
                                f"{self.output_var.get()}",
                            )
        except queue.Empty:
            pass
        self.after(100, self._poll_messages)

    def _open_output(self) -> None:
        path = Path(self.output_var.get()).expanduser()
        try:
            path.mkdir(parents=True, exist_ok=True)
            os.startfile(path)  # type: ignore[attr-defined]
        except OSError as error:
            messagebox.showerror("Cannot open output folder", str(error))

    def _open_log(self) -> None:
        if self.run_log_path and self.run_log_path.exists():
            try:
                os.startfile(self.run_log_path)  # type: ignore[attr-defined]
            except OSError as error:
                messagebox.showerror("Cannot open run log", str(error))

    def _close(self) -> None:
        if self.process is not None:
            if not messagebox.askyesno("Separation running", "Stop separation and close NiSTEM?"):
                return
            self.cancel_requested = True
            self.process.terminate()
        self.destroy()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--nistem-worker":
        worker_log_path = Path(sys.argv[2])
        worker_log_path.parent.mkdir(parents=True, exist_ok=True)
        with worker_log_path.open("w", encoding="utf-8", buffering=1) as worker_log:
            sys.stdout = worker_log
            sys.stderr = worker_log
            sys.argv = ["audio-separator", *sys.argv[3:]]
            try:
                from audio_separator.utils.cli import main

                main()
            except BaseException:
                traceback.print_exc()
                raise
    else:
        NiSTEMApp().mainloop()
