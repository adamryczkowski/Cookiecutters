#!/usr/bin/env bash
# Upgrade mise to the latest version
#
# Sources used:
# - https://mise.jdx.dev/installing-mise.html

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

echo "Upgrading mise..."

# mise has a built-in self-update command
"$MISE_BIN" self-update

echo ""
echo "mise upgraded successfully!"
"$MISE_BIN" --version
