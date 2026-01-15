#!/usr/bin/env bash
# Upgrade Spack to the latest version
#
# Sources used:
# - https://spack.readthedocs.io/en/latest/getting_started.html

set -euo pipefail

SPACK_DIR="${SPACK_DIR:-$HOME/.local/share/spack}"

if [ ! -d "$SPACK_DIR" ]; then
	echo "Spack is not installed at $SPACK_DIR"
	echo "Run 'just install-spack' first to install Spack."
	exit 1
fi

echo "Upgrading Spack at $SPACK_DIR..."
cd "$SPACK_DIR"

# Check if there are local changes
if ! git diff --quiet; then
	echo "WARNING: There are local changes in the Spack directory."
	echo "These will be preserved, but may cause conflicts."
	read -r -p "Continue? [y/N]: " response
	if [[ ! "$response" =~ ^[Yy]$ ]]; then
		echo "Aborted."
		exit 1
	fi
fi

# For shallow clones, we need to unshallow first or use pull
# Check if this is a shallow clone
if [ -f .git/shallow ]; then
	echo "Detected shallow clone. Fetching more history..."
	git fetch --unshallow origin develop || git fetch --depth=100 origin develop
fi

# Pull the latest changes
git pull origin develop

echo ""
echo "Spack upgraded successfully!"
"$SPACK_DIR/bin/spack" --version
