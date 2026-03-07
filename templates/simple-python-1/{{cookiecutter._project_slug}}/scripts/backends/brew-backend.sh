#!/usr/bin/env bash
# brew-backend.sh -- Homebrew backend for pkg-ensure.sh
#
# Interface:
#   bash brew-backend.sh install <formula> <version> <result_file> [--versioned] [--dry-run]
#   bash brew-backend.sh check   <formula> [--versioned]
#   bash brew-backend.sh prefix  <formula> <result_file> [--versioned]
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

log_info() { echo -e "${GREEN}[brew-backend]${NC} $*" >&2; }
log_warn() { echo -e "${YELLOW}[brew-backend]${NC} $*" >&2; }
log_error() { echo -e "${RED}[brew-backend]${NC} $*" >&2; }

# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------

find_brew() {
	if command -v brew >/dev/null 2>&1; then
		command -v brew
		return 0
	fi
	local locations=(
		"/opt/homebrew/bin/brew"
		"/usr/local/bin/brew"
		"/home/linuxbrew/.linuxbrew/bin/brew"
	)
	for loc in "${locations[@]}"; do
		if [[ -x "$loc" ]]; then
			echo "$loc"
			return 0
		fi
	done
	return 1
}

# Resolve the effective formula name, applying version suffix if --versioned.
# e.g., formula="python@3", version="3.12.5", versioned=true -> "python@3.12"
resolve_formula() {
	local formula="$1"
	local version="$2"
	local versioned="${3:-false}"
	local version_format="${4:-major.minor}"

	if [[ "$versioned" == "true" ]]; then
		local base_name="${formula%%@*}"
		local major minor
		IFS='.' read -r major minor _ <<<"$version"
		if [[ "$version_format" == "major" ]]; then
			echo "${base_name}@${major}"
		else
			# Default: major.minor
			echo "${base_name}@${major}.${minor}"
		fi
	else
		echo "$formula"
	fi
}

brew_is_installed() {
	local brew_cmd="$1"
	local formula="$2"
	$brew_cmd list --versions "$formula" >/dev/null 2>&1
}

brew_install() {
	local brew_cmd="$1"
	local formula="$2"

	if brew_is_installed "$brew_cmd" "$formula"; then
		log_info "$formula is already installed"
		return 0
	fi

	log_info "Installing $formula..."
	if ! $brew_cmd install "$formula" >&2; then
		log_error "Failed to install $formula"
		return 1
	fi
	log_info "$formula installed successfully"
}

brew_get_prefix() {
	local brew_cmd="$1"
	local formula="$2"
	$brew_cmd --prefix "$formula" 2>/dev/null
}

# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------

action_install() {
	local formula="$1"
	local version="$2"
	local result_file="$3"
	shift 3

	local versioned="false"
	local dry_run="false"
	local version_format="major.minor"
	while [[ $# -gt 0 ]]; do
		case "$1" in
		--versioned) versioned="true" ;;
		--dry-run) dry_run="true" ;;
		--version-format=*) version_format="${1#*=}" ;;
		*) log_warn "Unknown flag: $1" ;;
		esac
		shift
	done

	local effective_formula
	effective_formula=$(resolve_formula "$formula" "$version" "$versioned" "$version_format")

	if [[ "$dry_run" == "true" ]]; then
		log_info "[dry-run] Would install $effective_formula"
		echo "/dry-run/prefix/$effective_formula" >"$result_file"
		return 0
	fi

	local brew_cmd
	brew_cmd=$(find_brew) || {
		log_error "brew not found"
		return 1
	}

	brew_install "$brew_cmd" "$effective_formula" || return 1

	local prefix
	prefix=$(brew_get_prefix "$brew_cmd" "$effective_formula") || {
		log_error "Could not determine prefix for $effective_formula"
		return 1
	}

	echo "$prefix" >"$result_file"
	log_info "$effective_formula prefix: $prefix"
}

action_check() {
	local formula="$1"
	shift

	local versioned="false"
	while [[ $# -gt 0 ]]; do
		case "$1" in
		--versioned) versioned="true" ;;
		*) ;;
		esac
		shift
	done

	local brew_cmd
	brew_cmd=$(find_brew) || {
		log_error "brew not found"
		return 1
	}

	if brew_is_installed "$brew_cmd" "$formula"; then
		log_info "$formula is installed"
		return 0
	else
		log_info "$formula is NOT installed"
		return 1
	fi
}

action_prefix() {
	local formula="$1"
	local result_file="$2"
	shift 2

	local versioned="false"
	while [[ $# -gt 0 ]]; do
		case "$1" in
		--versioned) versioned="true" ;;
		*) ;;
		esac
		shift
	done

	local brew_cmd
	brew_cmd=$(find_brew) || {
		log_error "brew not found"
		return 1
	}

	local prefix
	prefix=$(brew_get_prefix "$brew_cmd" "$formula") || {
		log_error "Could not determine prefix for $formula"
		return 1
	}

	echo "$prefix" >"$result_file"
	log_info "$formula prefix: $prefix"
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

main() {
	if [[ $# -lt 1 ]]; then
		log_error "Usage: brew-backend.sh <install|check|prefix> <formula> [args...]"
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
