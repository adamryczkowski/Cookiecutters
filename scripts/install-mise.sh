#!/usr/bin/env bash
# Install mise (mise-en-place) to ~/.local/share/mise
# This script is idempotent - it will skip installation if mise is already installed
#
# Sources used for installation method:
# - https://mise.jdx.dev/getting-started.html
# - https://mise.jdx.dev/installing-mise.html

set -euo pipefail

MISE_DIR="${MISE_DATA_DIR:-$HOME/.local/share/mise}"
MISE_BIN="${MISE_INSTALL_PATH:-$HOME/.local/bin/mise}"
BASHRC_D="${BASHRC_D:-$HOME/.bashrc.d}"
MARKER_FILE="$MISE_DIR/.installed-via-justfile"

# Check if mise is already installed
if command -v mise >/dev/null 2>&1; then
	echo "mise is already installed"
	mise --version
	exit 0
fi

if [ -x "$MISE_BIN" ]; then
	echo "mise is already installed at $MISE_BIN"
	"$MISE_BIN" --version
	exit 0
fi

echo "Installing mise..."

# Create directories
mkdir -p "$(dirname "$MISE_BIN")"
mkdir -p "$MISE_DIR"

# Download and install mise using the official installer
# The installer respects MISE_INSTALL_PATH environment variable
export MISE_INSTALL_PATH="$MISE_BIN"
curl -fsSL https://mise.run | sh

# Create marker file to indicate this was installed via justfile
touch "$MARKER_FILE"

echo ""
echo "mise installed successfully!"
"$MISE_BIN" --version

# Create bash integration file
mkdir -p "$BASHRC_D"
cat >"$BASHRC_D/mise.bash" <<'EOF'
# mise (mise-en-place) integration
# Installed via: just install-mise
MISE_BIN="${MISE_INSTALL_PATH:-$HOME/.local/bin/mise}"
if [ -x "$MISE_BIN" ]; then
    eval "$("$MISE_BIN" activate bash)"
fi
EOF

echo ""
echo "Bash integration file created at: $BASHRC_D/mise.bash"
echo ""
if [ ! -f "$HOME/.bashrc" ] || ! grep -q 'bashrc\.d' "$HOME/.bashrc" 2>/dev/null; then
	echo "NOTE: To enable mise in your shell, add the following to your ~/.bashrc:"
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
