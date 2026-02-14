#!/usr/bin/env python3
"""Post-generation hook for nanobind-cpp23-poetry template.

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


def run(cmd: list[str], env: dict[str, str] | None = None) -> tuple[int, str]:
    """Run a command and return (returncode, combined output)."""
    try:
        run_env = None
        if env:
            run_env = os.environ.copy()
            run_env.update(env)
        p = subprocess.run(cmd, check=False, capture_output=True, text=True, env=run_env)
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
            "CMakeLists.txt",
            "conanfile.txt",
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
            # nanobind-cpp23-poetry/ -> templates/ -> Cookiecutters/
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


def main() -> None:
    root = Path.cwd()
    logger = PostGenLogger(root)

    # Get template path from cookiecutter context
    # _repo_dir is automatically provided by cookiecutter (internal variable)
    template_path = "{{ cookiecutter._repo_dir }}"

    # Ensure trailing newlines in generated files
    messages = ensure_trailing_newlines(root)
    logger.log_all(messages)

    # Handle optional direnv feature
    use_direnv = "{{ cookiecutter._use_direnv }}"
    if use_direnv.lower() not in ("y", "yes", "true", "1"):
        # Remove .envrc if direnv is not enabled
        messages = remove_files(root, [".envrc"])
        logger.log_all(messages)
    else:
        logger.log("direnv: .envrc included for automatic environment activation")

    # Copy shared scripts from central location
    shared_scripts = ["check-remote-ahead.sh", "run-in-env.sh"]
    copy_shared_scripts(root, shared_scripts, template_path, logger)

    # Initialize git repository (skipped in monorepo context)
    success, message = git_init(root)
    logger.log(message)

    # Make shell scripts executable for shebang linters and DX
    messages = ensure_executable_scripts(root)
    logger.log_all(messages)

    # Check if spack-ensure.sh exists
    spack_ensure = root / "scripts" / "spack-ensure.sh"
    if spack_ensure.exists():
        logger.log("spack-ensure.sh found; will be run by 'just setup'")
    else:
        logger.log("WARNING: spack-ensure.sh not found")

    # Disable keyring to prevent hangs when D-Bus/SecretService is unavailable
    # See: https://github.com/python-poetry/poetry/issues/9416
    poetry_env = {"PYTHON_KEYRING_BACKEND": "keyring.backends.null.Keyring"}

    if shutil.which("poetry") is not None:
        code_pi, out_pi = run(["poetry", "install"], env=poetry_env)
        logger.log(f"poetry install: {'OK' if code_pi == 0 else 'FAILED'}")
        if out_pi:
            logger.log(out_pi)
    else:
        logger.log("poetry not found; skipped 'poetry install'")

    # Install pre-commit hooks if available
    if shutil.which("pre-commit") is not None:
        code_pc, out_pc = run(["pre-commit", "install"])
        logger.log(f"pre-commit install: {'OK' if code_pc == 0 else 'FAILED'}")
        if out_pc:
            logger.log(out_pc)
    else:
        logger.log("pre-commit not found; skipped 'pre-commit install'")

    # Add next steps
    logger.add_next_steps([
        "just setup              # provision Spack env (Python, GCC, LLVM, CMake, Ninja) + Poetry deps + hooks",
        "just build-bindings     # build editable nanobind extension",
        "just test-py            # run Python tests",
        "just cpp-test           # run C++ tests (Debug)",
        "just coverage-all       # C++ and Python coverage reports",
        "just validate           # run pre-commit hooks on all files",
    ])

    # Write log file
    logger.write()


if __name__ == "__main__":
    main()
