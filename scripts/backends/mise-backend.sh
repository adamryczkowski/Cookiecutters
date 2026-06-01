#!/usr/bin/env bash
# mise-backend.sh -- mise backend for pkg-ensure.sh
#
# Interface:
#   bash mise-backend.sh install <plugin> <version> <result_file> [--dry-run]
#   bash mise-backend.sh check   <plugin>
#   bash mise-backend.sh prefix  <plugin> <version> <result_file>
#
# mise installs tools into ~/.local/share/mise/installs/<plugin>/<version>/
# This backend installs the requested tool version and reports its prefix.
#
# All human-readable output goes to stderr.
# The result (prefix path) is written to <result_file>.

set -euo pipefail

# Colors (disabled if not a terminal on stderr)
if [[ -t 2 ]]; then
	GREEN='\033[0;32m'
	YELLOW='\033[0;33m'
	RED='\033[0;31m'
	NC='\033[0m'
else
	GREEN='' YELLOW='' RED='' NC=''
fi

log_info() { echo -e "${GREEN}[mise-backend]${NC} $*" >&2; }
log_warn() { echo -e "${YELLOW}[mise-backend]${NC} $*" >&2; }
log_error() { echo -e "${RED}[mise-backend]${NC} $*" >&2; }

# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------

find_mise() {
	if command -v mise >/dev/null 2>&1; then
		command -v mise
		return 0
	fi
	# Check common locations
	local locations=(
		"$HOME/.local/bin/mise"
		"$HOME/.local/share/mise/bin/mise"
	)
	for loc in "${locations[@]}"; do
		if [[ -x "$loc" ]]; then
			echo "$loc"
			return 0
		fi
	done
	return 1
}

get_mise_prefix() {
	local plugin="$1"
	local version="$2"

	local mise_cmd
	mise_cmd=$(find_mise) || return 1

	# mise where <plugin>@<version> returns the install path
	$mise_cmd where "$plugin@$version" 2>/dev/null && return 0

	# Fallback: check the standard install directory
	local install_dir="$HOME/.local/share/mise/installs/$plugin/$version"
	if [[ -d "$install_dir" ]]; then
		echo "$install_dir"
		return 0
	fi

	return 1
}

# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------

action_install() {
	local plugin="$1"
	local version="$2"
	local result_file="$3"
	shift 3

	local dry_run="false"
	while [[ $# -gt 0 ]]; do
		case "$1" in
		--dry-run) dry_run="true" ;;
		*) log_warn "Unknown flag: $1" ;;
		esac
		shift
	done

	if [[ "$dry_run" == "true" ]]; then
		log_info "[dry-run] Would install $plugin@$version via mise"
		echo "/dry-run/prefix/mise/$plugin/$version" >"$result_file"
		return 0
	fi

	local mise_cmd
	mise_cmd=$(find_mise) || {
		log_error "mise not found"
		return 1
	}

	# Trust the current directory's config
	$mise_cmd trust -y . 2>/dev/null >&2 || true

	# Install the tool
	log_info "Installing $plugin@$version via mise..."
	if ! $mise_cmd install "$plugin@$version" >&2; then
		log_error "Failed to install $plugin@$version"
		return 1
	fi

	# Get the prefix
	local prefix
	prefix=$(get_mise_prefix "$plugin" "$version") || {
		log_error "Could not determine prefix for $plugin@$version"
		return 1
	}

	echo "$prefix" >"$result_file"
	log_info "$plugin@$version prefix: $prefix"
}

action_check() {
	local plugin="$1"

	if find_mise >/dev/null 2>&1; then
		log_info "mise is available"
		return 0
	else
		log_info "mise is NOT available"
		return 1
	fi
}

action_prefix() {
	local plugin="$1"
	local version="$2"
	local result_file="$3"

	local prefix
	prefix=$(get_mise_prefix "$plugin" "$version") || {
		log_error "Could not determine prefix for $plugin@$version"
		return 1
	}

	echo "$prefix" >"$result_file"
	log_info "$plugin@$version prefix: $prefix"
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

main() {
	if [[ $# -lt 1 ]]; then
		log_error "Usage: mise-backend.sh <install|check|prefix> <plugin> [args...]"
		return 1
	fi

	local action="$1"
	shift

	case "$action" in
	install) action_install "$@" ;;
	check) action_check "$@" ;;
	prefix) action_prefix "$@" ;;
	*)
		log_error "Unknown action: $action"
		return 1
		;;
	esac
}

main "$@"
