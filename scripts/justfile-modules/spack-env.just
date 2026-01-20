# Spack environment management recipes
# This module provides recipes for managing Spack environments
# Uses unified environment activation via ensure-environment.sh

# Provision Spack environment with required packages
# Note: This is now handled by ensure-environment.sh, but kept for backward compatibility
[private]
ensure-spack:
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation (handles Spack setup)
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    elif [ -f "scripts/spack-ensure.sh" ]; then
      # Fallback to legacy spack-ensure.sh
      echo "Provisioning Spack environment..."
      bash scripts/spack-ensure.sh
      if [ -f ".spack-activate.sh" ]; then
        # shellcheck disable=SC1091
        source .spack-activate.sh
      fi
    else
      echo "Warning: No environment activation script found" >&2
    fi

# Source Spack activation script if available
# Note: Prefer using ensure-environment.sh which handles all package managers
[private]
source-spack:
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    elif [ -f ".spack-activate.sh" ]; then
      # Fallback to legacy activation
      # shellcheck disable=SC1091
      source .spack-activate.sh
    fi

# Upgrade Spack environment dependencies
# Re-concretizes and reinstalls the Spack environment to pick up updates within version constraints
upgrade-spack-dependencies:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ ! -f "spack.yaml" ]; then
      echo "No spack.yaml found; skipping Spack upgrade" >&2
      exit 0
    fi

    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi

    # Ensure Spack is available
    if ! command -v spack >/dev/null 2>&1; then
      if [ -f "./scripts/spack-ensure.sh" ]; then
        bash ./scripts/spack-ensure.sh
      else
        echo "Spack not found and no bootstrap script available" >&2
        exit 1
      fi
    fi

    echo "==> Re-concretizing Spack environment..."
    spack -e . concretize --force

    echo "==> Installing updated Spack environment..."
    spack -e . install

    echo "==> Spack dependencies upgraded successfully"
