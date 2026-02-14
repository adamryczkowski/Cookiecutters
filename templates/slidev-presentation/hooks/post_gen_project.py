#!/usr/bin/env python3
"""Post-generation hook for slidev-presentation template.

This hook uses patterns from the cookiecutter_hooks library
(scripts/cookiecutter-hooks/) but is self-contained for portability.
"""

from __future__ import annotations

import os
import re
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
        files = ["justfile", ".pre-commit-config.yaml", "package.json"]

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


def remove_empty_dir(root: Path, dir_path: str) -> str | None:
    """Remove a directory if it's empty."""
    full_path = root / dir_path
    if full_path.exists() and full_path.is_dir():
        try:
            if not any(full_path.iterdir()):
                full_path.rmdir()
                return f"Removed empty directory: {dir_path}"
        except Exception as e:  # noqa: BLE001
            return f"Failed to remove directory {dir_path}: {e}"
    return None


def remove_shell_hooks_from_precommit(root: Path) -> list[str]:
    """Remove shfmt and shellcheck hooks from .pre-commit-config.yaml."""
    messages: list[str] = []
    precommit_file = root / ".pre-commit-config.yaml"
    if not precommit_file.exists():
        return messages

    content = precommit_file.read_text()

    # Remove the shfmt repo block
    shfmt_pattern = r"\n  # =+\n  # Shell/Bash\n  # =+\n  - repo: https://github\.com/scop/pre-commit-shfmt\n    rev: [^\n]+\n    hooks:\n      - id: shfmt\n"
    content = re.sub(shfmt_pattern, "\n", content)

    # Remove the shellcheck local hook
    shellcheck_pattern = r"      # ShellCheck \(local installation, no Docker\)\n      - id: shellcheck\n        name: ShellCheck \(local\)\n        entry: shellcheck\n        language: system\n        types: \[shell\]\n\n"
    content = re.sub(shellcheck_pattern, "", content)

    precommit_file.write_text(content)
    messages.append("Removed shfmt and shellcheck hooks (no shell scripts)")
    return messages


# =============================================================================
# Shared script copying
# =============================================================================


def get_shared_scripts_dir(template_path: str) -> Path | None:
    """Get the path to shared-scripts directory.

    Tries multiple methods to find the shared-scripts directory:
    1. COOKIECUTTER_REPO_ROOT environment variable (recommended)
    2. Template path from cookiecutter._repo_dir (if absolute)
    3. Search upward from original working directory

    Args:
        template_path: Path to the template directory (from cookiecutter._repo_dir)

    Returns None if not found (e.g., when running from installed package).
    """
    # Method 1: Use environment variable if set (most reliable)
    env_path = os.environ.get("COOKIECUTTER_REPO_ROOT")
    if env_path:
        shared_scripts = Path(env_path) / "scripts" / "shared-scripts"
        if shared_scripts.is_dir():
            return shared_scripts

    # Method 2: Try the template path if it's an absolute path
    # Note: We check if it starts with double-brace using chr() to avoid Jinja2 parsing
    jinja_start = chr(123) + chr(123)
    if template_path and not template_path.startswith(jinja_start) and template_path != ".":
        template_dir = Path(template_path)
        if template_dir.is_absolute():
            # slidev-presentation/ -> templates/ -> Cookiecutters/
            repo_root = template_dir.parent.parent
            shared_scripts = repo_root / "scripts" / "shared-scripts"
            if shared_scripts.is_dir():
                return shared_scripts

    # Method 3: Use OLDPWD if available (original directory before cookiecutter cd'd)
    oldpwd = os.environ.get("OLDPWD")
    if oldpwd:
        oldpwd_path = Path(oldpwd)
        for parent in [oldpwd_path] + list(oldpwd_path.parents):
            shared_scripts = parent / "scripts" / "shared-scripts"
            if shared_scripts.is_dir():
                return shared_scripts
            if parent == parent.parent:
                break

    return None


def copy_shared_scripts(
    root: Path,
    scripts: list[str],
    template_path: str,
    logger: PostGenLogger,
) -> None:
    """Copy shared scripts from the central shared-scripts directory."""
    shared_scripts_dir = get_shared_scripts_dir(template_path)
    if shared_scripts_dir is None:
        logger.log("shared-scripts: directory not found, skipping")
        return

    scripts_dir = root / "scripts"
    scripts_dir.mkdir(exist_ok=True)

    for script_name in scripts:
        src = shared_scripts_dir / script_name
        dst = scripts_dir / script_name
        if src.exists():
            try:
                dst.write_bytes(src.read_bytes())
                # Make executable
                current_mode = dst.stat().st_mode
                new_mode = current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
                dst.chmod(new_mode)
                logger.log(f"Copied shared script: {script_name}")
            except Exception as e:  # noqa: BLE001
                logger.log(f"Failed to copy {script_name}: {e}")
        else:
            logger.log(f"Shared script not found: {script_name}")


# =============================================================================
# Main hook logic
# =============================================================================


# Cookiecutter context - these are replaced by cookiecutter during generation
USE_SPACK = "{{ cookiecutter._use_spack }}"
TEMPLATE_PATH = "{{ cookiecutter._repo_dir }}"


def main() -> None:
    root = Path.cwd()
    logger = PostGenLogger(root)

    # Ensure trailing newlines in generated files
    messages = ensure_trailing_newlines(root)
    logger.log_all(messages)

    # Slidev uses either Spack OR mise for Node.js/pnpm management:
    # - _use_spack=true: Use Spack (keep spack.yaml, remove mise.toml)
    # - _use_spack=false: Use mise (keep mise.toml, remove spack.yaml)
    use_spack = USE_SPACK.lower() in ("true", "yes", "1")

    if use_spack:
        # Using Spack - remove mise.toml
        messages = remove_files(root, ["mise.toml"])
        logger.log_all(messages)
        # Copy shared scripts from central location (only when using Spack)
        copy_shared_scripts(root, ["check-remote-ahead.sh"], TEMPLATE_PATH, logger)
        logger.log("Using Spack for Node.js management")
    else:
        # Using mise - remove Spack files
        spack_files = [
            "spack.yaml",
            "scripts/spack-ensure.sh",
        ]
        messages = remove_files(root, spack_files)
        logger.log_all(messages)

        # Remove scripts directory if empty
        msg = remove_empty_dir(root, "scripts")
        if msg:
            logger.log(msg)
            # Also remove shell-related hooks from pre-commit config
            messages = remove_shell_hooks_from_precommit(root)
            logger.log_all(messages)

        logger.log("Using mise for Node.js management")

    # Initialize git repository (skipped in monorepo context)
    success, message = git_init(root)
    logger.log(message)

    # Make scripts executable (if any remain)
    messages = ensure_executable_scripts(root)
    logger.log_all(messages)

    # Add next steps
    logger.add_next_steps([
        "just setup      # install dependencies and pre-commit hooks",
        "just dev        # start development server",
        "just build      # build for production",
        "just validate   # run pre-commit hooks on all files",
    ])

    # Write log file
    logger.write()


if __name__ == "__main__":
    main()
