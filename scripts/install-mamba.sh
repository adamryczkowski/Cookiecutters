#!/usr/bin/env bash
# Install Mamba (via micromamba) to ~/.local/share/mamba
# This script is idempotent - it will skip installation if Mamba is already installed
#
# Sources used for installation method:
# - https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html
# - https://github.com/mamba-org/micromamba-releases
#
# Note: We use micromamba instead of Miniforge because:
# 1. micromamba is a single static binary - no Python dependency
# 2. Easier to install in scripts (no interactive installer)
# 3. Fully compatible with conda/mamba environments

set -euo pipefail

MAMBA_DIR="${MAMBA_DIR:-$HOME/.local/share/mamba}"
MAMBA_BIN="${MAMBA_BIN:-$HOME/.local/bin/micromamba}"
BASHRC_D="${BASHRC_D:-$HOME/.bashrc.d}"
MARKER_FILE="$MAMBA_DIR/.installed-via-justfile"

# Check if already installed
if [ -x "$MAMBA_BIN" ]; then
	echo "micromamba is already installed at $MAMBA_BIN"
	export MAMBA_ROOT_PREFIX="$MAMBA_DIR"
	"$MAMBA_BIN" --version
	exit 0
fi

echo "Installing micromamba to $MAMBA_BIN..."
mkdir -p "$(dirname "$MAMBA_BIN")"
mkdir -p "$MAMBA_DIR"

# Detect architecture
ARCH=$(uname -m)
case "$ARCH" in
x86_64)
	PLATFORM="linux-64"
	;;
aarch64)
	PLATFORM="linux-aarch64"
	;;
*)
	echo "ERROR: Unsupported architecture: $ARCH" >&2
	exit 1
	;;
esac

# Download and extract micromamba
echo "Downloading micromamba for $PLATFORM..."
if command -v curl >/dev/null 2>&1; then
	curl -Ls "https://micro.mamba.pm/api/micromamba/$PLATFORM/latest" | tar -xvj -C "$(dirname "$MAMBA_BIN")" --strip-components=1 bin/micromamba
elif command -v wget >/dev/null 2>&1; then
	wget -qO- "https://micro.mamba.pm/api/micromamba/$PLATFORM/latest" | tar -xvj -C "$(dirname "$MAMBA_BIN")" --strip-components=1 bin/micromamba
else
	echo "ERROR: Neither curl nor wget found. Please install one of them." >&2
	exit 1
fi

# Verify installation
if [ ! -x "$MAMBA_BIN" ]; then
	echo "ERROR: micromamba installation failed" >&2
	exit 1
fi

# Set MAMBA_ROOT_PREFIX - required for micromamba to work
export MAMBA_ROOT_PREFIX="$MAMBA_DIR"

# Create the data directory structure
mkdir -p "$MAMBA_ROOT_PREFIX"

# Create marker file to indicate this was installed via justfile
touch "$MARKER_FILE"

echo ""
echo "micromamba installed successfully!"
"$MAMBA_BIN" --version

# Create bash integration file
mkdir -p "$BASHRC_D"
cat >"$BASHRC_D/mamba.bash" <<'EOF'
# Mamba/micromamba package manager integration
# Installed via: just install-mamba
export MAMBA_ROOT_PREFIX="${MAMBA_ROOT_PREFIX:-$HOME/.local/share/mamba}"
if [ -x "$HOME/.local/bin/micromamba" ]; then
    eval "$("$HOME/.local/bin/micromamba" shell hook -s bash 2>/dev/null)" || true
fi
EOF

echo ""
echo "Bash integration file created at: $BASHRC_D/mamba.bash"
echo ""
if [ ! -f "$HOME/.bashrc" ] || ! grep -q 'bashrc\.d' "$HOME/.bashrc" 2>/dev/null; then
	echo "NOTE: To enable micromamba in your shell, add the following to your ~/.bashrc:"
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

echo ""
echo "You can now use 'micromamba' command to manage conda environments."
echo "Example: micromamba create -n myenv python=3.12"
