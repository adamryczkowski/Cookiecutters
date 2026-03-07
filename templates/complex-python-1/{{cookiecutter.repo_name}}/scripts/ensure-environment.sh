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

# ============================================================================
# Python Virtual Environment Activation
# ============================================================================

# Add project venv to PATH if it exists
if [[ -d "$PROJECT_ROOT/.venv/bin" ]]; then
    export PATH="$PROJECT_ROOT/.venv/bin:$PATH"
    export VIRTUAL_ENV="$PROJECT_ROOT/.venv"
fi
