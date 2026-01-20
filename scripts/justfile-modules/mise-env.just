# mise environment management recipes
# This module provides recipes for managing mise tool versions
# Uses unified environment activation via ensure-environment.sh

# Ensure mise is installed and configured
# Note: This is now handled by ensure-environment.sh, but kept for backward compatibility
[private]
ensure-mise:
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation (handles mise setup)
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi
    # Ensure mise is available
    if ! command -v mise >/dev/null 2>&1; then
      echo "mise not found. Install from https://mise.jdx.dev" >&2
      exit 1
    fi
    # Trust and install tools defined in mise.toml or .mise.toml
    if [ -f "mise.toml" ] || [ -f ".mise.toml" ]; then
      mise trust --all 2>/dev/null || true
      mise install
    fi

# Activate mise environment (for use in other recipes)
# Note: Prefer using ensure-environment.sh which handles all package managers
[private]
activate-mise:
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    elif command -v mise >/dev/null 2>&1; then
      # Fallback to direct mise activation
      eval "$(mise activate bash)"
    fi

# Upgrade mise-managed tool versions
upgrade-mise-dependencies:
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi
    if ! command -v mise >/dev/null 2>&1; then
      echo "mise not found; skipping mise upgrade" >&2
      exit 0
    fi
    if [ ! -f "mise.toml" ] && [ ! -f ".mise.toml" ]; then
      echo "No mise.toml found; skipping mise upgrade" >&2
      exit 0
    fi
    echo "==> Upgrading mise-managed tools..."
    mise upgrade
    echo "==> mise tools upgraded successfully"
