#!/usr/bin/env bash
# Install vcpkg C/C++ package manager to ~/.local/share/vcpkg
# This script is idempotent - it will skip installation if vcpkg is already installed
#
# Sources used for installation method:
# - https://learn.microsoft.com/en-us/vcpkg/get_started/get-started
# - https://github.com/microsoft/vcpkg/releases (2025.12.12 as of 2025-12-15)

set -euo pipefail

VCPKG_DIR="${VCPKG_ROOT:-$HOME/.local/share/vcpkg}"
BASHRC_D="${BASHRC_D:-$HOME/.bashrc.d}"
MARKER_FILE="$VCPKG_DIR/.installed-via-justfile"

if [ -d "$VCPKG_DIR" ] && [ -x "$VCPKG_DIR/vcpkg" ]; then
	echo "vcpkg is already installed at $VCPKG_DIR"
	"$VCPKG_DIR/vcpkg" --version
	exit 0
fi

# Check prerequisites
if ! command -v git >/dev/null 2>&1; then
	echo "ERROR: git is required but not installed." >&2
	exit 1
fi

if ! command -v cmake >/dev/null 2>&1; then
	echo "WARNING: cmake is not installed. vcpkg will work but some features may be limited." >&2
fi

echo "Installing vcpkg to $VCPKG_DIR..."
mkdir -p "$(dirname "$VCPKG_DIR")"

# Clone vcpkg repository with shallow clone
# We clone the latest release tag for stability
echo "Cloning vcpkg repository..."
git clone --depth=1 https://github.com/microsoft/vcpkg.git "$VCPKG_DIR"

# Run the bootstrap script
echo "Running bootstrap script..."
cd "$VCPKG_DIR"
./bootstrap-vcpkg.sh -disableMetrics

# Create marker file to indicate this was installed via justfile
touch "$MARKER_FILE"

echo ""
echo "vcpkg installed successfully!"
"$VCPKG_DIR/vcpkg" --version

# Create bash integration file
mkdir -p "$BASHRC_D"
cat >"$BASHRC_D/vcpkg.bash" <<'EOF'
# vcpkg C/C++ package manager integration
# Installed via: just install-vcpkg
export VCPKG_ROOT="${VCPKG_ROOT:-$HOME/.local/share/vcpkg}"
if [ -d "$VCPKG_ROOT" ]; then
    export PATH="$VCPKG_ROOT:$PATH"
fi
EOF

echo ""
echo "Bash integration file created at: $BASHRC_D/vcpkg.bash"
echo ""
if [ ! -f "$HOME/.bashrc" ] || ! grep -q 'bashrc\.d' "$HOME/.bashrc" 2>/dev/null; then
	echo "NOTE: To enable vcpkg in your shell, add the following to your ~/.bashrc:"
	echo ""
	# shellcheck disable=SC2016
	echo '  # Source all files in ~/.bashrc.d
	 if [ -d "$HOME/.bashrc.d" ]; then
	     for f in "$HOME/.bashrc.d"/*.bash; do
	         [ -r "$f" ] && . "$f"
	     done
	 fi'
	echo ""
fi
