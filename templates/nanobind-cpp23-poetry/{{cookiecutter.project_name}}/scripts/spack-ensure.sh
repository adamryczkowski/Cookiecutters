#!/usr/bin/env bash
# spack-ensure.sh - Ensure Spack is installed and the project environment is ready
# This script is called by the justfile to bootstrap Spack if needed.
# For nanobind projects, this ensures Python, C++ compilers, and build tools are available.
#
# ARCHITECTURE NOTE:
# This script contains bash-based version compatibility logic that mirrors the Python
# implementation in the Cookiecutters repository's version-discovery module.
#
# The version selection architecture has two phases:
# 1. TEMPLATE INSTANTIATION TIME: The Python-based spack-version-discovery module
#    (in the Cookiecutters repo) uses sophisticated algorithms to select optimal
#    tool versions based on what's available locally, in buildcaches, and in the
#    Spack repository. This runs when `cookiecutter` generates a new project.
#
# 2. RUNTIME (this script): Generated projects need self-contained bash logic for
#    runtime checks because they don't have access to the version-discovery module.
#    This script handles:
#    - Checking if compatible versions are already installed
#    - Installing missing packages via Spack
#    - Setting up the project environment
#
# The compatibility rules implemented here should match those in:
#   version-discovery/spack_version_discovery/selector.py::_is_version_compatible()
#
# Tool-specific compatibility rules:
#   - gcc/llvm/clang: major version match is enough (e.g., 21.x matches 21)
#   - python: major.minor must match (e.g., 3.12.x matches 3.12)
#   - cmake/ninja: major.minor must match
#   - node/openjdk: major version match is enough

set -euo pipefail

# Configuration
SPACK_USER_DIR="${SPACK_USER_DIR:-$HOME/.local/share/spack}"
SPACK_RELEASE_BRANCH="${SPACK_RELEASE_BRANCH:-releases/v1.1}"
SPACK_REPO_URL="${SPACK_REPO_URL:-https://github.com/spack/spack.git}"

# Python version from cookiecutter
PYTHON_VERSION="{{ cookiecutter._python_version }}"
PYTHON_SOURCE="{{ cookiecutter._python_source }}"

# Compiler configuration from cookiecutter - both compilers for matrix builds
# Version variables are private (underscore prefix) to avoid cookiecutter prompts
GCC_VERSION="{{ cookiecutter._gcc_version }}"
GCC_SOURCE="{{ cookiecutter._gcc_source }}"
GCC_EXTERNAL_PREFIX="{{ cookiecutter._gcc_external_prefix }}"
LLVM_VERSION="{{ cookiecutter._llvm_version }}"
LLVM_SOURCE="{{ cookiecutter._llvm_source }}"
LLVM_EXTERNAL_PREFIX="{{ cookiecutter._llvm_external_prefix }}"

# Build tools configuration from cookiecutter
CMAKE_VERSION="{{ cookiecutter._cmake_version }}"
CMAKE_SOURCE="{{ cookiecutter._cmake_source }}"
CMAKE_EXTERNAL_PREFIX="{{ cookiecutter._cmake_external_prefix }}"
NINJA_VERSION="{{ cookiecutter._ninja_version }}"
NINJA_SOURCE="{{ cookiecutter._ninja_source }}"
NINJA_EXTERNAL_PREFIX="{{ cookiecutter._ninja_external_prefix }}"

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

