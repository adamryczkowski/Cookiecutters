"""Unified environment activation module.

This module provides a unified entry point for activating all package managers
in a project. It generates:
- ensure-environment.sh: Single script that activates all enabled package managers
- run-in-env.sh: Wrapper script for running commands in the activated environment
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EnvManagerConfig:
    """Configuration for which environment managers are enabled."""

    use_spack: bool = False
    use_mise: bool = False
    use_mamba: bool = False
    use_pyenv: bool = False
    use_vcpkg: bool = False

    def any_enabled(self) -> bool:
        return any(
            [
                self.use_spack,
                self.use_mise,
                self.use_mamba,
                self.use_pyenv,
                self.use_vcpkg,
            ]
        )


# Template fragments for each package manager
_SPACK_FRAGMENT = """\
# --- Spack Module ---
_activate_spack() {
    if [[ -f "$PROJECT_ROOT/.spack-activate.sh" ]]; then
        # shellcheck disable=SC1091
        source "$PROJECT_ROOT/.spack-activate.sh"
    elif [[ -f "$PROJECT_ROOT/spack.yaml" ]]; then
        # Bootstrap Spack if needed
        if [[ -f "$PROJECT_ROOT/scripts/spack-ensure.sh" ]]; then
            bash "$PROJECT_ROOT/scripts/spack-ensure.sh"
            if [[ -f "$PROJECT_ROOT/.spack-activate.sh" ]]; then
                # shellcheck disable=SC1091
                source "$PROJECT_ROOT/.spack-activate.sh"
            fi
        fi
    fi
}
_activate_spack
"""

_MISE_FRAGMENT = """\
# --- mise Module ---
_activate_mise() {
    if [[ -f "$PROJECT_ROOT/mise.toml" ]] || [[ -f "$PROJECT_ROOT/.mise.toml" ]]; then
        if command -v mise >/dev/null 2>&1; then
            # For interactive shells, use activate; for non-interactive, use shims
            if [[ $- == *i* ]]; then
                eval "$(mise activate bash)"
            else
                # Add shims to PATH for non-interactive use
                export PATH="$HOME/.local/share/mise/shims:$PATH"
            fi
        fi
    fi
}
_activate_mise
"""

_MAMBA_FRAGMENT = """\
# --- mamba/conda Module ---
_activate_mamba() {
    if [[ -f "$PROJECT_ROOT/environment.yml" ]] || [[ -f "$PROJECT_ROOT/environment.yaml" ]]; then
        # Source mamba shell hook
        local mamba_root="${MAMBA_ROOT_PREFIX:-$HOME/miniforge3}"
        if [[ -f "$mamba_root/etc/profile.d/mamba.sh" ]]; then
            # shellcheck disable=SC1091
            source "$mamba_root/etc/profile.d/mamba.sh"
        elif [[ -f "$mamba_root/etc/profile.d/conda.sh" ]]; then
            # shellcheck disable=SC1091
            source "$mamba_root/etc/profile.d/conda.sh"
        fi

        # Activate project environment if it exists
        if [[ -f "$PROJECT_ROOT/.mamba-activate.sh" ]]; then
            # shellcheck disable=SC1091
            source "$PROJECT_ROOT/.mamba-activate.sh"
        fi
    fi
}
_activate_mamba
"""

_PYENV_FRAGMENT = """\
# --- pyenv Module ---
_activate_pyenv() {
    export PYENV_ROOT="${PYENV_ROOT:-$HOME/.pyenv}"
    if [[ -d "$PYENV_ROOT/bin" ]]; then
        export PATH="$PYENV_ROOT/bin:$PATH"
    fi
    if command -v pyenv >/dev/null 2>&1; then
        eval "$(pyenv init - bash)"
    fi
}
_activate_pyenv
"""

_VCPKG_FRAGMENT = """\
# --- vcpkg Module ---
_activate_vcpkg() {
    # vcpkg doesn\'t need shell activation, just set VCPKG_ROOT
    if [[ -z "${VCPKG_ROOT:-}" ]]; then
        if [[ -d "$PROJECT_ROOT/vcpkg" ]]; then
            export VCPKG_ROOT="$PROJECT_ROOT/vcpkg"
        elif [[ -d "$HOME/.vcpkg" ]]; then
            export VCPKG_ROOT="$HOME/.vcpkg"
        fi
    fi
    if [[ -n "${VCPKG_ROOT:-}" ]] && [[ -d "$VCPKG_ROOT" ]]; then
        export PATH="$VCPKG_ROOT:$PATH"
    fi
}
_activate_vcpkg
"""

_ENSURE_ENVIRONMENT_HEADER = """\
#!/usr/bin/env bash
# ensure-environment.sh - Unified package manager activation
# This script activates all configured package managers for the project.
# Source this file to set up the development environment.

