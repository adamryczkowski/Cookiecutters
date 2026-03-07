#!/usr/bin/env bash
# Uninstall Homebrew package manager
# Only removes Homebrew if it was installed via the install-brew script (justfile action)
#
# This script checks for a marker file to ensure we only remove installations
# that were created by our install script, not manually installed Homebrew instances.
#
# Sources used:
# - https://github.com/homebrew/install#uninstall-homebrew

set -euo pipefail

BASHRC_D="${BASHRC_D:-$HOME/.bashrc.d}"

# Find brew
_find_brew() {
	if command -v brew >/dev/null 2>&1; then
		command -v brew
		return 0
	fi
	if [ -x "/opt/homebrew/bin/brew" ]; then
		echo "/opt/homebrew/bin/brew"
		return 0
	fi
	if [ -x "/usr/local/bin/brew" ]; then
		echo "/usr/local/bin/brew"
		return 0
	fi
	if [ -x "/home/linuxbrew/.linuxbrew/bin/brew" ]; then
		echo "/home/linuxbrew/.linuxbrew/bin/brew"
		return 0
	fi
	return 1
}

if ! BREW_BIN=$(_find_brew); then
	echo "Homebrew is not installed"
	exit 0
fi

BREW_PREFIX=$("$BREW_BIN" --prefix)
MARKER_FILE="$BREW_PREFIX/.installed-markers/.installed-via-justfile"

if [ ! -f "$MARKER_FILE" ]; then
	echo "ERROR: Homebrew was not installed via 'just install-brew'."
	echo "This script only removes Homebrew installations created by the install-brew action."
	echo ""
	echo "If you want to remove Homebrew anyway, use the official uninstaller:"
	# shellcheck disable=SC2016
	echo '  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/uninstall.sh)"'
	exit 1
fi

echo "=== Homebrew Uninstall ==="
echo ""
echo "This will remove Homebrew and all installed packages."
echo ""
echo "The following will be deleted:"
echo "  - $BREW_PREFIX (Homebrew installation)"
if [ -f "$BASHRC_D/brew.bash" ]; then
	echo "  - $BASHRC_D/brew.bash (bash integration)"
fi
echo ""
echo "NOTE: This will also remove all packages installed via brew!"
echo ""
read -r -p "Are you sure you want to continue? [y/N]: " response
if [[ ! "$response" =~ ^[Yy]$ ]]; then
	echo "Aborted."
	exit 0
fi

echo ""
echo "Removing Homebrew..."

# Use the official uninstaller in non-interactive mode
NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/uninstall.sh)"

# Remove bash integration file
if [ -f "$BASHRC_D/brew.bash" ]; then
	rm -f "$BASHRC_D/brew.bash"
	echo "  Removed $BASHRC_D/brew.bash"
fi

echo ""
echo "=== Homebrew Uninstall Complete ==="
echo ""
echo "Homebrew has been removed."
echo "Run 'just install-brew' to reinstall."
