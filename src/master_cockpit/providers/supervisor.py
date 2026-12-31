import os
import signal
import subprocess
import threading
from pathlib import Path


class LlamaProcessSupervisor:
    """Owns the llama-server child process for the lifetime of the Cockpit."""

    def __init__(self, binary: str, context_size: int = 32768):
        self.binary = binary
        self.context_size = context_size
        self._process: subprocess.Popen | None = None
        self._lock = threading.Lock()
        self._log_handle = None

    def activate(self, model_path: str | None, runtime_args: list[str], context_size: int | None = None) -> None:
        if not model_path:
            raise ValueError("model_path is required for llama.cpp activation")
        if not Path(model_path).is_file():
            raise ValueError(f"model file not found: {model_path}")
        with self._lock:
            if self._process and self._process.poll() is None:
                self._process.send_signal(signal.SIGTERM)
                try:
                    self._process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    self._process.kill()
                    self._process.wait(timeout=5)
            effective_context = context_size or self.context_size
            clean_args = []
            skip_next = False
            for arg in runtime_args:
                if skip_next:
                    skip_next = False
                    continue
                if arg in ("--ctx-size", "-c"):
                    skip_next = True
                    continue
                if arg.startswith("--ctx-size="):
                    continue
                clean_args.append(arg)
            command = [self.binary, "--model", model_path, "--ctx-size", str(effective_context), *clean_args]
            Path("data").mkdir(parents=True, exist_ok=True)
            if self._log_handle:
                self._log_handle.close()
            self._log_handle = open("data/llama-cpp.log", "a", encoding="utf-8")
            self._log_handle.write(f"\n=== starting: {' '.join(command)} ===\n")
            self._log_handle.flush()
            self._process = subprocess.Popen(command, start_new_session=True,
                                             stdout=self._log_handle, stderr=subprocess.STDOUT)
