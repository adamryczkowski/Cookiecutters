#!/usr/bin/env bash
# Upgrade Homebrew to the latest version and update all installed formulae
#
# Sources used:
# - https://docs.brew.sh/FAQ#how-do-i-update-my-local-packages

set -euo pipefail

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
	echo "Run 'just install-brew' first to install Homebrew."
	exit 1
fi

echo "Current Homebrew version:"
"$BREW_BIN" --version

echo ""
echo "Updating Homebrew..."
"$BREW_BIN" update

echo ""
echo "Upgrading installed formulae..."
"$BREW_BIN" upgrade

echo ""
echo "Homebrew upgraded successfully!"
"$BREW_BIN" --version
