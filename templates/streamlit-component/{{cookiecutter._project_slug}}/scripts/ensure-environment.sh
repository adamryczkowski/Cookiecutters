#!/usr/bin/env bash
# ensure-environment.sh - Unified package manager activation
# This script activates all configured package managers for the project.
# Source this file to set up the development environment.

# Determine project root relative to this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Track if we've already been sourced (prevent double-sourcing)
if [[ "${_PROJECT_ENV_LOADED:-}" == "1" ]]; then
    # shellcheck disable=SC2317
    return 0 2>/dev/null || exit 0
fi
export _PROJECT_ENV_LOADED=1

# ============================================================================
# Package Manager Modules
# ============================================================================

{% if cookiecutter._use_spack == 'y' %}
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
{% endif %}

{% if cookiecutter._use_mise == 'y' %}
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
{% endif %}

{% if cookiecutter._use_mamba == 'y' %}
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
{% endif %}

# ============================================================================
# Python Virtual Environment Activation
# ============================================================================

# Add project venv to PATH if it exists
if [[ -d "$PROJECT_ROOT/.venv/bin" ]]; then
    export PATH="$PROJECT_ROOT/.venv/bin:$PATH"
    export VIRTUAL_ENV="$PROJECT_ROOT/.venv"
fi
