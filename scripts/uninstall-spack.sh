#!/usr/bin/env bash
# Uninstall Spack package manager
# Only removes Spack if it was installed via the install-spack script (justfile action)
#
# This script checks for a marker file to ensure we only remove installations
# that were created by our install script, not manually installed Spack instances.

set -euo pipefail

SPACK_DIR="${SPACK_DIR:-$HOME/.local/share/spack}"
BASHRC_D="${BASHRC_D:-$HOME/.bashrc.d}"
MARKER_FILE="$SPACK_DIR/.installed-via-justfile"

if [ ! -d "$SPACK_DIR" ]; then
	echo "Spack is not installed at $SPACK_DIR"
	exit 0
fi

if [ ! -f "$MARKER_FILE" ]; then
	echo "ERROR: Spack at $SPACK_DIR was not installed via 'just install-spack'."
	echo "This script only removes Spack installations created by the install-spack action."
	echo ""
	echo "If you want to remove this Spack installation anyway, run:"
	echo "  rm -rf \"$SPACK_DIR\""
	exit 1
fi

echo "=== Spack Uninstall ==="
echo ""
echo "This will remove Spack and its installation directory."
echo ""
echo "The following will be deleted:"
echo "  - $SPACK_DIR (Spack installation)"
if [ -f "$BASHRC_D/spack.bash" ]; then
	echo "  - $BASHRC_D/spack.bash (bash integration)"
fi
echo ""
echo "NOTE: This will NOT remove:"
echo "  - $HOME/.spack (Spack user configuration and caches)"
echo "  - Any Spack environments or installed packages in other locations"
echo ""
read -r -p "Are you sure you want to continue? [y/N]: " response
if [[ ! "$response" =~ ^[Yy]$ ]]; then
	echo "Aborted."
	exit 0
fi

echo ""
echo "Removing Spack..."

# Remove Spack installation directory
rm -rf "$SPACK_DIR"
echo "  Removed $SPACK_DIR"

# Remove bash integration file
if [ -f "$BASHRC_D/spack.bash" ]; then
	rm -f "$BASHRC_D/spack.bash"
	echo "  Removed $BASHRC_D/spack.bash"
fi

echo ""
echo "=== Spack Uninstall Complete ==="
echo ""
echo "Spack has been removed."
echo "Run 'just install-spack' to reinstall."
