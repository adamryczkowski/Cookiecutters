#!/usr/bin/env python3
"""Post-generation hook for streamlit-component template.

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
            ".pre-commit-config.yaml",
            "pyproject.toml",
            "mise.toml",
            "environment.yml",
            ".project-config",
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


def format_justfile(root: Path) -> str:
    """Format the justfile using 'just --dump'."""
    justfile = root / "justfile"
    if not justfile.exists():
        return "format justfile: SKIPPED (not found)"

    code, output = run(["just", "--justfile", str(justfile), "--dump"])
    if code != 0:
        return f"format justfile: FAILED: {output}"

    try:
        justfile.write_text(output + "\n", encoding="utf-8")
        return "format justfile: OK"
    except Exception as e:  # noqa: BLE001
        return f"format justfile: FAILED: {e}"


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


def remove_directories(root: Path, directories: list[str]) -> list[str]:
    """Remove specified directories from the project."""
    messages: list[str] = []
    for dir_path in directories:
        full_path = root / dir_path
        if full_path.exists() and full_path.is_dir():
            try:
                shutil.rmtree(full_path)
                messages.append(f"Removed directory: {dir_path}")
            except Exception as e:  # noqa: BLE001
                messages.append(f"Failed to remove directory {dir_path}: {e}")
    return messages


# =============================================================================
# Main hook logic
# =============================================================================


def main() -> None:
    root = Path.cwd()
    logger = PostGenLogger(root)

    # Ensure trailing newlines in generated files
    messages = ensure_trailing_newlines(root)
    logger.log_all(messages)

    # Handle optional mamba feature
    use_mamba = "{{ cookiecutter._use_mamba }}"
    if use_mamba.lower() not in ("y", "yes", "true", "1"):
        mamba_files = [
            "environment.yml",
            "scripts/mamba-ensure.sh",
        ]
        messages = remove_files(root, mamba_files)
        logger.log_all(messages)

    # Handle optional mise feature
    use_mise = "{{ cookiecutter._use_mise }}"
    if use_mise.lower() not in ("y", "yes", "true", "1"):
        mise_files = [
            "mise.toml",
            "scripts/mise-ensure.sh",
        ]
        messages = remove_files(root, mise_files)
        logger.log_all(messages)

    # Handle optional spack feature
    use_spack = "{{ cookiecutter._use_spack }}"
    if use_spack.lower() not in ("y", "yes", "true", "1"):
        spack_files = [
            "spack.yaml",
            "scripts/spack-ensure.sh",
        ]
        messages = remove_files(root, spack_files)
        logger.log_all(messages)

    # Handle optional direnv feature
    use_direnv = "{{ cookiecutter._use_direnv }}"
    if use_direnv.lower() not in ("y", "yes", "true", "1"):
        # Remove .envrc if direnv is not enabled
        messages = remove_files(root, [".envrc"])
        logger.log_all(messages)
    else:
        logger.log("direnv: .envrc included for automatic environment activation")

    # Handle optional visual tests feature
    include_visual_tests = "{{ cookiecutter.include_visual_tests }}"
    if include_visual_tests.lower() not in ("y", "yes", "true", "1"):
        messages = remove_directories(root, ["visual_tests"])
        logger.log_all(messages)

    # Handle optional animation tests feature
    include_animation_tests = "{{ cookiecutter.include_animation_tests }}"
    if include_animation_tests.lower() not in ("y", "yes", "true", "1"):
        messages = remove_directories(root, ["animation_tests"])
        logger.log_all(messages)

    # Format justfile (must be done before git init to avoid dirty state)
    message = format_justfile(root)
    logger.log(message)

    # Initialize git repository (skipped in monorepo context)
    success, message = git_init(root)
    logger.log(message)

    # Make scripts executable
    messages = ensure_executable_scripts(root)
    logger.log_all(messages)

    # Add next steps
    logger.add_next_steps([
        "just setup      # install deps, install pre-commit hooks",
        "just dev        # start development (frontend + app)",
        "just test       # run all tests",
        "just validate   # run pre-commit hooks on all files",
        "just build      # build frontend and package",
    ])

    # Write log file
    logger.write()


if __name__ == "__main__":
    main()