# Determine project root relative to this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Track if we\'ve already been sourced (prevent double-sourcing)
if [[ "${_PROJECT_ENV_LOADED:-}" == "1" ]]; then
    # shellcheck disable=SC2317
    return 0 2>/dev/null || exit 0
fi
export _PROJECT_ENV_LOADED=1

# ============================================================================
# Package Manager Modules
# ============================================================================
"""

_ENSURE_ENVIRONMENT_FOOTER = """\
# ============================================================================
# Python Virtual Environment Activation
# ============================================================================

# Add project venv to PATH if it exists
if [[ -d "$PROJECT_ROOT/.venv/bin" ]]; then
    export PATH="$PROJECT_ROOT/.venv/bin:$PATH"
    export VIRTUAL_ENV="$PROJECT_ROOT/.venv"
fi
"""

_RUN_IN_ENV_SCRIPT = """\
#!/usr/bin/env bash
# run-in-env.sh - Run a command within the project environment
# Usage: ./scripts/run-in-env.sh <command> [args...]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Source the environment activation script
# shellcheck disable=SC1091
source "$SCRIPT_DIR/ensure-environment.sh"

# Execute the command
exec "$@"
"""


def generate_ensure_environment_content(config: EnvManagerConfig) -> str:
    """Generate the content for ensure-environment.sh based on enabled managers."""
    parts = [_ENSURE_ENVIRONMENT_HEADER]

    if config.use_spack:
        parts.append(_SPACK_FRAGMENT)

    if config.use_mise:
        parts.append(_MISE_FRAGMENT)

    if config.use_mamba:
        parts.append(_MAMBA_FRAGMENT)

    if config.use_pyenv:
        parts.append(_PYENV_FRAGMENT)

    if config.use_vcpkg:
        parts.append(_VCPKG_FRAGMENT)

    parts.append(_ENSURE_ENVIRONMENT_FOOTER)

    return "\n".join(parts)


def generate_run_in_env_content() -> str:
    """Generate the content for run-in-env.sh."""
    return _RUN_IN_ENV_SCRIPT


def generate_ensure_environment_script(
    project_dir: Path,
    config: EnvManagerConfig,
) -> Path:
    """Generate ensure-environment.sh in the project's scripts directory."""
    scripts_dir = project_dir / "scripts"
    scripts_dir.mkdir(exist_ok=True)
    script_path = scripts_dir / "ensure-environment.sh"
    script_path.write_text(generate_ensure_environment_content(config))
    script_path.chmod(0o755)
    return script_path


def generate_run_in_env_script(project_dir: Path) -> Path:
    """Generate run-in-env.sh in the project's scripts directory."""
    scripts_dir = project_dir / "scripts"
    scripts_dir.mkdir(exist_ok=True)
    script_path = scripts_dir / "run-in-env.sh"
    script_path.write_text(generate_run_in_env_content())
    script_path.chmod(0o755)
    return script_path


def remove_unused_ensure_scripts(
    project_dir: Path,
    config: EnvManagerConfig,
) -> list[str]:
    """Remove ensure scripts for package managers that are not enabled.

    Returns list of messages describing what was removed.
    """
    messages: list[str] = []
    scripts_dir = project_dir / "scripts"

    # Map of config flag to ensure script name
    script_map = {
        "use_spack": "spack-ensure.sh",
        "use_mise": "mise-ensure.sh",
        "use_mamba": "mamba-ensure.sh",
    }

    for flag_name, script_name in script_map.items():
        is_enabled = getattr(config, flag_name)
        script_path = scripts_dir / script_name
        if not is_enabled and script_path.exists():
            try:
                script_path.unlink()
                messages.append(f"Removed unused: scripts/{script_name}")
            except OSError as e:
                messages.append(f"Failed to remove scripts/{script_name}: {e}")

    return messages
