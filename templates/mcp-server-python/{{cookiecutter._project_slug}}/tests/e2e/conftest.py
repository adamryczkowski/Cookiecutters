"""Pytest configuration and shared fixtures for e2e tests.

This module provides fixtures for end-to-end testing of the MCP server,
including server startup, client connections, and test workspace management.

E2E tests verify complete workflows from client connection to result verification,
testing the server as a whole rather than individual components.
"""

import subprocess
import time
from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest


@pytest.fixture(scope="session")
def e2e_fixtures_dir() -> Path:
    """Return the path to the e2e test fixtures directory.

    Returns:
        Path to the fixtures/e2e directory.
    """
    fixtures_dir = Path(__file__).parent.parent / "fixtures" / "e2e"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    return fixtures_dir


@pytest.fixture
def temp_workspace(tmp_path: Path) -> Path:
    """Create a temporary workspace for e2e tests.

    Returns:
        Path to the temporary workspace directory.
    """
    workspace = tmp_path / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    return workspace


@pytest.fixture(scope="session")
def http_server_port() -> int:
    """Return a port number for the HTTP server.

    Uses a fixed port for session-scoped tests.
    In CI environments, consider using a dynamic port allocation.

    Returns:
        Port number for the HTTP server.
    """
    return {{ cookiecutter.mcp_server_port }}


@pytest.fixture(scope="function")
def http_server(
    http_server_port: int,
) -> Generator[dict[str, Any], None, None]:
    """Start MCP server with streamable-http transport for e2e tests.

    This fixture starts the server in a subprocess and waits for it to be ready.
    The server is terminated after the test completes.

    Args:
        http_server_port: Port number for the HTTP server.

    Yields:
        Dictionary with server connection information including:
        - host: Server hostname
        - port: Server port number
        - url: Full server URL
        - process: The subprocess.Popen object

    Raises:
        RuntimeError: If the server fails to start.
    """
    # Start server in background
    proc = subprocess.Popen(
        [
            "poetry",
            "run",
            "{{ cookiecutter._project_slug }}",
            "serve",
            "--transport",
            "streamable-http",
            "--port",
            str(http_server_port),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=Path(__file__).parent.parent.parent,
    )

    # Wait for server to be ready
    time.sleep(2)

    # Check if server started successfully
    if proc.poll() is not None:
        stdout, stderr = proc.communicate()
        raise RuntimeError(
            f"Server failed to start:\nstdout: {stdout.decode()}\nstderr: {stderr.decode()}"
        )

    yield {
        "host": "localhost",
        "port": http_server_port,
        "url": f"http://localhost:{http_server_port}",
        "process": proc,
    }

    # Cleanup
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


@pytest.fixture
def cli_runner():
    """Create a Click CLI test runner.

    Returns:
        CliRunner instance for testing CLI commands.
    """
    from click.testing import CliRunner

    return CliRunner()


# =============================================================================
# Sample Data Fixtures
# =============================================================================


@pytest.fixture
def sample_names() -> list[str]:
    """Provide sample names for testing the hello tool.

    Returns:
        List of sample names.
    """
    return ["Alice", "Bob", "Charlie", "世界", "مرحبا"]


@pytest.fixture
def sample_number_pairs() -> list[tuple[float, float, float]]:
    """Provide sample number pairs for testing the add_numbers tool.

    Returns:
        List of tuples (a, b, expected_sum).
    """
    return [
        (1, 2, 3),
        (0, 0, 0),
        (-1, 1, 0),
        (3.14, 2.86, 6.0),
        (1000000, 1, 1000001),
    ]


@pytest.fixture
def sample_messages() -> list[dict[str, Any]]:
    """Provide sample messages for testing the echo tool.

    Returns:
        List of dictionaries with message and uppercase flag.
    """
    return [
        {"message": "Hello, World!", "uppercase": False, "expected": "Hello, World!"},
        {"message": "Hello, World!", "uppercase": True, "expected": "HELLO, WORLD!"},
        {"message": "test", "uppercase": False, "expected": "test"},
        {"message": "MCP Server", "uppercase": True, "expected": "MCP SERVER"},
    ]
