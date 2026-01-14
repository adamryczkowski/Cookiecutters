# mamba/micromamba environment management recipes
# This module provides recipes for managing mamba environments

# Ensure mamba/micromamba is installed and the project environment is ready
[private]
ensure-mamba:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -f "scripts/mamba-ensure.sh" ]; then
      echo "Provisioning mamba environment..."
      bash scripts/mamba-ensure.sh
      # Source the activation script if it was generated
      if [ -f ".mamba-activate.sh" ]; then
        # shellcheck disable=SC1091
        source .mamba-activate.sh
      fi
    else
      echo "Warning: mamba-ensure.sh not found, skipping mamba provisioning" >&2
    fi

# Source mamba activation script if available
[private]
source-mamba:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -f ".mamba-activate.sh" ]; then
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
    if [ -d ".mamba-env" ]; then
      $mamba_cmd update -p .mamba-env -f "$env_file" -y
    else
      $mamba_cmd create -p .mamba-env -f "$env_file" -y
    fi

    echo "==> mamba environment upgraded successfully"
