#!/usr/bin/env bash
# Upgrade Mamba/Conda to the latest version
#
# Sources used:
# - https://mamba.readthedocs.io/en/latest/installation/mamba-installation.html

set -euo pipefail

MAMBA_DIR="${MAMBA_DIR:-$HOME/.local/share/mamba}"

if [ ! -d "$MAMBA_DIR" ]; then
	echo "Mamba is not installed at $MAMBA_DIR"
	echo "Run 'just install-mamba' first to install Mamba."
	exit 1
fi

if [ ! -x "$MAMBA_DIR/bin/mamba" ]; then
	echo "Mamba executable not found at $MAMBA_DIR/bin/mamba"
	exit 1
fi

echo "Upgrading Mamba at $MAMBA_DIR..."

# Update conda first, then mamba
"$MAMBA_DIR/bin/conda" update -n base conda -y
"$MAMBA_DIR/bin/mamba" update -n base mamba -y

echo ""
echo "Mamba upgraded successfully!"
"$MAMBA_DIR/bin/mamba" --version
