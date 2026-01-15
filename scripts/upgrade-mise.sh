#!/usr/bin/env bash
# Upgrade mise to the latest version
#
# Sources used:
# - https://mise.jdx.dev/installing-mise.html
#
# Note: We use the install script instead of `mise self-update` because
# self-update can have version detection issues in some environments.

set -euo pipefail

MISE_BIN="${MISE_INSTALL_PATH:-$HOME/.local/bin/mise}"

# Check if mise is installed
if command -v mise >/dev/null 2>&1; then
	MISE_BIN=$(command -v mise)
elif [ ! -x "$MISE_BIN" ]; then
	echo "mise is not installed"
	echo "Run 'just install-mise' first to install mise."
	exit 1
fi

echo "Current mise version:"
"$MISE_BIN" --version

echo ""
echo "Upgrading mise..."

# Re-run the install script to get the latest version
# This is more reliable than self-update which can have version detection issues
export MISE_INSTALL_PATH="$MISE_BIN"
curl -fsSL https://mise.run | sh

echo ""
echo "mise upgraded successfully!"
"$MISE_BIN" --version
