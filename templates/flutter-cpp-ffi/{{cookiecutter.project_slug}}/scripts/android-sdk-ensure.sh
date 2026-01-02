#!/usr/bin/env bash
# android-sdk-ensure.sh - Ensure Android SDK components are installed
# This script is called by the justfile to install Android SDK components.
#
# CACHING BEHAVIOR:
# - All SDK components are stored in ANDROID_HOME (managed by mise)
# - Components are shared across all projects using the same mise android-sdk version
# - The script checks if each component is already installed before downloading
# - If all components are present, the script exits immediately (fast path)
# - No redundant downloads occur - each component is downloaded only once
#
# Prerequisites:
# - mise must be installed and activated
# - android-sdk must be installed via mise (provides sdkmanager)
# - Java must be installed (required by sdkmanager)
#
# Tool responsibilities:
# - mise: android-sdk (command-line tools), java, flutter
# - sdkmanager: platforms, build-tools, ndk, platform-tools

set -euo pipefail

# Configuration from cookiecutter
TARGET_ANDROID_SDK="{{ cookiecutter.target_android_sdk }}"
ANDROID_NDK_VERSION="{{ cookiecutter.android_ndk_version }}"
BUILD_TOOLS_VERSION="35.0.0"

# Flutter requires these specific versions for compatibility
# These are installed in addition to the target SDK versions
FLUTTER_REQUIRED_BUILD_TOOLS="28.0.3"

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
	echo -e "${GREEN}[android-sdk-ensure]${NC} $*"
}

function log_warn() {
	echo -e "${YELLOW}[android-sdk-ensure]${NC} $*" >&2
}

function log_error() {
	echo -e "${RED}[android-sdk-ensure]${NC} $*" >&2
}

# Check if a command exists
function command_exists() {
	command -v "$1" >/dev/null 2>&1
}

# Check if mise is available
function check_mise() {
	if ! command_exists mise; then
		log_error "mise is not installed. Install it first:"
		log_error "  curl https://mise.run | sh"
		log_error "  # or: pipx install mise"
		return 1
	fi
	return 0
}

# Check if sdkmanager is available
function check_sdkmanager() {
	if ! command_exists sdkmanager; then
		log_error "sdkmanager not found. Ensure android-sdk is installed via mise:"
		log_error "  mise install"
		log_error "  eval \"\$(mise activate bash)\""
		return 1
	fi
	return 0
}

# Check if ANDROID_HOME is set
function check_android_home() {
	if [[ -z "${ANDROID_HOME:-}" ]]; then
		log_error "ANDROID_HOME is not set. Ensure mise is activated:"
		log_error "  eval \"\$(mise activate bash)\""
		return 1
	fi
	log_info "ANDROID_HOME: $ANDROID_HOME"
	return 0
}

# Check if an SDK component is installed
function is_component_installed() {
	local component="$1"
	local component_path
	
	# Convert component name to path
	# e.g., "platforms;android-35" -> "platforms/android-35"
	component_path="${component//;/\/}"
	
	if [[ -d "${ANDROID_HOME}/${component_path}" ]]; then
		return 0
	fi
	return 1
}

# Install an SDK component if not already installed
function ensure_component() {
	local component="$1"
	local description="${2:-$component}"
	
	if is_component_installed "$component"; then
		log_info "$description is already installed"
		return 0
	fi
	
	log_info "Installing $description..."
	if ! sdkmanager --install "$component"; then
		log_error "Failed to install $description"
		return 1
	fi
	log_info "$description installed successfully"
	return 0
}

# Accept Android SDK licenses
function accept_licenses() {
	log_info "Accepting Android SDK licenses..."
	# Use yes to automatically accept all licenses
	yes 2>/dev/null | sdkmanager --licenses >/dev/null 2>&1 || true
	log_info "Licenses accepted"
}

# Check if all required components are installed (fast path)
function is_sdk_ready() {
	local platform="platforms;android-${TARGET_ANDROID_SDK}"
	local build_tools="build-tools;${BUILD_TOOLS_VERSION}"
	local flutter_build_tools="build-tools;${FLUTTER_REQUIRED_BUILD_TOOLS}"
	local ndk="ndk;${ANDROID_NDK_VERSION}"
	local platform_tools="platform-tools"
	
	if is_component_installed "$platform" && \
	   is_component_installed "$build_tools" && \
	   is_component_installed "$flutter_build_tools" && \
	   is_component_installed "$ndk" && \
	   is_component_installed "$platform_tools"; then
		return 0
	fi
	return 1
}

# Generate activation script for ANDROID_NDK_HOME
function generate_activation_script() {
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
	local activate_script="$project_dir/.android-sdk-activate.sh"
	
	cat > "$activate_script" << EOF
# Auto-generated Android SDK activation script
# Source this file to set up Android SDK environment variables

# ANDROID_HOME is set by mise android-sdk plugin
# This script sets additional variables needed for NDK builds

if [[ -n "\${ANDROID_HOME:-}" ]]; then
    export ANDROID_NDK_HOME="\${ANDROID_HOME}/ndk/${ANDROID_NDK_VERSION}"
    export ANDROID_SDK_ROOT="\${ANDROID_HOME}"
fi
EOF
	
	chmod +x "$activate_script"
	log_info "Generated activation script: $activate_script"
}

# Main entry point
function main() {
	log_info "Ensuring Android SDK components are installed..."
	
	# Check prerequisites
	check_mise || exit 1
	check_android_home || exit 1
	check_sdkmanager || exit 1
	
	# Fast path: if all components are installed, skip
	if is_sdk_ready; then
		log_info "Android SDK is already fully configured"
		generate_activation_script
		return 0
	fi
	
	# Accept licenses first
	accept_licenses
	
	# Install required components
	ensure_component "platforms;android-${TARGET_ANDROID_SDK}" "Android SDK Platform ${TARGET_ANDROID_SDK}"
	ensure_component "build-tools;${BUILD_TOOLS_VERSION}" "Android SDK Build-Tools ${BUILD_TOOLS_VERSION}"
	ensure_component "build-tools;${FLUTTER_REQUIRED_BUILD_TOOLS}" "Android SDK Build-Tools ${FLUTTER_REQUIRED_BUILD_TOOLS} (Flutter requirement)"
	ensure_component "ndk;${ANDROID_NDK_VERSION}" "Android NDK ${ANDROID_NDK_VERSION}"
	ensure_component "cmdline-tools;latest" "Android SDK Command-line Tools (latest)"
	ensure_component "platform-tools" "Android SDK Platform-Tools"
	
	# Generate activation script
	generate_activation_script
	
	log_info "Android SDK setup complete!"
	log_info ""
	log_info "To use the NDK in your shell, source the activation script:"
	log_info "  source .android-sdk-activate.sh"
}

main "$@"
