#!/usr/bin/env bash
# spack-backend.sh -- Spack backend for pkg-ensure.sh
#
# Interface:
#   bash spack-backend.sh install <spec> <version> <result_file> [--dry-run]
#   bash spack-backend.sh check   <spec>
#   bash spack-backend.sh prefix  <result_file>
#
# Unlike brew which installs individual formulas, Spack operates on the
# environment defined by spack.yaml. This backend:
#   - Ensures Spack is installed (delegates to spack-ensure.sh if present)
#   - Runs spack -e . install for the environment
#   - Reports the Spack view path as the prefix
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

log_info() { echo -e "${GREEN}[spack-backend]${NC} $*" >&2; }
log_warn() { echo -e "${YELLOW}[spack-backend]${NC} $*" >&2; }
log_error() { echo -e "${RED}[spack-backend]${NC} $*" >&2; }

# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------

find_spack() {
	if command -v spack >/dev/null 2>&1; then
		command -v spack
		return 0
	fi
	# Check common install location
	local spack_dir="${HOME}/.local/share/spack"
	if [[ -x "$spack_dir/bin/spack" ]]; then
		echo "$spack_dir/bin/spack"
		return 0
	fi
	return 1
}

ensure_spack() {
	# If spack-ensure.sh exists in the project's scripts dir, use it
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

	if [[ -f "$project_dir/spack-ensure.sh" ]]; then
		log_info "Bootstrapping Spack via spack-ensure.sh..."
		bash "$project_dir/spack-ensure.sh" >&2
		return $?
	fi

	if find_spack >/dev/null 2>&1; then
		return 0
	fi

	log_error "Spack not found and no spack-ensure.sh bootstrap script available"
	return 1
}

get_spack_view_path() {
	local project_dir="$1"
	# The Spack view is typically at .spack-env/view
	local view_path="$project_dir/.spack-env/view"
	if [[ -d "$view_path" ]]; then
		echo "$view_path"
		return 0
	fi
	return 1
}

# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------

action_install() {
	local spec="$1"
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

	local project_dir
	project_dir="$(pwd)"

	if [[ "$dry_run" == "true" ]]; then
		log_info "[dry-run] Would install $spec@$version via Spack environment"
		echo "/dry-run/prefix/.spack-env/view" >"$result_file"
		return 0
	fi

	# Ensure Spack is available
	ensure_spack || return 1

	local spack_cmd
	spack_cmd=$(find_spack) || {
		log_error "Spack not found after bootstrap"
		return 1
	}

	# Check if spack.yaml exists
	if [[ ! -f "$project_dir/spack.yaml" ]]; then
		log_error "No spack.yaml found in $project_dir"
		return 1
	fi

	# Install the Spack environment
	log_info "Installing Spack environment (includes $spec)..."
	$spack_cmd -e "$project_dir" install >&2 || {
		log_error "Spack install failed"
		return 1
	}

	# Generate activation script if spack-ensure.sh did not
	if [[ ! -f "$project_dir/.spack-activate.sh" ]]; then
		local view_path
		view_path=$(get_spack_view_path "$project_dir") || {
			log_error "Spack view not found after install"
			return 1
		}
		log_info "Spack view at: $view_path"
	fi

	# Report the view path as the prefix
	local view_path
	view_path=$(get_spack_view_path "$project_dir") || {
		log_error "Spack view not found"
		return 1
	}

	echo "$view_path" >"$result_file"
	log_info "Spack environment prefix: $view_path"
}

action_check() {
	local spec="$1"

	if find_spack >/dev/null 2>&1; then
		log_info "Spack is available"
		return 0
	else
		log_info "Spack is NOT available"
		return 1
	fi
}

action_prefix() {
	local result_file="$1"

	local project_dir
	project_dir="$(pwd)"

	local view_path
	view_path=$(get_spack_view_path "$project_dir") || {
		log_error "Spack view not found in $project_dir"
		return 1
	}

	echo "$view_path" >"$result_file"
	log_info "Spack view prefix: $view_path"
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

main() {
	if [[ $# -lt 1 ]]; then
		log_error "Usage: spack-backend.sh <install|check|prefix> [args...]"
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
