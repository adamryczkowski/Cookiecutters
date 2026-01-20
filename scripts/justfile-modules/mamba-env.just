# mamba/micromamba environment management recipes
# This module provides recipes for managing mamba environments
# Uses unified environment activation via ensure-environment.sh

# Ensure mamba/micromamba is installed and the project environment is ready
# Note: This is now handled by ensure-environment.sh, but kept for backward compatibility
[private]
ensure-mamba:
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation (handles mamba setup)
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    elif [ -f "scripts/mamba-ensure.sh" ]; then
      # Fallback to legacy mamba-ensure.sh
      echo "Provisioning mamba environment..."
      bash scripts/mamba-ensure.sh
      if [ -f ".mamba-activate.sh" ]; then
        # shellcheck disable=SC1091
        source .mamba-activate.sh
      fi
    else
      echo "Warning: No environment activation script found" >&2
    fi

# Source mamba activation script if available
# Note: Prefer using ensure-environment.sh which handles all package managers
[private]
source-mamba:
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    elif [ -f ".mamba-activate.sh" ]; then
      # Fallback to legacy activation
      # shellcheck disable=SC1091
      source .mamba-activate.sh
    fi

# Upgrade mamba environment dependencies
# Re-creates or updates the mamba environment from environment.yml
upgrade-mamba-dependencies:
    #!/usr/bin/env bash
    set -euo pipefail
    # Check for environment file
    if [ ! -f "environment.yml" ] && [ ! -f "environment.yaml" ]; then
      echo "No environment.yml found; skipping mamba upgrade" >&2
      exit 0
    fi

    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi

    # Find mamba or micromamba
    mamba_cmd=""
    if command -v micromamba >/dev/null 2>&1; then
      mamba_cmd="micromamba"
    elif command -v mamba >/dev/null 2>&1; then
      mamba_cmd="mamba"
    elif [ -x "$HOME/.local/bin/micromamba" ]; then
      mamba_cmd="$HOME/.local/bin/micromamba"
    else
      echo "mamba/micromamba not found; skipping mamba upgrade" >&2
      exit 0
    fi

    env_file="environment.yml"
    if [ ! -f "$env_file" ]; then
      env_file="environment.yaml"
    fi

    echo "==> Updating mamba environment..."
    if [ -d ".venv" ]; then
      $mamba_cmd update -p .venv -f "$env_file" -y
    else
      $mamba_cmd create -p .venv -f "$env_file" -y
    fi

    echo "==> mamba environment upgraded successfully"
