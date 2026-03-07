#!/usr/bin/env bash
# rust-ensure.sh - Ensure Rust toolchain is available
# This script checks for existing Rust installation and provisions if needed.

set -euo pipefail

# Colors for output
if [[ -t 1 ]]; then
	GREEN='\033[0;32m'
	YELLOW='\033[0;33m'
	RED='\033[0;31m'
	NC='\033[0m'
else
	GREEN='' YELLOW='' RED='' NC=''
fi

log_info() { echo -e "${GREEN}[rust-ensure]${NC} $*"; }
log_warn() { echo -e "${YELLOW}[rust-ensure]${NC} $*" >&2; }
log_error() { echo -e "${RED}[rust-ensure]${NC} $*" >&2; }

get_rust_version() {
	# Tries spack.yaml first: grep for rust@X.Y.Z pattern
	# Falls back to mise.toml: grep for rust = "X.Y.Z" or version = "X.Y.Z" pattern
	# Returns: version string (e.g., "1.75.0") or empty string
	# Note: Uses grep -E (extended regex) for cross-platform compatibility
	#       (grep -P is GNU-only, not available on macOS BSD grep)
	local version=""
	if [ -f "spack.yaml" ]; then
		version=$(grep -oE 'rust@[0-9]+\.[0-9]+\.[0-9]+' spack.yaml 2>/dev/null | head -1 | sed 's/rust@//' || true)
	fi
	if [ -z "$version" ] && [ -f "mise.toml" ]; then
		# Try rust = "X.Y.Z" format first (e.g., [tools] section)
		version=$(grep -E 'rust.*=.*"[0-9]+\.[0-9]+\.[0-9]+"' mise.toml 2>/dev/null | head -1 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' || true)
		if [ -z "$version" ]; then
			# Try version = "X.Y.Z" format (e.g., [tools.rust] section)
			version=$(grep -E 'version.*=.*"[0-9]+\.[0-9]+\.[0-9]+"' mise.toml 2>/dev/null | head -1 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' || true)
		fi
	fi
	echo "$version"
}

check_rust_version() {
	local required_version
	required_version=$(get_rust_version)

	# If no version specified, skip version check
	if [[ -z "$required_version" ]]; then
		log_warn "No Rust version specified in spack.yaml or mise.toml"
		return 1
	fi

	local required_major_minor="${required_version%.*}"

	if command -v rustc >/dev/null 2>&1; then
		local version
		version=$(rustc --version | grep -oE '[0-9]+\.[0-9]+\.[0-9]+')
		local major_minor="${version%.*}"

		if [[ "$major_minor" == "$required_major_minor" ]]; then
			log_info "Found compatible Rust: $version"
			return 0
		else
			log_warn "Found Rust $version, but $required_version required"
		fi
	fi
	return 1
}

check_components() {
	command -v rustfmt >/dev/null 2>&1 &&
		command -v cargo-clippy >/dev/null 2>&1
}

is_environment_ready() {
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

	# Check for Spack environment
	if [[ -d "$project_dir/.spack-env" ]] &&
		[[ -f "$project_dir/spack.lock" ]] &&
		[[ -f "$project_dir/.spack-activate.sh" ]]; then
		return 0
	fi

	# Check for mise environment
	if [[ -d "$project_dir/.mise" ]] &&
		command -v mise >/dev/null 2>&1; then
		return 0
	fi

	return 1
}

provision_mise() {
	log_info "Provisioning via mise..."
	mise trust
	mise install

	# Install cargo tools
	if [[ -f "./scripts/install-cargo-tools.sh" ]]; then
		mise exec -- bash ./scripts/install-cargo-tools.sh
	fi
}

provision_spack() {
	log_info "Provisioning via Spack..."

	# Find or initialize Spack
	if ! command -v spack >/dev/null 2>&1; then
		local spack_dir="${SPACK_USER_DIR:-$HOME/.local/share/spack}"
		if [[ -x "$spack_dir/bin/spack" ]]; then
			# shellcheck disable=SC1091
			source "$spack_dir/share/spack/setup-env.sh"
		else
			log_error "Spack not found. Please install Spack first."
			exit 1
		fi
	fi

	# Concretize and install
	spack -e . concretize --reuse
	spack -e . install

	# Generate activation script
	generate_activation_script

	# Install cargo tools
	if [[ -f "./scripts/install-cargo-tools.sh" ]]; then
		bash ./scripts/install-cargo-tools.sh
	fi
}

generate_activation_script() {
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
	local activate_script="$project_dir/.spack-activate.sh"

	cat >"$activate_script" <<'EOF'
# Auto-generated Spack activation script
_SPACK_ENSURE_DIR="${SPACK_USER_DIR:-$HOME/.local/share/spack}"

if command -v spack >/dev/null 2>&1; then
    : # Spack already available
elif [[ -f "$_SPACK_ENSURE_DIR/share/spack/setup-env.sh" ]]; then
    # shellcheck disable=SC1091
    source "$_SPACK_ENSURE_DIR/share/spack/setup-env.sh"
fi

if command -v spack >/dev/null 2>&1 && [[ -f "spack.yaml" ]]; then
    spack env activate . 2>/dev/null || true
fi

unset _SPACK_ENSURE_DIR
EOF

	chmod +x "$activate_script"
	log_info "Generated activation script: $activate_script"
}

main() {
	# Fast path: if environment is already set up, skip
	if is_environment_ready; then
		log_info "Rust environment already configured"
		return 0
	fi

	# Check if compatible Rust is already available
	if check_rust_version && check_components; then
		log_info "Rust environment is ready"
		# Still install cargo tools if needed
		if [[ -f "./scripts/install-cargo-tools.sh" ]]; then
			bash ./scripts/install-cargo-tools.sh
		fi
		return 0
	fi

	# Provisioning needed - prefer mise if available
	if command -v mise >/dev/null 2>&1 && [[ -f "mise.toml" ]]; then
		provision_mise
	elif command -v spack >/dev/null 2>&1 && [[ -f "spack.yaml" ]]; then
		provision_spack
	elif [[ -f "mise.toml" ]]; then
		log_error "mise.toml found but mise not installed. Please install mise first:"
		log_error "  curl https://mise.run | sh"
		exit 1
	elif [[ -f "spack.yaml" ]]; then
		log_error "spack.yaml found but Spack not installed."
		exit 1
	else
		log_error "No provisioning method available. Please install mise or Spack."
		exit 1
	fi
}

# Only run main when script is executed directly, not when sourced
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
	main "$@"
fi
