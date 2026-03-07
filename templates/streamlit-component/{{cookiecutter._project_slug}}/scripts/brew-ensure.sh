#!/usr/bin/env bash
# brew-ensure.sh - Ensure Homebrew is installed and project dependencies are ready
# This script is called by the justfile to bootstrap brew if needed.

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
	echo -e "${GREEN}[brew-ensure]${NC} $*"
}

function log_warn() {
	echo -e "${YELLOW}[brew-ensure]${NC} $*" >&2
}

function log_error() {
	echo -e "${RED}[brew-ensure]${NC} $*" >&2
}

# Find brew executable
function find_brew() {
	if command -v brew >/dev/null 2>&1; then
		echo "brew"
		return 0
	fi
	# Apple Silicon Mac
	if [[ -x "/opt/homebrew/bin/brew" ]]; then
		echo "/opt/homebrew/bin/brew"
		return 0
	fi
	# Intel Mac
	if [[ -x "/usr/local/bin/brew" ]]; then
		echo "/usr/local/bin/brew"
		return 0
	fi
	# Linux
	if [[ -x "/home/linuxbrew/.linuxbrew/bin/brew" ]]; then
		echo "/home/linuxbrew/.linuxbrew/bin/brew"
		return 0
	fi
	return 1
}

# Install Homebrew
function install_brew() {
	log_info "Installing Homebrew..."

	if command -v curl >/dev/null 2>&1; then
		/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
	else
		log_error "curl not found. Please install Homebrew manually:"
		log_error "  https://brew.sh/"
		return 1
	fi

	# Add to PATH for this session
	if [[ -x "/opt/homebrew/bin/brew" ]]; then
		eval "$(/opt/homebrew/bin/brew shellenv)"
	elif [[ -x "/usr/local/bin/brew" ]]; then
		eval "$(/usr/local/bin/brew shellenv)"
	elif [[ -x "/home/linuxbrew/.linuxbrew/bin/brew" ]]; then
		eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)"
	fi

	if ! command -v brew >/dev/null 2>&1; then
		log_error "Homebrew installation failed"
		return 1
	fi

	log_info "Homebrew installed successfully"
}

# Check if Brewfile dependencies are satisfied
function is_environment_ready() {
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

	if [[ ! -f "$project_dir/Brewfile" ]]; then
		return 1
	fi

	local brew_cmd
	brew_cmd=$(find_brew) || return 1

	# Check if all Brewfile dependencies are installed
	cd "$project_dir"
	if $brew_cmd bundle check >/dev/null 2>&1; then
		return 0
	fi

	return 1
}

# Install Brewfile dependencies
function ensure_project_deps() {
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

	cd "$project_dir"

	if [[ ! -f "Brewfile" ]]; then
		log_warn "No Brewfile found in project root, skipping brew setup"
		return 0
	fi

	local brew_cmd
	brew_cmd=$(find_brew)

	log_info "Installing Brewfile dependencies..."
	if ! $brew_cmd bundle install; then
		log_error "Failed to install Brewfile dependencies"
		return 1
	fi

	log_info "Brew dependencies installed successfully"
}

# Main entry point
function main() {
	# Fast path: if dependencies are already satisfied, skip
	if is_environment_ready; then
		log_info "Brew dependencies already satisfied"
		return 0
	fi

	# Find or install brew
	local brew_cmd
	if brew_cmd=$(find_brew); then
		log_info "Found brew: $brew_cmd"
	else
		log_info "Homebrew not found, installing..."
		install_brew
	fi

	# Install project dependencies
	ensure_project_deps
}

main "$@"
