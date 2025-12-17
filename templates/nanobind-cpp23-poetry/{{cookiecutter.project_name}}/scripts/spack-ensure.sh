#!/usr/bin/env bash
# spack-ensure.sh - Ensure Spack is installed and the project environment is ready
# This script is called by the justfile to bootstrap Spack if needed.
# For nanobind projects, this ensures Python, C++ compilers, and build tools are available.

set -euo pipefail

# Configuration
SPACK_USER_DIR="${SPACK_USER_DIR:-$HOME/.local/share/spack}"
SPACK_RELEASE_BRANCH="${SPACK_RELEASE_BRANCH:-releases/v1.1}"
SPACK_REPO_URL="${SPACK_REPO_URL:-https://github.com/spack/spack.git}"

# Python version from cookiecutter
PYTHON_VERSION="{{ cookiecutter._python_version }}"

# Compiler configuration from cookiecutter - both compilers for matrix builds
# Version variables are private (underscore prefix) to avoid cookiecutter prompts
GCC_VERSION="{{ cookiecutter._gcc_version }}"
LLVM_VERSION="{{ cookiecutter._llvm_version }}"

# Build tools configuration from cookiecutter
CMAKE_VERSION="{{ cookiecutter._cmake_version }}"
NINJA_VERSION="{{ cookiecutter._ninja_version }}"

# Minimum versions for C++23 support
MIN_GCC_VERSION=14
MIN_LLVM_VERSION=18

# Minimum Python version
MIN_PYTHON_VERSION="3.12"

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

# Validate Python version meets minimum requirements
function validate_python_version() {
	local python_version="$1"

	# Compare versions using sort -V
	local min_version="$MIN_PYTHON_VERSION"
	local result
	result=$(printf '%s\n%s' "$min_version" "$python_version" | sort -V | head -n1)

	if [[ "$result" != "$min_version" ]]; then
		log_error "Python version $python_version is below minimum required: $min_version"
		return 1
	fi

	log_info "Python version $python_version meets requirements"
	return 0
}

# Validate compiler version meets C++23 requirements
function validate_gcc_version() {
	local gcc_version="$1"

	# Extract major version
	local major_version
	major_version=$(echo "$gcc_version" | cut -d. -f1)

	if [[ "$major_version" -lt "$MIN_GCC_VERSION" ]]; then
		log_error "GCC version $gcc_version does not support C++23. Minimum required: $MIN_GCC_VERSION"
		log_error "Please update _gcc_version in cookiecutter.json to >= $MIN_GCC_VERSION"
		return 1
	fi

	log_info "GCC version $gcc_version meets C++23 requirements"
	return 0
}

function validate_llvm_version() {
	local llvm_version="$1"

	# Extract major version
	local major_version
	major_version=$(echo "$llvm_version" | cut -d. -f1)

	if [[ "$major_version" -lt "$MIN_LLVM_VERSION" ]]; then
		log_error "LLVM/Clang version $llvm_version does not support C++23. Minimum required: $MIN_LLVM_VERSION"
		log_error "Please update _llvm_version in cookiecutter.json to >= $MIN_LLVM_VERSION"
		return 1
	fi

	log_info "LLVM version $llvm_version meets C++23 requirements"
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

	# Check if compiler is already installed
	if spack find "$spack_pkg" >/dev/null 2>&1; then
		log_info "$spack_pkg is already installed in Spack"
		return 0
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
	# Using @= for exact version matching to avoid Spack picking unexpected versions like @master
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
# This allows Spack to reuse system packages instead of building from source
function detect_external_packages() {
	log_info "Detecting system-installed packages..."

	# Run spack external find to detect common packages
	# This will add entries to packages.yaml for packages found on the system
	# The --not-buildable flag marks them as preferred over building from source
	if spack external find --not-buildable cppcheck valgrind cmake ninja 2>/dev/null; then
		log_info "External packages detected and registered"
	else
		log_warn "Some external packages could not be detected (this is normal if they're not installed)"
	fi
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
		# Check if Python, compilers, and build tools are available in the view
		local python_bin=".spack-env/view/bin/python3"
		local gcc_bin=".spack-env/view/bin/g++"
		local clang_bin=".spack-env/view/bin/clang++"
		local cmake_bin=".spack-env/view/bin/cmake"
		local ninja_bin=".spack-env/view/bin/ninja"

		if [[ -x "$python_bin" ]] && [[ -x "$gcc_bin" ]] && [[ -x "$clang_bin" ]] && [[ -x "$cmake_bin" ]] && [[ -x "$ninja_bin" ]]; then
			log_info "Spack environment already set up with Python, compilers, and build tools"
			return 0
		fi
	fi

	# Detect external packages before concretizing
	# This allows Spack to reuse system-installed tools instead of building them
	detect_external_packages

	# Concretize if needed
	if [[ ! -f "spack.lock" ]]; then
		log_info "Setting up Spack environment..."

		# Concretize the environment with reuse enabled
		# This will prefer external packages detected above
		if ! spack -e . concretize --reuse 2>&1; then
			log_error "Failed to concretize Spack environment"
			return 1
		fi

		log_info "Environment concretized successfully"
	fi

	# Install packages if not already installed
	log_info "Installing Spack packages (this may take a while on first run)..."
	if ! spack -e . install --reuse 2>&1; then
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

# Main entry point
function main() {
	local spack_location

	# Validate Python version
	if [[ -n "$PYTHON_VERSION" ]]; then
		if ! validate_python_version "$PYTHON_VERSION"; then
			exit 1
		fi
	fi

	# Validate both compiler versions meet C++23 requirements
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
