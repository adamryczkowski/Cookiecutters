#!/usr/bin/env python3
"""Post-generation hook for flutter-cpp-ffi template.

This hook uses patterns from the cookiecutter_hooks library
(scripts/cookiecutter-hooks/) but is self-contained for portability.
"""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
from pathlib import Path


# =============================================================================
# Core utilities (from cookiecutter_hooks.core)
# =============================================================================


def is_monorepo_context() -> bool:
    """Check if running in monorepo-builder context."""
    return os.environ.get("MONOREPO_BUILDER") == "1"


def run(cmd: list[str]) -> tuple[int, str]:
    """Run a command and return (returncode, combined output)."""
    try:
        p = subprocess.run(cmd, check=False, capture_output=True, text=True)
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        return p.returncode, "\n".join(x for x in [out, err] if x)
    except Exception as e:  # noqa: BLE001
        return 1, str(e)


def ensure_trailing_newlines(root: Path, files: list[str] | None = None) -> list[str]:
    """Ensure specified files have exactly one trailing newline."""
    messages: list[str] = []

    if files is None:
        files = [
            "justfile",
            "spack.yaml",
            "mise.toml",
            ".pre-commit-config.yaml",
            "pubspec.yaml",
            "CMakeLists.txt",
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


# =============================================================================
# Git utilities (from cookiecutter_hooks.git)
# =============================================================================


def git_init(root: Path) -> tuple[bool, str]:
    """Initialize a git repository if none exists."""
    if is_monorepo_context():
        return True, "git init: SKIPPED (monorepo context)"

    if (root / ".git").exists():
        return True, "git init: SKIPPED (already exists)"

    code, out = run(["git", "init", "-q"])
    if code == 0:
        return True, "git init: OK"
    return False, f"git init: FAILED: {out}"


def ensure_executable_scripts(
    root: Path,
    patterns: list[str] | None = None,
) -> list[str]:
    """Ensure shell scripts are executable."""
    messages: list[str] = []

    if patterns is None:
        patterns = ["scripts/*.sh"]

    for pattern in patterns:
        for p in sorted(root.glob(pattern)):
            try:
                current_mode = p.stat().st_mode
                new_mode = current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
                if current_mode != new_mode:
                    p.chmod(new_mode)
                    messages.append(f"chmod +x {p.relative_to(root)}: OK")
            except Exception as e:  # noqa: BLE001
                messages.append(f"chmod +x {p.relative_to(root)}: FAILED: {e}")

    return messages


# =============================================================================
# Logging utilities (from cookiecutter_hooks.logging)
# =============================================================================


class PostGenLogger:
    """Logger for post-generation hook operations."""

    def __init__(self, root: Path, log_filename: str = ".cookiecutter_postgen.log"):
        self._root = root
        self._log_path = root / log_filename
        self._messages: list[str] = []
        self._messages.append(f"post-gen at: {root}")

    def log(self, message: str) -> None:
        self._messages.append(message)

    def log_all(self, messages: list[str]) -> None:
        self._messages.extend(messages)

    def add_next_steps(self, steps: list[str]) -> None:
        self._messages.append("Next steps:")
        for i, step in enumerate(steps, 1):
            self._messages.append(f"  {i}) {step}")

    def write(self) -> bool:
        try:
            self._log_path.write_text("\n".join(self._messages) + "\n", encoding="utf-8")
            return True
        except Exception:  # noqa: BLE001
            return False


# =============================================================================
# Feature management (from cookiecutter_hooks.features)
# =============================================================================


def remove_files(root: Path, files: list[str]) -> list[str]:
    """Remove specified files from the project."""
    messages: list[str] = []
    for file_path in files:
        full_path = root / file_path
        if full_path.exists():
            try:
                full_path.unlink()
                messages.append(f"Removed: {file_path}")
            except Exception as e:  # noqa: BLE001
                messages.append(f"Failed to remove {file_path}: {e}")
    return messages


def remove_dir(root: Path, dir_path: str) -> str | None:
    """Remove a directory and its contents."""
    full_path = root / dir_path
    if full_path.exists() and full_path.is_dir():
        try:
            shutil.rmtree(full_path)
            return f"Removed directory: {dir_path}"
        except Exception as e:  # noqa: BLE001
            return f"Failed to remove directory {dir_path}: {e}"
    return None


# =============================================================================
# Flutter-specific utilities
# =============================================================================


def remove_go_router_files(root: Path) -> list[str]:
    """Remove go_router related files if not enabled."""
    messages: list[str] = []

    files_to_remove = [
        "lib/src/routing/app_router.dart",
    ]
    messages.extend(remove_files(root, files_to_remove))

    # Remove empty routing directory
    routing_dir = root / "lib/src/routing"
    if routing_dir.exists() and not any(routing_dir.iterdir()):
        try:
            routing_dir.rmdir()
            messages.append("Removed empty directory: lib/src/routing")
        except Exception as e:  # noqa: BLE001
            messages.append(f"Failed to remove lib/src/routing: {e}")

    return messages


def create_asset_directories(root: Path) -> list[str]:
    """Create asset directories for Flutter."""
    messages: list[str] = []
    asset_dirs = [
        "assets/images",
        "assets/icons",
        "assets/fonts",
    ]
    for d in asset_dirs:
        dir_path = root / d
        dir_path.mkdir(parents=True, exist_ok=True)
        # Create .gitkeep to preserve empty directories
        gitkeep = dir_path / ".gitkeep"
        gitkeep.touch()
    messages.append("Created asset directories")
    return messages


def create_test_directories(root: Path) -> list[str]:
    """Create test directories."""
    messages: list[str] = []
    test_dirs = [
        "test/unit",
        "test/widget",
        "golden_test",
        "integration_test",
    ]
    for d in test_dirs:
        dir_path = root / d
        dir_path.mkdir(parents=True, exist_ok=True)
        gitkeep = dir_path / ".gitkeep"
        gitkeep.touch()
    messages.append("Created test directories")
    return messages


# =============================================================================
# Main hook logic
# =============================================================================


# Cookiecutter context - these are replaced by cookiecutter during generation
USE_RIVERPOD = "{{ cookiecutter.use_riverpod }}"
USE_GO_ROUTER = "{{ cookiecutter.use_go_router }}"


def main() -> None:
    root = Path.cwd()
    logger = PostGenLogger(root)
    logger.log(f"use_riverpod: {USE_RIVERPOD}")
    logger.log(f"use_go_router: {USE_GO_ROUTER}")

    # Ensure trailing newlines in generated files
    messages = ensure_trailing_newlines(root)
    logger.log_all(messages)

    # Remove go_router files if not enabled
    if USE_GO_ROUTER.lower() not in ("y", "yes", "true", "1"):
        messages = remove_go_router_files(root)
        logger.log_all(messages)

    # Create asset directories
    messages = create_asset_directories(root)
    logger.log_all(messages)

    # Create test directories
    messages = create_test_directories(root)
    logger.log_all(messages)

    # Make scripts executable
    messages = ensure_executable_scripts(root)
    logger.log_all(messages)

    # Initialize git repository (skipped in monorepo context)
    success, message = git_init(root)
    logger.log(message)

    # Add next steps
    logger.add_next_steps([
        "just setup         # Install dependencies and pre-commit hooks",
        "just build-native  # Build native C++ library",
        "just run           # Run the app",
        "just test          # Run tests",
        "just validate      # Run pre-commit hooks",
    ])

    # Write log file
    logger.write()


if __name__ == "__main__":
    main()
