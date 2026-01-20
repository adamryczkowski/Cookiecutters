"""Direnv integration module.

This module provides functionality for generating .envrc files that integrate
with direnv for automatic environment activation when entering project directories.
"""

from __future__ import annotations

from pathlib import Path

# Template for .envrc file
_ENVRC_TEMPLATE = """\
# .envrc - direnv configuration for automatic environment activation
# This file is loaded by direnv when entering the project directory.
#
# To use direnv:
# 1. Install direnv: https://direnv.net/docs/installation.html
# 2. Hook direnv into your shell (add to ~/.bashrc or ~/.zshrc):
#    eval "$(direnv hook bash)"  # for bash
#    eval "$(direnv hook zsh)"   # for zsh
# 3. Allow this .envrc file:
#    direnv allow
#
# After setup, the environment will be automatically activated when you
# enter this directory and deactivated when you leave.

# Inherit parent .envrc if any (useful for nested projects)
source_up_if_exists

# Source the project's environment activation script
source ./scripts/ensure-environment.sh
"""


def generate_envrc_content() -> str:
    """Generate the content for .envrc file."""
    return _ENVRC_TEMPLATE


def generate_envrc_file(project_dir: Path) -> Path:
    """Generate .envrc in the project root directory.

    Args:
        project_dir: Root directory of the project.

    Returns:
        Path to the generated .envrc file.
    """
    envrc_path = project_dir / ".envrc"
    envrc_path.write_text(generate_envrc_content())
    return envrc_path


def remove_envrc_file(project_dir: Path) -> str | None:
    """Remove .envrc file if it exists.

    Args:
        project_dir: Root directory of the project.

    Returns:
        Message describing the operation, or None if file didn't exist.
    """
    envrc_path = project_dir / ".envrc"
    if envrc_path.exists():
        try:
            envrc_path.unlink()
            return "Removed: .envrc"
        except OSError as e:
            return f"Failed to remove .envrc: {e}"
    return None
