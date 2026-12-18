"""Single-container process supervisor for Hugging Face Spaces (FastAPI + NiceGUI)."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent


def _wait_for_backend(health_url: str, backend_proc: subprocess.Popen[bytes], timeout_seconds: float = 30.0) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if backend_proc.poll() is not None:
            raise RuntimeError(f"FastAPI backend exited early with code {backend_proc.returncode}.")
        try:
            with urllib.request.urlopen(health_url, timeout=1.5) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.3)
    raise RuntimeError(f"FastAPI backend did not respond on {health_url} within {timeout_seconds:.0f}s.")


def main() -> int:
    api_host = "127.0.0.1"
    api_port = os.getenv("API_PORT", "8000")
    web_host = os.getenv("WEB_HOST", "0.0.0.0")
    web_port = os.getenv("PORT", os.getenv("WEB_PORT", "7860"))

    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{APP_DIR}{os.pathsep}{existing_pp}" if existing_pp else str(APP_DIR)
    env["WEB_HOST"] = web_host
    env["WEB_PORT"] = str(web_port)
    env["API_BASE_URL"] = f"http://{api_host}:{api_port}"
    env.setdefault("API_TIMEOUT_SECONDS", "20")

    backend_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.main:app",
        "--app-dir",
        str(APP_DIR),
        "--host",
        api_host,
        "--port",
        str(api_port),
        "--no-access-log",
    ]
    frontend_cmd = [sys.executable, "-m", "frontend.main"]

    backend_proc = subprocess.Popen(backend_cmd, env=env)
    frontend_proc: subprocess.Popen[bytes] | None = None

    def _shutdown(_signum: int | None = None, _frame: object | None = None) -> None:
        for proc in (frontend_proc, backend_proc):
            if proc is not None and proc.poll() is None:
                proc.terminate()
        for proc in (frontend_proc, backend_proc):
            if proc is not None and proc.poll() is None:
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    try:
        _wait_for_backend(f"http://{api_host}:{api_port}/api/health", backend_proc)
        frontend_proc = subprocess.Popen(frontend_cmd, env=env)

        while True:
            b_rc = backend_proc.poll()
            f_rc = frontend_proc.poll()
            if b_rc is not None:
                _shutdown()
                return b_rc or 1
            if f_rc is not None:
                _shutdown()
                return f_rc
            time.sleep(0.5)
    finally:
        _shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