# Check if a tool source is non-spack (brew, system_path, mise, etc.)
# These tools are already installed externally and should not be installed via Spack
function is_external_source() {
	local source="$1"
	case "$source" in
		brew | brew-install | brew_remote | system_path | mise | mise_remote)
			return 0
			;;
		*)
			return 1
			;;
	esac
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
	local source="${2:-}"
	local external_prefix="${3:-}"

	# Extract package name and version (e.g., "llvm@20.1.8" -> "llvm" and "20.1.8")
	local pkg_name="${spack_pkg%%@*}"
	local pkg_version="${spack_pkg#*@}"

	# If the tool comes from an external source (brew, system, etc.), skip spack install
	if [[ -n "$source" ]] && is_external_source "$source"; then
		log_info "$pkg_name@$pkg_version provided externally ($source)"
		if [[ -n "$external_prefix" ]]; then
			log_info "Registering $pkg_name as external in Spack (prefix: $external_prefix)"
		fi
		spack external find "$pkg_name" 2>/dev/null || true
		return 0
	fi

	log_info "Checking for $spack_pkg in Spack..."

	# Extract major version for compatibility check (e.g., "20.1.8" -> "20")
	local major_version="${pkg_version%%.*}"

	# First, check if exact version is already installed
	if spack find "$spack_pkg" >/dev/null 2>&1; then
		log_info "$spack_pkg is already installed in Spack"
		return 0
	fi

	# For compilers (gcc, llvm), check if a compatible version (same major or higher) is installed
	# This allows reusing llvm@21.1.4 when llvm@20.1.8 is requested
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

	# Install GCC (pass source and prefix for external detection)
	ensure_compiler "gcc@${gcc_version}" "$GCC_SOURCE" "$GCC_EXTERNAL_PREFIX"

	# Install LLVM
	ensure_compiler "llvm@${llvm_version}" "$LLVM_SOURCE" "$LLVM_EXTERNAL_PREFIX"

	# Register all compilers with Spack
	log_info "Registering compilers with Spack..."
	spack compiler find 2>/dev/null || true

	return 0
}

# Ensure a build tool is available in Spack
function ensure_build_tool() {
	local pkg_name="$1"
	local pkg_version="$2"
	local source="${3:-}"
	local external_prefix="${4:-}"

	# If the tool comes from an external source (brew, system, etc.), skip spack install
	if [[ -n "$source" ]] && is_external_source "$source"; then
		log_info "$pkg_name@$pkg_version provided externally ($source)"
		if [[ -n "$external_prefix" ]]; then
			log_info "Registering $pkg_name as external in Spack (prefix: $external_prefix)"
		fi
		spack external find "$pkg_name" 2>/dev/null || true
		return 0
	fi

	log_info "Checking for ${pkg_name}@=${pkg_version} in Spack..."

	# Check if already installed (exact version)
	# Using @= for exact version matching to avoid Spack picking unexpected versions like @master
	if ! spack find "${pkg_name}@=${pkg_version}" >/dev/null 2>&1; then
		log_info "Installing ${pkg_name}@=${pkg_version} via Spack..."
		if ! spack install "${pkg_name}@=${pkg_version}"; then
			log_error "Failed to install ${pkg_name}@=${pkg_version}"
			return 1
		fi
		log_info "${pkg_name}@=${pkg_version} installed successfully"
	else
		log_info "${pkg_name}@=${pkg_version} is already installed in Spack"
	fi

	return 0
}

# Ensure build tools are available
function ensure_build_tools() {
	local cmake_version="$1"
	local ninja_version="$2"

	ensure_build_tool "cmake" "$cmake_version" "$CMAKE_SOURCE" "$CMAKE_EXTERNAL_PREFIX"
	ensure_build_tool "ninja" "$ninja_version" "$NINJA_SOURCE" "$NINJA_EXTERNAL_PREFIX"

	return 0
}

