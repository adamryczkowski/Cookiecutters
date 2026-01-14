# Spack environment management recipes
# This module provides recipes for managing Spack environments

# Provision Spack environment with required packages
[private]
ensure-spack:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -f "scripts/spack-ensure.sh" ]; then
      echo "Provisioning Spack environment..."
      bash scripts/spack-ensure.sh
      # Source the activation script if it was generated
      if [ -f ".spack-activate.sh" ]; then
        # shellcheck disable=SC1091
        source .spack-activate.sh
      fi
    else
      echo "Warning: spack-ensure.sh not found, skipping Spack provisioning" >&2
    fi

# Source Spack activation script if available
[private]
source-spack:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -f ".spack-activate.sh" ]; then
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
