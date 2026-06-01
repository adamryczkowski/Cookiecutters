#!/usr/bin/env bash
# vcpkg-backend.sh -- vcpkg backend for pkg-ensure.sh
#
# Interface:
#   bash vcpkg-backend.sh install <package> <version> <result_file> [--dry-run]
#   bash vcpkg-backend.sh check   <package>
#   bash vcpkg-backend.sh prefix  <result_file>
#
# vcpkg installs packages into $VCPKG_ROOT/installed/<triplet>/
# This backend installs the requested package and reports the installed prefix.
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

log_info() { echo -e "${GREEN}[vcpkg-backend]${NC} $*" >&2; }
log_warn() { echo -e "${YELLOW}[vcpkg-backend]${NC} $*" >&2; }
log_error() { echo -e "${RED}[vcpkg-backend]${NC} $*" >&2; }

# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------

find_vcpkg() {
	if command -v vcpkg >/dev/null 2>&1; then
		command -v vcpkg
		return 0
	fi
	# Check VCPKG_ROOT
	if [[ -n "${VCPKG_ROOT:-}" ]] && [[ -x "$VCPKG_ROOT/vcpkg" ]]; then
		echo "$VCPKG_ROOT/vcpkg"
		return 0
	fi
	# Check common locations
	local locations=(
		"$HOME/vcpkg/vcpkg"
		"/opt/vcpkg/vcpkg"
	)
	for loc in "${locations[@]}"; do
		if [[ -x "$loc" ]]; then
			echo "$loc"
			return 0
		fi
	done
	return 1
}

get_vcpkg_root() {
	if [[ -n "${VCPKG_ROOT:-}" ]]; then
		echo "$VCPKG_ROOT"
		return 0
	fi
	local vcpkg_cmd
	vcpkg_cmd=$(find_vcpkg) || return 1
	# vcpkg root is the parent directory of the vcpkg binary
	dirname "$vcpkg_cmd"
}

get_default_triplet() {
	local vcpkg_cmd="$1"
	# Use VCPKG_DEFAULT_TRIPLET if set, otherwise detect
	if [[ -n "${VCPKG_DEFAULT_TRIPLET:-}" ]]; then
		echo "$VCPKG_DEFAULT_TRIPLET"
		return 0
	fi
	# Detect based on platform
	local arch
	arch="$(uname -m)"
	local os
	os="$(uname -s)"
	case "$os" in
	Linux)
		case "$arch" in
		x86_64) echo "x64-linux" ;;
		aarch64) echo "arm64-linux" ;;
		*) echo "x64-linux" ;;
		esac
		;;
	Darwin)
		case "$arch" in
		arm64) echo "arm64-osx" ;;
		*) echo "x64-osx" ;;
		esac
		;;
	*) echo "x64-linux" ;;
	esac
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
		--versioned | --version-format=*) ;; # accepted but not used by vcpkg
		*) log_warn "Unknown flag: $1" ;;
		esac
		shift
	done

	if [[ "$dry_run" == "true" ]]; then
		log_info "[dry-run] Would install $package via vcpkg"
		echo "/dry-run/prefix/vcpkg/$package/$version" >"$result_file"
		return 0
	fi

	local vcpkg_cmd
	vcpkg_cmd=$(find_vcpkg) || {
		log_error "vcpkg not found"
		return 1
	}

	local vcpkg_root
	vcpkg_root=$(get_vcpkg_root) || {
		log_error "Could not determine VCPKG_ROOT"
		return 1
	}

	local triplet
	triplet=$(get_default_triplet "$vcpkg_cmd")

	# Install the package
	log_info "Installing $package via vcpkg (triplet: $triplet)..."
	if ! $vcpkg_cmd install "$package:$triplet" >&2; then
		log_error "Failed to install $package:$triplet"
		return 1
	fi

	# Report the installed prefix
	local prefix="$vcpkg_root/installed/$triplet"
	if [[ ! -d "$prefix" ]]; then
		log_error "vcpkg installed prefix not found: $prefix"
		return 1
	fi

	echo "$prefix" >"$result_file"
	log_info "$package prefix: $prefix"
}

action_check() {
	local package="$1"

	if find_vcpkg >/dev/null 2>&1; then
		log_info "vcpkg is available"
		return 0
	else
		log_info "vcpkg is NOT available"
		return 1
	fi
}

action_prefix() {
	local result_file="$1"

	local vcpkg_root
	vcpkg_root=$(get_vcpkg_root) || {
		log_error "Could not determine VCPKG_ROOT"
		return 1
	}

	local vcpkg_cmd
	vcpkg_cmd=$(find_vcpkg) || {
		log_error "vcpkg not found"
		return 1
	}

	local triplet
	triplet=$(get_default_triplet "$vcpkg_cmd")

	local prefix="$vcpkg_root/installed/$triplet"
	if [[ -d "$prefix" ]]; then
		echo "$prefix" >"$result_file"
		log_info "vcpkg prefix: $prefix"
		return 0
	fi

	log_error "vcpkg installed prefix not found: $prefix"
	return 1
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

main() {
	if [[ $# -lt 1 ]]; then
		log_error "Usage: vcpkg-backend.sh <install|check|prefix> [args...]"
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
