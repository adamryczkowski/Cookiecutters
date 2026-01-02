#!/usr/bin/env bash
# spack-ensure.sh - Ensure Spack is installed and the project environment is ready
# This script is called by the justfile to bootstrap Spack if needed.
# For Flutter + C++ FFI projects, this ensures the C++ toolchain is available.
#
# ARCHITECTURE NOTE:
# This script contains bash-based version compatibility logic that mirrors the Python
# implementation in the Cookiecutters repository's version-discovery module.
#
# Tool responsibilities:
# - Spack: C++ toolchain (gcc, llvm, cmake, ninja) - managed by this script
# - mise: Flutter, Java, Android SDK - managed separately via mise.toml
#
# Tool-specific compatibility rules:
#   - gcc/llvm/clang: major version match is enough (e.g., 21.x matches 21)
#   - cmake/ninja: major.minor must match

set -euo pipefail

# Configuration
SPACK_USER_DIR="${SPACK_USER_DIR:-$HOME/.local/share/spack}"
SPACK_RELEASE_BRANCH="${SPACK_RELEASE_BRANCH:-releases/v1.1}"
SPACK_REPO_URL="${SPACK_REPO_URL:-https://github.com/spack/spack.git}"

# Compiler configuration from cookiecutter
GCC_VERSION="{{ cookiecutter._gcc_version }}"
LLVM_VERSION="{{ cookiecutter._llvm_version }}"

# Build tools configuration from cookiecutter
CMAKE_VERSION="{{ cookiecutter._cmake_version }}"
NINJA_VERSION="{{ cookiecutter._ninja_version }}"

# Minimum versions for modern C++ support
MIN_GCC_VERSION=14
MIN_LLVM_VERSION=18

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
	echo -e "${GREEN}[spack-ensure]${NC} $*"
}

function log_warn() {
	echo -e "${YELLOW}[spack-ensure]${NC} $*" >&2
}

function log_error() {
	echo -e "${RED}[spack-ensure]${NC} $*" >&2
}

# Validate compiler version meets requirements
function validate_gcc_version() {
	local gcc_version="$1"
	
	# Extract major version
	local major_version
	major_version=$(echo "$gcc_version" | cut -d. -f1)
	
	if [[ "$major_version" -lt "$MIN_GCC_VERSION" ]]; then
		log_error "GCC version $gcc_version does not meet requirements. Minimum required: $MIN_GCC_VERSION"
		return 1
	fi
	
	log_info "GCC version $gcc_version meets requirements"
	return 0
}

function validate_llvm_version() {
	local llvm_version="$1"
	
	# Extract major version
	local major_version
	major_version=$(echo "$llvm_version" | cut -d. -f1)
	
	if [[ "$major_version" -lt "$MIN_LLVM_VERSION" ]]; then
		log_error "LLVM/Clang version $llvm_version does not meet requirements. Minimum required: $MIN_LLVM_VERSION"
		return 1
	fi
	
	log_info "LLVM version $llvm_version meets requirements"
	return 0
}

# Find Spack installation
function find_spack() {
	# Check if spack is already in PATH
	if command -v spack >/dev/null 2>&1; then
		echo "system"
		return 0
	fi

	# Check user-local installation
	if [[ -x "$SPACK_USER_DIR/bin/spack" ]]; then
		echo "$SPACK_USER_DIR"
		return 0
	fi

	# Not found
	return 1
}

# Install Spack to user directory
function install_spack() {
	log_info "Installing Spack to $SPACK_USER_DIR..."

	# Ensure parent directory exists
	mkdir -p "$(dirname "$SPACK_USER_DIR")"

	# Clone with shallow depth for faster download, using stable release branch
	if ! git clone --depth=2 --branch "$SPACK_RELEASE_BRANCH" "$SPACK_REPO_URL" "$SPACK_USER_DIR"; then
		log_error "Failed to clone Spack repository"
		return 1
	fi

	log_info "Spack installed successfully to $SPACK_USER_DIR"
	log_info "Using release branch: $SPACK_RELEASE_BRANCH"
}

# Source Spack setup script and export for current shell
function setup_spack_env() {
	local spack_root="$1"

	if [[ "$spack_root" == "system" ]]; then
		# Spack is already in PATH, just verify it works
		if ! spack --version >/dev/null 2>&1; then
			log_error "Spack command found but not working"
			return 1
		fi
		log_info "Using system Spack: $(command -v spack)"
		return 0
	fi

	# Source the setup script
	local setup_script="$spack_root/share/spack/setup-env.sh"
	if [[ ! -f "$setup_script" ]]; then
		log_error "Spack setup script not found: $setup_script"
		return 1
	fi

	# shellcheck disable=SC1090
	source "$setup_script"
	log_info "Spack environment sourced from $spack_root"
}

