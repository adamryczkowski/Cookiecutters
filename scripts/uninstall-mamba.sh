#!/usr/bin/env bash
# Uninstall micromamba package manager
# Only removes micromamba if it was installed via the install-mamba script (justfile action)
#
# This script checks for a marker file to ensure we only remove installations
# that were created by our install script, not manually installed micromamba instances.

set -euo pipefail

MAMBA_DIR="${MAMBA_DIR:-$HOME/.local/share/mamba}"
MAMBA_BIN="${MAMBA_BIN:-$HOME/.local/bin/micromamba}"
BASHRC_D="${BASHRC_D:-$HOME/.bashrc.d}"
MARKER_FILE="$MAMBA_DIR/.installed-via-justfile"

if [ ! -d "$MAMBA_DIR" ] && [ ! -x "$MAMBA_BIN" ]; then
	echo "micromamba is not installed"
	exit 0
fi

if [ ! -f "$MARKER_FILE" ]; then
	echo "ERROR: micromamba was not installed via 'just install-mamba'."
	echo "This script only removes micromamba installations created by the install-mamba action."
	echo ""
	echo "If you want to remove micromamba anyway, run:"
	echo "  rm -f \"$MAMBA_BIN\""
	echo "  rm -rf \"$MAMBA_DIR\""
	exit 1
fi

echo "=== micromamba Uninstall ==="
echo ""
echo "This will remove micromamba and its data directory."
echo ""
echo "The following will be deleted:"
if [ -x "$MAMBA_BIN" ]; then
	echo "  - $MAMBA_BIN (micromamba binary)"
fi
if [ -d "$MAMBA_DIR" ]; then
	echo "  - $MAMBA_DIR (micromamba data directory)"
fi
if [ -f "$BASHRC_D/mamba.bash" ]; then
	echo "  - $BASHRC_D/mamba.bash (bash integration)"
fi
echo ""
echo "NOTE: This will also remove all conda environments in $MAMBA_DIR!"
echo ""
read -r -p "Are you sure you want to continue? [y/N]: " response
if [[ ! "$response" =~ ^[Yy]$ ]]; then
	echo "Aborted."
	exit 0
fi

echo ""
echo "Removing micromamba..."

# Remove micromamba binary
if [ -x "$MAMBA_BIN" ]; then
	rm -f "$MAMBA_BIN"
	echo "  Removed $MAMBA_BIN"
fi

# Remove micromamba data directory
if [ -d "$MAMBA_DIR" ]; then
	rm -rf "$MAMBA_DIR"
	echo "  Removed $MAMBA_DIR"
fi

# Remove bash integration file
if [ -f "$BASHRC_D/mamba.bash" ]; then
	rm -f "$BASHRC_D/mamba.bash"
	echo "  Removed $BASHRC_D/mamba.bash"
fi

echo ""
echo "=== micromamba Uninstall Complete ==="
echo ""
echo "micromamba has been removed."
echo "Run 'just install-mamba' to reinstall."
