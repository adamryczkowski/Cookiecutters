#!/usr/bin/env bash
# Install Spack package manager to ~/.local/share/spack
# This script is idempotent - it will skip installation if Spack is already installed
#
# Sources used for installation method:
# - https://spack.readthedocs.io/en/latest/getting_started.html
# - https://github.com/spack/spack/releases (v1.1.0 as of 2025-11-14)

set -euo pipefail

SPACK_DIR="${SPACK_DIR:-$HOME/.local/share/spack}"
BASHRC_D="${BASHRC_D:-$HOME/.bashrc.d}"
MARKER_FILE="$SPACK_DIR/.installed-via-justfile"

# Pre-check: Verify Python has working ctypes (required by Spack)
if ! python3 -c 'import ctypes' 2>/dev/null; then
	echo ""
	echo "ERROR: Python's ctypes module is broken on this system." >&2
	echo "" >&2
	echo "This is typically caused by mixed Python packages from different sources" >&2
	echo "(e.g., Ubuntu official repos + deadsnakes PPA)." >&2
	echo "" >&2
	echo "To fix, try one of these commands:" >&2
	echo "  sudo apt install --reinstall python3 python3-minimal libpython3-stdlib" >&2
	echo "  # or for Python 3.12 specifically:" >&2
	echo "  sudo apt install --reinstall python3.12 python3.12-minimal libpython3.12-minimal libpython3.12-stdlib" >&2
	echo "" >&2
	echo "Spack requires a working Python installation to function." >&2
	exit 1
fi

if [ -d "$SPACK_DIR" ] && [ -x "$SPACK_DIR/bin/spack" ]; then
	echo "Spack is already installed at $SPACK_DIR"
	"$SPACK_DIR/bin/spack" --version
	exit 0
fi

echo "Installing Spack to $SPACK_DIR..."
mkdir -p "$(dirname "$SPACK_DIR")"

# Clone with shallow depth for faster installation
# Using develop branch as recommended by Spack documentation
git clone -c feature.manyFiles=true --depth=2 https://github.com/spack/spack.git "$SPACK_DIR"

# Create marker file to indicate this was installed via justfile
touch "$MARKER_FILE"

echo ""
echo "Spack installed successfully!"
"$SPACK_DIR/bin/spack" --version

# Create bash integration file
mkdir -p "$BASHRC_D"
cat >"$BASHRC_D/spack.bash" <<'EOF'
# Spack package manager integration
# Installed via: just install-spack
SPACK_DIR="${SPACK_DIR:-$HOME/.local/share/spack}"
if [ -f "$SPACK_DIR/share/spack/setup-env.sh" ]; then
    . "$SPACK_DIR/share/spack/setup-env.sh"
fi
EOF

echo ""
echo "Bash integration file created at: $BASHRC_D/spack.bash"
echo ""
if [ ! -f "$HOME/.bashrc" ] || ! grep -q 'bashrc\.d' "$HOME/.bashrc" 2>/dev/null; then
	echo "NOTE: To enable Spack in your shell, add the following to your ~/.bashrc:"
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
