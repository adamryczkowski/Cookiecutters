#!/usr/bin/env bash
# Upgrade micromamba to the latest version
#
# Sources used:
# - https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html

set -euo pipefail

MAMBA_DIR="${MAMBA_DIR:-$HOME/.local/share/mamba}"
MAMBA_BIN="${MAMBA_BIN:-$HOME/.local/bin/micromamba}"

# Set MAMBA_ROOT_PREFIX - required for micromamba to work
export MAMBA_ROOT_PREFIX="$MAMBA_DIR"

# Check if micromamba is installed
if command -v micromamba >/dev/null 2>&1; then
	MAMBA_BIN=$(command -v micromamba)
elif [ ! -x "$MAMBA_BIN" ]; then
	echo "micromamba is not installed"
	echo "Run 'just install-mamba' first to install micromamba."
	exit 1
fi

echo "Current micromamba version:"
"$MAMBA_BIN" --version

echo ""
echo "Upgrading micromamba..."

# micromamba has a self-update command
"$MAMBA_BIN" self-update

echo ""
echo "micromamba upgraded successfully!"
"$MAMBA_BIN" --version
