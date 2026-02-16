"""Synchronous subprocess utilities.

This module provides simple, reliable subprocess execution without asyncio.
All functions use subprocess.run() which has no cleanup issues.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass, field


@dataclass
class CommandResult:
    """Result of a subprocess command."""

    stdout: str
    stderr: str
    returncode: int
    timed_out: bool = field(default=False)


def run_command(
    *args: str,
    timeout: float = 30.0,
    capture_output: bool = True,
    env: dict[str, str] | None = None,
) -> CommandResult:
    """Run a command synchronously with timeout.

    Uses subprocess.run() which has no cleanup issues.

    Args:
        *args: Command and arguments
        timeout: Maximum time in seconds (default 30)
        capture_output: Whether to capture stdout/stderr (default True)
        env: Additional environment variables (merged with os.environ)

    Returns:
        CommandResult with output and status
    """
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)

    try:
        result = subprocess.run(
            args,
            capture_output=capture_output,
            timeout=timeout,
            env=merged_env,
            text=True,
        )
        return CommandResult(
            stdout=result.stdout or "",
            stderr=result.stderr or "",
            returncode=result.returncode,
            timed_out=False,
        )
    except subprocess.TimeoutExpired:
        return CommandResult(
            stdout="",
            stderr=f"Command timed out after {timeout} seconds",
            returncode=-1,
            timed_out=True,
        )
    except OSError:
        # Handles FileNotFoundError, PermissionError, and other OS errors
        return CommandResult(
            stdout="",
            stderr=f"Command not found: {args[0]}",
            returncode=-1,
            timed_out=False,
        )


def check_command_exists(command: str) -> bool:
    """Check if a command exists in PATH."""
    return shutil.which(command) is not None
