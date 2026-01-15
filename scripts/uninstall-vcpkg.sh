#!/usr/bin/env bash
# Uninstall vcpkg package manager
# Only removes vcpkg if it was installed via the install-vcpkg script (justfile action)
#
# This script checks for a marker file to ensure we only remove installations
# that were created by our install script, not manually installed vcpkg instances.

set -euo pipefail

VCPKG_DIR="${VCPKG_ROOT:-$HOME/.local/share/vcpkg}"
BASHRC_D="${BASHRC_D:-$HOME/.bashrc.d}"
MARKER_FILE="$VCPKG_DIR/.installed-via-justfile"

if [ ! -d "$VCPKG_DIR" ]; then
	echo "vcpkg is not installed at $VCPKG_DIR"
	exit 0
fi

if [ ! -f "$MARKER_FILE" ]; then
	echo "ERROR: vcpkg at $VCPKG_DIR was not installed via 'just install-vcpkg'."
	echo "This script only removes vcpkg installations created by the install-vcpkg action."
	echo ""
	echo "If you want to remove this vcpkg installation anyway, run:"
	echo "  rm -rf \"$VCPKG_DIR\""
	exit 1
fi

echo "=== vcpkg Uninstall ==="
echo ""
echo "This will remove vcpkg and its installation directory."
echo ""
echo "The following will be deleted:"
echo "  - $VCPKG_DIR (vcpkg installation)"
if [ -f "$BASHRC_D/vcpkg.bash" ]; then
	echo "  - $BASHRC_D/vcpkg.bash (bash integration)"
fi
echo ""
echo "NOTE: This will also remove all packages installed via vcpkg!"
echo ""
read -r -p "Are you sure you want to continue? [y/N]: " response
if [[ ! "$response" =~ ^[Yy]$ ]]; then
	echo "Aborted."
	exit 0
fi

echo ""
echo "Removing vcpkg..."

# Remove vcpkg installation directory
rm -rf "$VCPKG_DIR"
echo "  Removed $VCPKG_DIR"

# Remove bash integration file
if [ -f "$BASHRC_D/vcpkg.bash" ]; then
	rm -f "$BASHRC_D/vcpkg.bash"
	echo "  Removed $BASHRC_D/vcpkg.bash"
fi

echo ""
echo "=== vcpkg Uninstall Complete ==="
echo ""
echo "vcpkg has been removed."
echo "Run 'just install-vcpkg' to reinstall."
