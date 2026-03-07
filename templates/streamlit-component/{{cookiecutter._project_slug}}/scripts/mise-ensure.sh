#!/usr/bin/env bash
# mise-ensure.sh - Ensure mise is installed and configured
# This script is called by the justfile to bootstrap mise if needed.

set -euo pipefail

# Colors for output (disabled if not a terminal)
if [[ -t 1 ]]; then
	RED='\033[0;31m'
	GREEN='\033[0;32m'
	YELLOW='\033[0;33m'
	NC='\033[0m' # No Color
else
	RED=''
	GREEN=''
	YELLOW=''
	NC=''
fi

function log_info() {
	echo -e "${GREEN}[mise-ensure]${NC} $*"
}

function log_warn() {
	echo -e "${YELLOW}[mise-ensure]${NC} $*" >&2
}

function log_error() {
	echo -e "${RED}[mise-ensure]${NC} $*" >&2
}

# Find mise installation
function find_mise() {
	if command -v mise >/dev/null 2>&1; then
		echo "mise"
		return 0
	fi
	if [[ -x "$HOME/.local/bin/mise" ]]; then
		echo "$HOME/.local/bin/mise"
		return 0
	fi
	return 1
}

# Install mise
function install_mise() {
	log_info "Installing mise..."

	local install_dir="$HOME/.local/bin"
	mkdir -p "$install_dir"

	# Download and install mise using the official installer
	if command -v curl >/dev/null 2>&1; then
		curl https://mise.run | sh
	elif command -v wget >/dev/null 2>&1; then
		wget -qO- https://mise.run | sh
	else
		log_error "Neither curl nor wget found. Please install mise manually:"
		log_error "  https://mise.jdx.dev/getting-started.html"
		return 1
	fi

	# Add to PATH for this session
	export PATH="$install_dir:$PATH"

	if ! command -v mise >/dev/null 2>&1; then
		log_error "mise installation failed"
		return 1
	fi

	log_info "mise installed successfully"
}

# Ensure mise tools are installed
function ensure_mise_tools() {
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

	cd "$project_dir"

	# Check for mise.toml
	if [[ ! -f "mise.toml" ]]; then
		log_warn "No mise.toml found in project root, skipping tool installation"
		return 0
	fi

	local mise_cmd
	mise_cmd=$(find_mise)

	# Install tools defined in mise.toml
	log_info "Installing mise tools..."
	if ! $mise_cmd install; then
		log_error "Failed to install mise tools"
		return 1
	fi

	log_info "mise tools installed successfully"
}

# Check if mise is already set up
function is_mise_ready() {
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

	# Check for mise.toml
	if [[ ! -f "$project_dir/mise.toml" ]]; then
		return 1
	fi

	# Check if mise is available
	if ! command -v mise >/dev/null 2>&1 && [[ ! -x "$HOME/.local/bin/mise" ]]; then
		return 1
	fi

	return 0
}

# Main entry point
function main() {
	# Find or install mise
	local mise_cmd
	if mise_cmd=$(find_mise); then
		log_info "Found mise: $mise_cmd"
	else
		log_info "mise not found, installing..."
		install_mise
	fi

	# Ensure mise tools are installed
	ensure_mise_tools
}

main "$@"
