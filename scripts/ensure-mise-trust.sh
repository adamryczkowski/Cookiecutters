#!/usr/bin/env bash
# Trust mise configuration in the repository root.
# Called by justfile during setup to ensure mise config is trusted
# in non-interactive environments (CI, containers, etc.)
#
# Usage: ./scripts/ensure-mise-trust.sh
#
# This script is idempotent - safe to run multiple times.
set -euo pipefail

# Check if mise is installed
if ! command -v mise &>/dev/null; then
	echo "ℹ Mise not installed, skipping trust"
	exit 0
fi

# Find mise config files
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"

# Trust mise config if it exists
if [[ -f "$REPO_ROOT/.mise.toml" ]] || [[ -f "$REPO_ROOT/mise.toml" ]]; then
	echo "Trusting mise configuration..."
	if mise trust --all 2>/dev/null; then
		echo "✓ Mise config trusted"
	else
		# Trust may fail if already trusted or in some edge cases
		echo "⚠ Mise trust skipped (may already be trusted)"
	fi
else
	echo "ℹ No mise config found, skipping trust"
fi
