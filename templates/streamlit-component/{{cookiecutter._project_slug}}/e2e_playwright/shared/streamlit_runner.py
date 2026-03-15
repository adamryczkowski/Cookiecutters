"""Streamlit application runner for E2E tests."""

from __future__ import annotations

import contextlib
import socket
import subprocess
import sys
import tempfile
import time
from typing import TYPE_CHECKING

import requests

if TYPE_CHECKING:
    from pathlib import Path
    from typing import IO


def _find_free_port() -> int:
    """Find and return a free port on the local machine."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        return int(s.getsockname()[1])


class StreamlitRunner:
    """Context manager for running a Streamlit app during E2E tests."""

    def __init__(
        self,
        script_path: Path,
        *,
        server_port: int | None = None,
        startup_timeout: int = 30,
    ) -> None:
        self._script_path = script_path
        self._server_port = server_port
        self._startup_timeout = startup_timeout
        self._process: subprocess.Popen[str] | None = None
        self._stdout_file: IO[str] | None = None

    @property
    def server_port(self) -> int:
        if self._server_port is None:
            msg = "Server port not set - call start() first"
            raise RuntimeError(msg)
        return self._server_port

    @property
    def server_url(self) -> str:
        return f"http://localhost:{self.server_port}"

    def __enter__(self) -> StreamlitRunner:
        self.start()
        return self

    def __exit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_val: BaseException | None,
        _exc_tb: object,
    ) -> None:
        self.stop()

    def start(self) -> None:
        """Start the Streamlit server."""
        if self._server_port is None:
            self._server_port = _find_free_port()

        self._stdout_file = tempfile.TemporaryFile(mode="w+")  # noqa: SIM115
        self._process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                str(self._script_path),
                f"--server.port={self._server_port}",
                "--server.headless=true",
                "--browser.gatherUsageStats=false",
                "--global.developmentMode=false",
            ],
            stdout=self._stdout_file,
            stderr=subprocess.STDOUT,
            text=True,
        )

        if not self._wait_for_server():
            self.stop()
            msg = f"Streamlit server failed to start within {self._startup_timeout}s"
            raise RuntimeError(msg)

    def stop(self) -> None:
        """Stop the Streamlit server."""
        if self._process is not None:
            self._process.terminate()
            self._process.wait(timeout=10)
            self._process = None

        if self._stdout_file is not None:
            self._stdout_file.close()
            self._stdout_file = None

    def _wait_for_server(self) -> bool:
        """Wait for the Streamlit server to become ready."""
        health_url = f"{self.server_url}/_stcore/health"
        start_time = time.time()

        with requests.Session() as session:
            while time.time() - start_time < self._startup_timeout:
                with contextlib.suppress(requests.RequestException):
                    response = session.get(health_url, timeout=2)
                    if response.text == "ok":
                        return True
                time.sleep(0.5)

        return False
