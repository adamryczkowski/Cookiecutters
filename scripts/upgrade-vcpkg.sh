#!/usr/bin/env bash
# Upgrade vcpkg to the latest version
#
# Sources used:
# - https://learn.microsoft.com/en-us/vcpkg/get_started/get-started

set -euo pipefail

VCPKG_DIR="${VCPKG_ROOT:-$HOME/.local/share/vcpkg}"

if [ ! -d "$VCPKG_DIR" ]; then
	echo "vcpkg is not installed at $VCPKG_DIR"
	echo "Run 'just install-vcpkg' first to install vcpkg."
	exit 1
fi

if [ ! -x "$VCPKG_DIR/vcpkg" ]; then
	echo "vcpkg executable not found at $VCPKG_DIR/vcpkg"
	exit 1
fi

echo "Upgrading vcpkg at $VCPKG_DIR..."
cd "$VCPKG_DIR"

# Check if there are local changes
if ! git diff --quiet; then
	echo "WARNING: There are local changes in the vcpkg directory."
	echo "These will be preserved, but may cause conflicts."
	read -r -p "Continue? [y/N]: " response
	if [[ ! "$response" =~ ^[Yy]$ ]]; then
		echo "Aborted."
		exit 1
	fi
fi

# Fetch and reset to the latest changes
git fetch --depth=1 origin master
git reset --hard origin/master

# Re-run the bootstrap script to update the vcpkg binary
echo "Re-running bootstrap script..."
./bootstrap-vcpkg.sh -disableMetrics

echo ""
echo "vcpkg upgraded successfully!"
"$VCPKG_DIR/vcpkg" --version