# Detect and register external (system-installed) packages
# This allows Spack to reuse system packages instead of building from source
function detect_external_packages() {
	log_info "Detecting system-installed packages..."

	# Run spack external find to detect common packages
	# This will add entries to packages.yaml for packages found on the system
	# The --not-buildable flag marks them as preferred over building from source
	# NOTE: We do NOT use --not-buildable for cmake and ninja because the templates
	# request specific versions that may differ from system-installed versions.
	# If cmake/ninja are marked as non-buildable, Spack cannot build the requested
	# version when the external doesn't match.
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
		# Check for tools that should be in the spack view
		# External tools (brew, system) are NOT in the view — only check spack-sourced tools
		local _all_present=true

		# Python: check view only if source is spack
		if [[ -z "$PYTHON_SOURCE" ]] || ! is_external_source "$PYTHON_SOURCE"; then
			[[ ! -x ".spack-env/view/bin/python3" ]] && _all_present=false
		fi
		# GCC: check view only if source is spack
		if [[ -z "$GCC_SOURCE" ]] || ! is_external_source "$GCC_SOURCE"; then
			[[ ! -x ".spack-env/view/bin/g++" ]] && _all_present=false
		fi
		# LLVM: check view only if source is spack
		if [[ -z "$LLVM_SOURCE" ]] || ! is_external_source "$LLVM_SOURCE"; then
			[[ ! -x ".spack-env/view/bin/clang++" ]] && _all_present=false
		fi
		# CMake: check view only if source is spack
		if [[ -z "$CMAKE_SOURCE" ]] || ! is_external_source "$CMAKE_SOURCE"; then
			[[ ! -x ".spack-env/view/bin/cmake" ]] && _all_present=false
		fi
		# Ninja: check view only if source is spack
		if [[ -z "$NINJA_SOURCE" ]] || ! is_external_source "$NINJA_SOURCE"; then
			[[ ! -x ".spack-env/view/bin/ninja" ]] && _all_present=false
		fi

		if [[ "$_all_present" == "true" ]]; then
			log_info "Spack environment already set up with all required tools"
			return 0
		fi
	fi

	# Detect external packages before concretizing
	# This allows Spack to reuse system-installed tools instead of building them
	detect_external_packages

	# Concretize if needed
	if [[ ! -f "spack.lock" ]]; then
		log_info "Setting up Spack environment..."

		# Concretize the environment with --reuse to leverage existing installed packages
		# The view is configured with link:roots to only include root specs, avoiding
		# conflicts from duplicate dependencies built with different compilers.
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

	cat >"$activate_script" <<'EOF'
# Auto-generated Spack activation script
# Source this file to set up Spack environment variables
#
# NOTE: We intentionally do NOT add Spack Python to PATH because:
# 1. Adding Spack Python to PATH breaks pipx-installed tools like Poetry
# 2. Poetry's `poetry env use` is the correct way to configure which Python to use
# 3. Adding Spack Python to PATH causes Poetry to create new venvs unexpectedly
#
# However, we DO add the Spack view's bin directory to PATH for build tools
# (cmake, ninja, gcc, clang, etc.) and the project's venv bin directory for
# Python tools (coverage, pytest, playwright, etc.).

_SPACK_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Export the Spack view path for use by other scripts
export SPACK_VIEW_BIN="$_SPACK_SCRIPT_DIR/.spack-env/view/bin"

# Add Spack view bin to PATH for build tools (cmake, ninja, compilers)
# This is needed for scikit-build-core to find cmake when building nanobind extensions
if [ -d "$SPACK_VIEW_BIN" ]; then
	   export PATH="$SPACK_VIEW_BIN:$PATH"
fi

# Add the project's venv bin to PATH (if it exists) so that installed tools
# like coverage, pytest, playwright, prek etc. can be found directly.
# This avoids the need for `poetry run` which fails with Poetry 2.x.
if [ -d "$_SPACK_SCRIPT_DIR/.venv/bin" ]; then
	   export PATH="$_SPACK_SCRIPT_DIR/.venv/bin:$PATH"
fi

unset _SPACK_SCRIPT_DIR
EOF

	chmod +x "$activate_script"
	log_info "Generated activation script: $activate_script"
}

# Check if environment is already fully set up (fast path)
# This avoids running any Spack commands if everything is already in place
function is_environment_ready() {
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

	# All these files/directories must exist
	if [[ ! -d "$project_dir/.spack-env" ]] ||
		[[ ! -f "$project_dir/spack.lock" ]] ||
		[[ ! -f "$project_dir/.spack-activate.sh" ]]; then
		return 1
	fi

	# Check if the view directory exists and has at least some executables
	# External packages (brew, system) are NOT in the view — only spack-sourced tools
	local view_bin="$project_dir/.spack-env/view/bin"

	if [[ -d "$view_bin" ]]; then
		# The environment is set up - spack.lock exists, view is populated
		# External packages are handled by spack env activate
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
