#!/usr/bin/env bash
# Uninstall Mamba package manager
# Only removes Mamba if it was installed via the install-mamba script (justfile action)
#
# This script checks for a marker file to ensure we only remove installations
# that were created by our install script, not manually installed Mamba instances.

set -euo pipefail

MAMBA_DIR="${MAMBA_DIR:-$HOME/.local/share/mamba}"
BASHRC_D="${BASHRC_D:-$HOME/.bashrc.d}"
MARKER_FILE="$MAMBA_DIR/.installed-via-justfile"

if [ ! -d "$MAMBA_DIR" ]; then
	echo "Mamba is not installed at $MAMBA_DIR"
	exit 0
fi

if [ ! -f "$MARKER_FILE" ]; then
	echo "ERROR: Mamba at $MAMBA_DIR was not installed via 'just install-mamba'."
	echo "This script only removes Mamba installations created by the install-mamba action."
	echo ""
	echo "If you want to remove this Mamba installation anyway, run:"
	echo "  rm -rf \"$MAMBA_DIR\""
	exit 1
fi

echo "=== Mamba Uninstall ==="
echo ""
echo "This will remove Mamba and its installation directory."
echo ""
echo "The following will be deleted:"
echo "  - $MAMBA_DIR (Mamba/Miniforge installation)"
if [ -f "$BASHRC_D/mamba.bash" ]; then
	echo "  - $BASHRC_D/mamba.bash (bash integration)"
fi
echo ""
echo "NOTE: This will NOT remove:"
echo "  - Any conda environments in other locations"
echo "  - ~/.condarc (conda configuration)"
echo ""
read -r -p "Are you sure you want to continue? [y/N]: " response
if [[ ! "$response" =~ ^[Yy]$ ]]; then
	echo "Aborted."
	exit 0
fi

echo ""
echo "Removing Mamba..."

# Remove Mamba installation directory
rm -rf "$MAMBA_DIR"
echo "  Removed $MAMBA_DIR"

# Remove bash integration file
if [ -f "$BASHRC_D/mamba.bash" ]; then
	rm -f "$BASHRC_D/mamba.bash"
	echo "  Removed $BASHRC_D/mamba.bash"
fi

echo ""
echo "=== Mamba Uninstall Complete ==="
echo ""
echo "Mamba has been removed."
echo "Run 'just install-mamba' to reinstall."