# Ensure a compiler is available in Spack
function ensure_compiler() {
	local spack_pkg="$1"
	
	log_info "Checking for $spack_pkg in Spack..."
	
	# Extract package name and version (e.g., "llvm@20.1.8" -> "llvm" and "20.1.8")
	local pkg_name="${spack_pkg%%@*}"
	local pkg_version="${spack_pkg#*@}"
	
	# Extract major version for compatibility check (e.g., "20.1.8" -> "20")
	local major_version="${pkg_version%%.*}"
	
	# First, check if exact version is already installed
	if spack find "$spack_pkg" >/dev/null 2>&1; then
		log_info "$spack_pkg is already installed in Spack"
		return 0
	fi
	
	# For compilers (gcc, llvm), check if a compatible version (same major or higher) is installed
	if [[ "$pkg_name" == "gcc" ]] || [[ "$pkg_name" == "llvm" ]]; then
		local compatible_spec="${pkg_name}@${major_version}:"
		if spack find "$compatible_spec" >/dev/null 2>&1; then
			local installed_version
			installed_version=$(spack find --format "{version}" "$compatible_spec" 2>/dev/null | head -1)
			log_info "Found compatible $pkg_name version: $installed_version (requested: $pkg_version)"
			log_info "Reusing installed $pkg_name@$installed_version instead of building $spack_pkg"
			return 0
		fi
	fi
	
	log_info "Installing $spack_pkg via Spack (this may take a while)..."
	
	if ! spack install "$spack_pkg"; then
		log_error "Failed to install $spack_pkg"
		return 1
	fi
	
	log_info "$spack_pkg installed successfully"
	return 0
}

# Ensure both compilers are available
function ensure_compilers() {
	local gcc_version="$1"
	local llvm_version="$2"
	
	# Install GCC
	ensure_compiler "gcc@${gcc_version}"
	
	# Install LLVM
	ensure_compiler "llvm@${llvm_version}"
	
	# Register all compilers with Spack
	log_info "Registering compilers with Spack..."
	spack compiler find 2>/dev/null || true
	
	return 0
}

# Ensure build tools are available
function ensure_build_tools() {
	local cmake_version="$1"
	local ninja_version="$2"
	
	log_info "Checking for cmake@=${cmake_version} in Spack..."
	
	# Check if cmake is already installed (exact version)
	if ! spack find "cmake@=${cmake_version}" >/dev/null 2>&1; then
		log_info "Installing cmake@=${cmake_version} via Spack..."
		if ! spack install "cmake@=${cmake_version}"; then
			log_error "Failed to install cmake@=${cmake_version}"
			return 1
		fi
		log_info "cmake@=${cmake_version} installed successfully"
	else
		log_info "cmake@=${cmake_version} is already installed in Spack"
	fi
	
	log_info "Checking for ninja@=${ninja_version} in Spack..."
	
	# Check if ninja is already installed (exact version)
	if ! spack find "ninja@=${ninja_version}" >/dev/null 2>&1; then
		log_info "Installing ninja@=${ninja_version} via Spack..."
		if ! spack install "ninja@=${ninja_version}"; then
			log_error "Failed to install ninja@=${ninja_version}"
			return 1
		fi
		log_info "ninja@=${ninja_version} installed successfully"
	else
		log_info "ninja@=${ninja_version} is already installed in Spack"
	fi
	
	return 0
}

# Detect and register external (system-installed) packages
function detect_external_packages() {
	log_info "Detecting system-installed packages..."
	
	# Run spack external find to detect common packages
	if spack external find --not-buildable cppcheck valgrind 2>/dev/null; then
		log_info "External packages detected and registered"
	else
		log_warn "Some external packages could not be detected (this is normal if they're not installed)"
	fi
	# Detect cmake and ninja without --not-buildable so Spack can still build
	# specific versions if the system version doesn't match
	spack external find cmake ninja 2>/dev/null || true
}

