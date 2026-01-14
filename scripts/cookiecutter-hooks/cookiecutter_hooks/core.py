"""Core utilities for cookiecutter post-generation hooks."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


def is_monorepo_context() -> bool:
    """Check if running in monorepo-builder context.

    When MONOREPO_BUILDER=1 is set, the template is being generated
    as a subproject within a monorepo. In this case, git init should
    be skipped because the monorepo has its own git repository.
    """
    return os.environ.get("MONOREPO_BUILDER") == "1"


def run(cmd: list[str], env: dict[str, str] | None = None) -> tuple[int, str]:
    """Run a command and return (returncode, combined output).

    Args:
        cmd: Command and arguments as a list of strings.
        env: Optional environment variables to add to the current environment.

    Returns:
        Tuple of (return_code, combined_stdout_stderr).
    """
    try:
        run_env = None
        if env:
            run_env = os.environ.copy()
            run_env.update(env)

        p = subprocess.run(
            cmd, check=False, capture_output=True, text=True, env=run_env
        )
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        return p.returncode, "\n".join(x for x in [out, err] if x)
    except Exception as e:  # noqa: BLE001
        return 1, str(e)


def ensure_trailing_newlines(root: Path, files: list[str] | None = None) -> list[str]:
    """Ensure specified files have exactly one trailing newline.

    Args:
        root: Root directory of the project.
        files: List of file paths relative to root. If None, uses common defaults.

    Returns:
        List of messages describing modifications made.
    """
    messages: list[str] = []

    if files is None:
        files = [
            "justfile",
            "spack.yaml",
            ".pre-commit-config.yaml",
            "Cargo.toml",
            "pyproject.toml",
        ]

    for filename in files:
        f = root / filename
        if not f.exists():
            continue

        content = f.read_bytes()
        if not content:
            continue

        if not content.endswith(b"\n"):
            f.write_bytes(content + b"\n")
            messages.append(f"Added trailing newline: {f.name}")
        elif content.endswith(b"\n\n"):
            while content.endswith(b"\n\n"):
                content = content[:-1]
            f.write_bytes(content)
            messages.append(f"Removed extra trailing newlines: {f.name}")

    return messages
