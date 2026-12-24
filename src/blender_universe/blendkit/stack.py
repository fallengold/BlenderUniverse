from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import IO

import httpx


@dataclass(frozen=True)
class StackConfig:
    client_bin: Path
    download_root: Path
    state_dir: Path
    port: int
    server_url: str
    proxy_which: str
    start_timeout: float
    log_path: Path | None
    system_id: str | None

    @classmethod
    def from_environment(cls) -> StackConfig:
        client_value = os.environ.get("BLENDKIT_CLIENT_BIN")
        root_value = os.environ.get("BLENDKIT_DOWNLOAD_ROOT")
        if not client_value:
            raise ValueError("BLENDKIT_CLIENT_BIN is required")
        if not root_value:
            raise ValueError("BLENDKIT_DOWNLOAD_ROOT is required")
        client_bin = Path(client_value).expanduser()
        download_root = Path(root_value).expanduser()
        if not client_bin.is_absolute() or not download_root.is_absolute():
            raise ValueError("BLENDKIT_CLIENT_BIN and BLENDKIT_DOWNLOAD_ROOT must be absolute")
        client_bin = client_bin.resolve()
        download_root = download_root.resolve()
        if not client_bin.is_file() or not os.access(client_bin, os.X_OK):
            raise ValueError("BLENDKIT_CLIENT_BIN must be an executable file")
        port = int(os.environ.get("BLENDKIT_CLIENT_PORT", "62485"))
        if not 1 <= port <= 65535:
            raise ValueError("BLENDKIT_CLIENT_PORT is invalid")
        state_value = os.environ.get("BLENDKIT_CLIENT_STATE_DIR")
        state_dir = (
            Path(state_value).expanduser() if state_value else download_root / ".client-state"
        )
        if not state_dir.is_absolute():
            raise ValueError("BLENDKIT_CLIENT_STATE_DIR must be absolute")
        log_value = os.environ.get("BLENDKIT_CLIENT_LOG")
        log_path = Path(log_value).expanduser() if log_value else None
        if log_path is not None and not log_path.is_absolute():
            raise ValueError("BLENDKIT_CLIENT_LOG must be absolute")
        return cls(
            client_bin=client_bin,
            download_root=download_root,
            state_dir=state_dir.resolve(),
            port=port,
            server_url=os.environ.get("BLENDKIT_SERVER", "https://www.blendkit.com"),
            proxy_which=os.environ.get("BLENDKIT_PROXY_WHICH", "SYSTEM"),
            start_timeout=float(os.environ.get("BLENDKIT_CLIENT_START_TIMEOUT", "15")),
            log_path=log_path.resolve() if log_path else None,
            system_id=os.environ.get("BLENDKIT_SYSTEM_ID") or None,
        )

    @property
    def client_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def command(self) -> list[str]:
        command = [
            str(self.client_bin),
            "-port",
            str(self.port),
            "-server",
            self.server_url,
            "-proxy_which",
            self.proxy_which,
            "-software",
            "blendkit-asset-service",
            "-version",
            "0.1.0",
            "-pid",
            str(os.getpid()),
        ]
        if self.system_id:
            command.extend(("-system_id", self.system_id))
        return command


class ClientProcess:
    def __init__(self, config: StackConfig) -> None:
        self.config = config
        self.process: subprocess.Popen | None = None
        self._stopping = threading.Event()
        self._log: IO | None = None
        self._monitor_thread: threading.Thread | None = None

    def start(self) -> None:
        self.config.download_root.mkdir(parents=True, exist_ok=True)
        self.config.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        child_env = os.environ.copy()
        child_env["BLENDKIT_CLIENT_CONFIG"] = str(
            self.config.state_dir / "blendkit-client-config.json"
        )
        child_env["BLENDKIT_CLIENT_SETTINGS"] = str(
            self.config.state_dir / "blendkit-client-settings.json"
        )
        target: IO = sys.stderr
        if self.config.log_path is not None:
            self.config.log_path.parent.mkdir(parents=True, exist_ok=True)
            self._log = self.config.log_path.open("a", encoding="utf-8")
            target = self._log
        self.process = subprocess.Popen(
            self.config.command(),
            cwd=self.config.state_dir,
            env=child_env,
            stdin=subprocess.DEVNULL,
            stdout=target,
            stderr=target,
            close_fds=os.name != "nt",
        )
        self._wait_ready(self.process)
        self._monitor_thread = threading.Thread(target=self._monitor, daemon=True)
        self._monitor_thread.start()

    def _wait_ready(self, process: subprocess.Popen) -> None:
        deadline = time.monotonic() + self.config.start_timeout
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(
                    f"bk_client exited during startup with code {process.returncode}"
                )
            try:
                response = httpx.get(f"{self.config.client_url}/", timeout=0.5)
                if response.status_code < 500:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.1)
        raise RuntimeError("bk_client did not become ready before startup timeout")

    def _monitor(self) -> None:
        assert self.process is not None
        return_code = self.process.wait()
        time.sleep(0.5)
        if not self._stopping.is_set():
            print(f"bk_client exited unexpectedly with code {return_code}", file=sys.stderr)
            os.kill(os.getpid(), signal.SIGTERM)

    def close(self) -> None:
        self._stopping.set()
        process = self.process
        if process is not None and process.poll() is None:
            try:
                httpx.post(f"{self.config.client_url}/shutdown", timeout=1)
            except httpx.HTTPError:
                pass
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=2)
        if self._monitor_thread is not None:
            self._monitor_thread.join(timeout=3)
        if self._log is not None:
            self._log.close()


def main() -> None:
    try:
        config = StackConfig.from_environment()
    except (OSError, TypeError, ValueError) as exc:
        print(f"blendkit-stack configuration error: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
    os.environ["BLENDKIT_CLIENT_URL"] = config.client_url
    supervisor = ClientProcess(config)
    try:
        supervisor.start()
        from .server import main as server_main

        server_main()
    finally:
        supervisor.close()


if __name__ == "__main__":
    main()
