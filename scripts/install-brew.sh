#!/usr/bin/env bash
# Install Homebrew (brew) package manager
# This script is idempotent - it will skip installation if brew is already installed
#
# Sources used for installation method:
# - https://brew.sh/
# - https://docs.brew.sh/Installation
# - https://docs.brew.sh/Homebrew-on-Linux
#
# Note: Homebrew installs to different locations depending on platform:
# - macOS Apple Silicon: /opt/homebrew
# - macOS Intel: /usr/local
# - Linux: /home/linuxbrew/.linuxbrew

set -euo pipefail

BASHRC_D="${BASHRC_D:-$HOME/.bashrc.d}"

# Determine expected brew location based on platform
_find_brew() {
	# Check PATH first
	if command -v brew >/dev/null 2>&1; then
		command -v brew
		return 0
	fi
	# macOS Apple Silicon
	if [ -x "/opt/homebrew/bin/brew" ]; then
		echo "/opt/homebrew/bin/brew"
		return 0
	fi
	# macOS Intel
	if [ -x "/usr/local/bin/brew" ]; then
		echo "/usr/local/bin/brew"
		return 0
	fi
	# Linux (Linuxbrew)
	if [ -x "/home/linuxbrew/.linuxbrew/bin/brew" ]; then
		echo "/home/linuxbrew/.linuxbrew/bin/brew"
		return 0
	fi
	return 1
}

# Check if already installed
if BREW_BIN=$(_find_brew); then
	echo "Homebrew is already installed at $BREW_BIN"
	"$BREW_BIN" --version
	exit 0
fi

echo "Installing Homebrew..."

# On Linux, ensure prerequisites are installed
if [ "$(uname -s)" = "Linux" ]; then
	echo "Checking Linux prerequisites..."
	MISSING_PKGS=()
	for pkg in build-essential curl git; do
		if ! dpkg -s "$pkg" >/dev/null 2>&1; then
			MISSING_PKGS+=("$pkg")
		fi
	done
	if [ ${#MISSING_PKGS[@]} -gt 0 ]; then
		echo "Installing missing prerequisites: ${MISSING_PKGS[*]}"
		if command -v sudo >/dev/null 2>&1; then
			sudo apt-get update -qq
			sudo apt-get install -y -qq "${MISSING_PKGS[@]}"
		else
			echo "ERROR: Missing packages (${MISSING_PKGS[*]}) and sudo not available." >&2
			echo "Please install them manually: apt-get install ${MISSING_PKGS[*]}" >&2
			exit 1
		fi
	fi
fi

# Install Homebrew using the official installer
# NONINTERACTIVE=1 prevents the installer from waiting for user input
NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Find the newly installed brew
if ! BREW_BIN=$(_find_brew); then
	echo "ERROR: Homebrew installation failed - brew not found after install" >&2
	exit 1
fi

# Create marker file to indicate this was installed via justfile
# Homebrew doesn't have a single data dir like other tools, so we use a config dir
BREW_PREFIX=$("$BREW_BIN" --prefix)
MARKER_DIR="$BREW_PREFIX/.installed-markers"
mkdir -p "$MARKER_DIR"
touch "$MARKER_DIR/.installed-via-justfile"

echo ""
echo "Homebrew installed successfully!"
"$BREW_BIN" --version

# Create bash integration file
mkdir -p "$BASHRC_D"
cat >"$BASHRC_D/brew.bash" <<'BASHEOF'
# Homebrew package manager integration
# Installed via: just install-brew

# Determine brew location and activate shell integration
if [ -x "/opt/homebrew/bin/brew" ]; then
    eval "$(/opt/homebrew/bin/brew shellenv)"
elif [ -x "/usr/local/bin/brew" ]; then
    eval "$(/usr/local/bin/brew shellenv)"
elif [ -x "/home/linuxbrew/.linuxbrew/bin/brew" ]; then
    eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)"
fi
BASHEOF

echo ""
echo "Bash integration file created at: $BASHRC_D/brew.bash"
echo ""
if [ ! -f "$HOME/.bashrc" ] || ! grep -q 'bashrc\.d' "$HOME/.bashrc" 2>/dev/null; then
	echo "NOTE: To enable brew in your shell, add the following to your ~/.bashrc:"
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
echo "You can now use 'brew' command to install packages."
echo "Example: brew install python@3.12"
