#!/usr/bin/env bash
# Install Mamba (via Miniforge) to ~/.local/share/mamba
# This script is idempotent - it will skip installation if Mamba is already installed
#
# Sources used for installation method:
# - https://mamba.readthedocs.io/en/latest/installation/mamba-installation.html
# - https://github.com/conda-forge/miniforge (Release 25.11.0-1 as of 2025-12-05)

set -euo pipefail

MAMBA_DIR="${MAMBA_DIR:-$HOME/.local/share/mamba}"
BASHRC_D="${BASHRC_D:-$HOME/.bashrc.d}"
MARKER_FILE="$MAMBA_DIR/.installed-via-justfile"

if [ -d "$MAMBA_DIR" ] && [ -x "$MAMBA_DIR/bin/mamba" ]; then
	echo "Mamba is already installed at $MAMBA_DIR"
	"$MAMBA_DIR/bin/mamba" --version
	exit 0
fi

echo "Installing Mamba (via Miniforge) to $MAMBA_DIR..."
mkdir -p "$(dirname "$MAMBA_DIR")"

# Detect architecture
ARCH=$(uname -m)
OS=$(uname -s)

# Download the installer
INSTALLER_URL="https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-${OS}-${ARCH}.sh"
INSTALLER_FILE=$(mktemp)
trap 'rm -f "$INSTALLER_FILE"' EXIT

echo "Downloading Miniforge installer from $INSTALLER_URL..."
curl -fsSL -o "$INSTALLER_FILE" "$INSTALLER_URL"

# Run the installer in batch mode with custom prefix
echo "Running installer..."
chmod +x "$INSTALLER_FILE"
"$INSTALLER_FILE" -b -p "$MAMBA_DIR"

# Create marker file to indicate this was installed via justfile
touch "$MARKER_FILE"

# Disable auto-activation of base environment (recommended by Miniforge docs)
"$MAMBA_DIR/bin/conda" config --set auto_activate_base false

echo ""
echo "Mamba installed successfully!"
"$MAMBA_DIR/bin/mamba" --version

# Create bash integration file
mkdir -p "$BASHRC_D"
cat >"$BASHRC_D/mamba.bash" <<'EOF'
# Mamba/Conda package manager integration
# Installed via: just install-mamba
MAMBA_DIR="${MAMBA_DIR:-$HOME/.local/share/mamba}"
if [ -f "$MAMBA_DIR/etc/profile.d/conda.sh" ]; then
    . "$MAMBA_DIR/etc/profile.d/conda.sh"
fi
if [ -f "$MAMBA_DIR/etc/profile.d/mamba.sh" ]; then
    . "$MAMBA_DIR/etc/profile.d/mamba.sh"
fi
EOF

echo ""
echo "Bash integration file created at: $BASHRC_D/mamba.bash"
echo ""
if [ ! -f "$HOME/.bashrc" ] || ! grep -q 'bashrc\.d' "$HOME/.bashrc" 2>/dev/null; then
	echo "NOTE: To enable Mamba in your shell, add the following to your ~/.bashrc:"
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
