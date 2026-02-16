"""Utility functions for cookiecutter hooks.

Provides safe file operations with error handling and logging support.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path


def remove_file_safe(path: Path) -> tuple[bool, str]:
    """Remove file with error handling.

    Args:
        path: Path to file to remove

    Returns:
        Tuple of (success, message)
    """
    if not path.exists():
        return True, f"File does not exist (skipped): {path}"

    try:
        path.unlink()
        return True, f"Removed file: {path}"
    except Exception as e:
        return False, f"Failed to remove file {path}: {e}"


def remove_directory_safe(path: Path) -> tuple[bool, str]:
    """Remove directory recursively with error handling.

    Args:
        path: Path to directory to remove

    Returns:
        Tuple of (success, message)
    """
    if not path.exists():
        return True, f"Directory does not exist (skipped): {path}"

    try:
        shutil.rmtree(path)
        return True, f"Removed directory: {path}"
    except Exception as e:
        return False, f"Failed to remove directory {path}: {e}"


def create_directory_safe(path: Path, add_gitkeep: bool = False) -> tuple[bool, str]:
    """Create directory with parents, optionally add .gitkeep file.

    Args:
        path: Directory path to create
        add_gitkeep: If True, create a .gitkeep file in the directory

    Returns:
        Tuple of (success, message)
    """
    try:
        path.mkdir(parents=True, exist_ok=True)
        if add_gitkeep:
            (path / ".gitkeep").touch()
        return True, f"Created directory: {path}"
    except Exception as e:
        return False, f"Failed to create directory {path}: {e}"


def create_symlink_safe(source: Path, target: str, force: bool = False) -> tuple[bool, str]:
    """Create symlink with error handling.

    Args:
        source: Path where symlink will be created
        target: Target path (relative or absolute) the symlink points to
        force: If True, remove existing file/directory before creating symlink.
               This is useful when cookiecutter dereferences template symlinks
               into regular files that need to be replaced with actual symlinks.

    Returns:
        Tuple of (success, message)
    """
    try:
        # Remove existing symlink if present
        if source.is_symlink():
            source.unlink()
        elif source.exists():
            if force:
                # Remove existing file or directory to replace with symlink
                if source.is_dir():
                    import shutil

                    shutil.rmtree(source)
                else:
                    source.unlink()
            else:
                return False, f"Cannot create symlink, path exists and is not a symlink: {source}"

        source.symlink_to(target)
        return True, f"Created symlink: {source} -> {target}"
    except Exception as e:
        return False, f"Failed to create symlink {source} -> {target}: {e}"


def format_justfile(root: Path) -> tuple[bool, str]:
    """Format justfile using 'just --dump'.

    Args:
        root: Project root directory containing justfile

    Returns:
        Tuple of (success, message)
    """
    justfile = root / "justfile"
    if not justfile.exists():
        return False, f"Justfile does not exist: {justfile}"

    exit_code, output = run_command_safe(
        ["just", "--dump", "--unstable", "--dump-format=just"],
        cwd=root,
    )

    if exit_code != 0:
        return False, f"Failed to format justfile: {output}"

    try:
        justfile.write_text(output)
        return True, f"Formatted justfile: {justfile}"
    except Exception as e:
        return False, f"Failed to write formatted justfile: {e}"


def ensure_trailing_newlines(root: Path, files: list[str]) -> list[str]:
    """Ensure files have exactly one trailing newline.

    Args:
        root: Project root directory
        files: List of file paths relative to root

    Returns:
        List of files that were modified
    """
    modified = []

    for file_path in files:
        full_path = root / file_path
        if not full_path.exists():
            continue

        try:
            content = full_path.read_text()
            # Strip trailing whitespace and add exactly one newline
            normalized = content.rstrip() + "\n"

            if content != normalized:
                full_path.write_text(normalized)
                modified.append(file_path)
        except Exception:
            # Skip files that can't be read/written
            continue

    return modified


def run_command_safe(
    cmd: list[str],
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
) -> tuple[int, str]:
    """Run external command with error handling.

    Args:
        cmd: Command and arguments as list
        cwd: Working directory for command execution
        env: Additional environment variables to merge with os.environ.
             When provided, creates a copy of os.environ and updates with
             these values. When None, passes env=None to subprocess.run
             (uses os.environ unchanged).

    Returns:
        Tuple of (exit_code, output)
    """
    import os

    effective_env = None
    if env is not None:
        effective_env = os.environ.copy()
        effective_env.update(env)

    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            env=effective_env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        output = result.stdout + result.stderr
        return result.returncode, output.strip()
    except FileNotFoundError:
        return 1, f"Command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 1, f"Command timed out: {' '.join(cmd)}"
    except Exception as e:
        return 1, f"Error running command: {e}"


def remove_shell_hooks_from_precommit(root: Path) -> list[str]:
    """Remove shfmt and shellcheck hooks from .pre-commit-config.yaml.

    Used by slidev-presentation when not using Spack (no shell scripts).
    Uses regex patterns to remove specific YAML blocks.

    Args:
        root: Project root directory

    Returns:
        List of removed hook identifiers
    """
    config_path = root / ".pre-commit-config.yaml"
    if not config_path.exists():
        return []

    try:
        content = config_path.read_text()
        original_content = content
        removed = []

        # Pattern to match entire repo blocks for shfmt
        # Matches from "- repo:" line until the next "- repo:" line (non-greedy)
        # Uses lookahead to stop before the next repo block
        shfmt_pattern = (
            r"\n\s*-\s*repo:\s*https://github\.com/scop/pre-commit-shfmt[^\n]*\n(?:\s{4,}[^\n]+\n)*"
        )
        if re.search(shfmt_pattern, content):
            content = re.sub(shfmt_pattern, "\n", content)
            removed.append("shfmt")

        # Pattern to match entire repo blocks for shellcheck
        shellcheck_pattern = r"\n\s*-\s*repo:\s*https://github\.com/shellcheck-py/shellcheck-py[^\n]*\n(?:\s{4,}[^\n]+\n)*"
        if re.search(shellcheck_pattern, content):
            content = re.sub(shellcheck_pattern, "\n", content)
            removed.append("shellcheck")

        # Clean up multiple consecutive blank lines
        content = re.sub(r"\n{3,}", "\n\n", content)

        if content != original_content:
            config_path.write_text(content)

        return removed
    except Exception:
        return []
