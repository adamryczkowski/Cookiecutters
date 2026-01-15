#!/usr/bin/env bash
# Uninstall mise package manager
# Only removes mise if it was installed via the install-mise script (justfile action)
#
# This script checks for a marker file to ensure we only remove installations
# that were created by our install script, not manually installed mise instances.

set -euo pipefail

MISE_DIR="${MISE_DATA_DIR:-$HOME/.local/share/mise}"
MISE_BIN="${MISE_INSTALL_PATH:-$HOME/.local/bin/mise}"
BASHRC_D="${BASHRC_D:-$HOME/.bashrc.d}"
MARKER_FILE="$MISE_DIR/.installed-via-justfile"

if [ ! -d "$MISE_DIR" ] && [ ! -x "$MISE_BIN" ]; then
	echo "mise is not installed"
	exit 0
fi

if [ ! -f "$MARKER_FILE" ]; then
	echo "ERROR: mise was not installed via 'just install-mise'."
	echo "This script only removes mise installations created by the install-mise action."
	echo ""
	echo "If you want to remove mise anyway, run:"
	echo "  rm -f \"$MISE_BIN\""
	echo "  rm -rf \"$MISE_DIR\""
	exit 1
fi

echo "=== mise Uninstall ==="
echo ""
echo "This will remove mise and its data directory."
echo ""
echo "The following will be deleted:"
if [ -x "$MISE_BIN" ]; then
	echo "  - $MISE_BIN (mise binary)"
fi
if [ -d "$MISE_DIR" ]; then
	echo "  - $MISE_DIR (mise data directory)"
fi
if [ -f "$BASHRC_D/mise.bash" ]; then
	echo "  - $BASHRC_D/mise.bash (bash integration)"
fi
echo ""
echo "NOTE: This will also remove all tools installed via mise!"
echo ""
read -r -p "Are you sure you want to continue? [y/N]: " response
if [[ ! "$response" =~ ^[Yy]$ ]]; then
	echo "Aborted."
	exit 0
fi

echo ""
echo "Removing mise..."

# Remove mise binary
if [ -x "$MISE_BIN" ]; then
	rm -f "$MISE_BIN"
	echo "  Removed $MISE_BIN"
fi

# Remove mise data directory
if [ -d "$MISE_DIR" ]; then
	rm -rf "$MISE_DIR"
	echo "  Removed $MISE_DIR"
fi

# Remove bash integration file
if [ -f "$BASHRC_D/mise.bash" ]; then
	rm -f "$BASHRC_D/mise.bash"
	echo "  Removed $BASHRC_D/mise.bash"
fi

echo ""
echo "=== mise Uninstall Complete ==="
echo ""
echo "mise has been removed."
echo "Run 'just install-mise' to reinstall."