# Ensure project environment exists and is concretized
function ensure_project_env() {
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

	if [[ ! -f "$project_dir/spack.yaml" ]]; then
		log_warn "No spack.yaml found in project root, skipping environment setup"
		return 0
	fi

	cd "$project_dir"

	# Check if environment is already fully set up
	if [[ -d ".spack-env" ]] && [[ -f "spack.lock" ]] && [[ -f ".spack-activate.sh" ]]; then
		# Check for cmake and ninja in the view
		local cmake_bin=".spack-env/view/bin/cmake"
		local ninja_bin=".spack-env/view/bin/ninja"
		
		if [[ -x "$cmake_bin" ]] && [[ -x "$ninja_bin" ]]; then
			log_info "Spack environment already set up with build tools"
			return 0
		fi
	fi

	# Detect external packages before concretizing
	detect_external_packages

	# Concretize if needed
	if [[ ! -f "spack.lock" ]]; then
		log_info "Setting up Spack environment..."

		if ! spack -e . concretize --reuse 2>&1; then
			log_error "Failed to concretize Spack environment"
			return 1
		fi

		log_info "Environment concretized successfully"
	fi

	# Install packages if not already installed
	log_info "Installing Spack packages (this may take a while on first run)..."
	if ! spack -e . install 2>&1; then
		log_error "Failed to install Spack packages"
		return 1
	fi

	log_info "Spack packages installed successfully"

	# Generate activation script for use by justfile
	generate_activation_script "$project_dir"
}

# Generate a script that can be sourced to activate the Spack environment
function generate_activation_script() {
	local project_dir="$1"
	local activate_script="$project_dir/.spack-activate.sh"

	cat > "$activate_script" << 'EOF'
# Auto-generated Spack activation script
# Source this file to activate the Spack environment

_SPACK_ENSURE_DIR="${SPACK_USER_DIR:-$HOME/.local/share/spack}"

# Find and source Spack
if command -v spack >/dev/null 2>&1; then
    : # Spack already available
elif [[ -f "$_SPACK_ENSURE_DIR/share/spack/setup-env.sh" ]]; then
    # shellcheck disable=SC1091
    source "$_SPACK_ENSURE_DIR/share/spack/setup-env.sh"
fi

# Activate the project environment if spack.yaml exists
if command -v spack >/dev/null 2>&1 && [[ -f "spack.yaml" ]]; then
    spack env activate . 2>/dev/null || true
fi

unset _SPACK_ENSURE_DIR
EOF

	chmod +x "$activate_script"
	log_info "Generated activation script: $activate_script"
}

# Check if environment is already fully set up (fast path)
function is_environment_ready() {
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

	# All these files/directories must exist
	if [[ ! -d "$project_dir/.spack-env" ]] || \
	   [[ ! -f "$project_dir/spack.lock" ]] || \
	   [[ ! -f "$project_dir/.spack-activate.sh" ]]; then
		return 1
	fi

	# Check if the view directory exists and has content
	local view_bin="$project_dir/.spack-env/view/bin"
	local cmake_bin="$view_bin/cmake"

	if [[ -d "$view_bin" ]] && [[ -x "$cmake_bin" ]]; then
		return 0
	fi

	return 1
}

# Main entry point
function main() {
	local spack_location

	# Fast path: if environment is already fully set up, skip everything
	if is_environment_ready; then
		log_info "Spack environment already fully configured, skipping setup"
		return 0
	fi

	# Validate compiler versions meet requirements
	if [[ -n "$GCC_VERSION" ]]; then
		if ! validate_gcc_version "$GCC_VERSION"; then
			exit 1
		fi
	fi
	
	if [[ -n "$LLVM_VERSION" ]]; then
		if ! validate_llvm_version "$LLVM_VERSION"; then
			exit 1
		fi
	fi

	# Find or install Spack
	if spack_location=$(find_spack); then
		log_info "Found Spack at: $spack_location"
	else
		log_info "Spack not found, installing..."
		install_spack
		spack_location="$SPACK_USER_DIR"
	fi

	# Set up Spack environment
	setup_spack_env "$spack_location"

	# Ensure both compilers are available
	if [[ -n "$GCC_VERSION" ]] && [[ -n "$LLVM_VERSION" ]]; then
		ensure_compilers "$GCC_VERSION" "$LLVM_VERSION"
	fi

	# Ensure build tools are available
	if [[ -n "$CMAKE_VERSION" ]] && [[ -n "$NINJA_VERSION" ]]; then
		ensure_build_tools "$CMAKE_VERSION" "$NINJA_VERSION"
	fi

	# Ensure project environment
	ensure_project_env
}

main "$@"
