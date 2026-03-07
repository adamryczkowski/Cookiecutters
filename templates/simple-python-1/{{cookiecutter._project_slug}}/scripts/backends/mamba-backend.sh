#!/usr/bin/env bash
# mamba-backend.sh -- Mamba/Conda backend for pkg-ensure.sh
#
# STUB: Mamba operates on full environments (environment.yml) rather than
# individual packages. Full implementation deferred to Phase B.
#
# Interface (matches other backends for dispatcher compatibility):
#   bash mamba-backend.sh install <package> <version> <result_file> [--dry-run]
#   bash mamba-backend.sh check   <package>
#   bash mamba-backend.sh prefix  <result_file>
#
# All human-readable output goes to stderr.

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

log_info() { echo -e "${GREEN}[mamba-backend]${NC} $*" >&2; }
log_warn() { echo -e "${YELLOW}[mamba-backend]${NC} $*" >&2; }
log_error() { echo -e "${RED}[mamba-backend]${NC} $*" >&2; }

# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------

find_mamba() {
	for cmd in micromamba mamba conda; do
		if command -v "$cmd" >/dev/null 2>&1; then
			command -v "$cmd"
			return 0
		fi
	done
	return 1
}

# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------

action_install() {
	local package="$1"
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
		log_info "[dry-run] Would install $package=$version via mamba (stub)"
		echo "/dry-run/prefix/mamba/$package/$version" >"$result_file"
		return 0
	fi

	# Mamba backend is not yet implemented for individual package installs.
	# Mamba operates on full environments defined by environment.yml.
	# The legacy mamba-ensure.sh code path should be used instead.
	log_warn "Mamba backend per-tool install not yet implemented."
	log_warn "Use the legacy mamba-ensure.sh code path for mamba environments."
	log_warn "Skipping $package=$version -- dispatcher will try next backend."
	return 1
}

action_check() {
	local package="$1"

	if find_mamba >/dev/null 2>&1; then
		log_info "mamba/conda is available"
		return 0
	else
		log_info "mamba/conda is NOT available"
		return 1
	fi
}

action_prefix() {
	local result_file="$1"

	# Check for an existing mamba activation script
	local project_dir
	project_dir="$(pwd)"

	if [[ -f "$project_dir/.mamba-activate.sh" ]]; then
		# Parse the prefix from the activation script
		# shellcheck disable=SC1091
		local mamba_prefix
		mamba_prefix=$(grep 'CONDA_PREFIX=' "$project_dir/.mamba-activate.sh" | head -1 | cut -d= -f2- | tr -d '"' || true)
		if [[ -n "$mamba_prefix" ]] && [[ -d "$mamba_prefix" ]]; then
			echo "$mamba_prefix" >"$result_file"
			log_info "Mamba prefix: $mamba_prefix"
			return 0
		fi
	fi

	log_error "Mamba environment prefix not found"
	return 1
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

main() {
	if [[ $# -lt 1 ]]; then
		log_error "Usage: mamba-backend.sh <install|check|prefix> [args...]"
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
