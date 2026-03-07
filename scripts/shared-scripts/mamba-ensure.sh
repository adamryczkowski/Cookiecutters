#!/usr/bin/env bash
# mamba-ensure.sh - Ensure mamba/micromamba is installed and the project environment is ready
# This script is called by the justfile to bootstrap mamba if needed.

set -euo pipefail

# Configuration
ENV_DIR=".venv"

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
	echo -e "${GREEN}[mamba-ensure]${NC} $*"
}

function log_warn() {
	echo -e "${YELLOW}[mamba-ensure]${NC} $*" >&2
}

function log_error() {
	echo -e "${RED}[mamba-ensure]${NC} $*" >&2
}

# Detect OS platform for micromamba download URL
function detect_platform() {
	case "$(uname)" in
	Linux) echo "linux" ;;
	Darwin) echo "osx" ;;
	*NT* | MINGW* | CYGWIN*)
		log_error "Windows detected. Please use the official installer:"
		log_error "  https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html#windows"
		exit 1
		;;
	*)
		log_error "Unsupported platform: $(uname)"
		exit 1
		;;
	esac
}

# Detect CPU architecture for micromamba download URL
function detect_architecture() {
	local arch
	arch="$(uname -m)"
	case "$arch" in
	aarch64 | ppc64le | arm64) echo "$arch" ;;
	x86_64) echo "64" ;;
	*)
		log_error "Unsupported architecture: $arch"
		exit 1
		;;
	esac
}

# Verify SHA256 checksum of downloaded binary (cross-platform)
function verify_checksum() {
	local file="$1"
	local expected_checksum="$2"
	local computed

	# Use platform-appropriate SHA256 command
	# Linux: sha256sum (GNU coreutils)
	# macOS: shasum -a 256 (BSD, ships with macOS)
	if command -v sha256sum >/dev/null 2>&1; then
		computed=$(sha256sum "$file" | cut -d' ' -f1)
	elif command -v shasum >/dev/null 2>&1; then
		computed=$(shasum -a 256 "$file" | cut -d' ' -f1)
	else
		log_error "No SHA256 tool found (need sha256sum or shasum)"
		return 1
	fi

	if [ "$computed" != "$expected_checksum" ]; then
		log_error "Checksum verification failed!"
		log_error "  Expected: $expected_checksum"
		log_error "  Computed: $computed"
		return 1
	fi
	log_info "Checksum verified successfully"
	return 0
}

# Find mamba or micromamba
function find_mamba() {
	if command -v micromamba >/dev/null 2>&1; then
		echo "micromamba"
		return 0
	fi
	if command -v mamba >/dev/null 2>&1; then
		echo "mamba"
		return 0
	fi
	if [[ -x "$HOME/.local/bin/micromamba" ]]; then
		echo "$HOME/.local/bin/micromamba"
		return 0
	fi
	return 1
}

# Install micromamba
function install_micromamba() {
	log_info "Installing micromamba..."

	local install_dir="$HOME/.local/bin"
	mkdir -p "$install_dir"

	# Detect platform and architecture
	local platform arch
	platform=$(detect_platform)
	arch=$(detect_architecture)

	# Build download URLs using GitHub releases
	local version="${MICROMAMBA_VERSION:-latest}"
	local binary_url checksum_url

	if [ "$version" = "latest" ]; then
		binary_url="https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-${platform}-${arch}"
		checksum_url="https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-${platform}-${arch}.sha256"
	else
		binary_url="https://github.com/mamba-org/micromamba-releases/releases/download/${version}/micromamba-${platform}-${arch}"
		checksum_url="https://github.com/mamba-org/micromamba-releases/releases/download/${version}/micromamba-${platform}-${arch}.sha256"
	fi

	log_info "Downloading micromamba for ${platform}-${arch}..."
	log_info "Binary URL: $binary_url"

	local tmp_binary tmp_checksum
	tmp_binary=$(mktemp)
	tmp_checksum=$(mktemp)

	# Download binary and checksum
	if command -v curl >/dev/null 2>&1; then
		curl -fsSL "$binary_url" -o "$tmp_binary" || {
			log_error "Failed to download micromamba binary"
			rm -f "$tmp_binary" "$tmp_checksum"
			return 1
		}
		curl -fsSL "$checksum_url" -o "$tmp_checksum" || {
			log_error "Failed to download checksum file"
			rm -f "$tmp_binary" "$tmp_checksum"
			return 1
		}
	elif command -v wget >/dev/null 2>&1; then
		wget -q "$binary_url" -O "$tmp_binary" || {
			log_error "Failed to download micromamba binary"
			rm -f "$tmp_binary" "$tmp_checksum"
			return 1
		}
		wget -q "$checksum_url" -O "$tmp_checksum" || {
			log_error "Failed to download checksum file"
			rm -f "$tmp_binary" "$tmp_checksum"
			return 1
		}
	else
		log_error "Neither curl nor wget found. Please install micromamba manually:"
		log_error "  https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html"
		rm -f "$tmp_binary" "$tmp_checksum"
		return 1
	fi

	# Extract expected checksum (first field of the checksum file)
	local expected_checksum
	expected_checksum=$(cut -d' ' -f1 <"$tmp_checksum")

	# Verify checksum
	if ! verify_checksum "$tmp_binary" "$expected_checksum"; then
		log_error "Checksum verification failed. Aborting installation."
		rm -f "$tmp_binary" "$tmp_checksum"
		return 1
	fi

	# Install the binary
	mv "$tmp_binary" "$install_dir/micromamba"
	chmod +x "$install_dir/micromamba"
	rm -f "$tmp_checksum"

	# Add to PATH for this session
	export PATH="$install_dir:$PATH"

	if ! command -v micromamba >/dev/null 2>&1; then
		log_error "micromamba installation failed"
		return 1
	fi

	# Initialize micromamba
	micromamba shell init -s bash -p "$HOME/.local/share/mamba" 2>/dev/null || true

	log_info "micromamba installed successfully"
}

# Check if environment is already set up
function is_environment_ready() {
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

	# Check for environment.yml or environment.yaml
	if [[ ! -f "$project_dir/environment.yml" ]] && [[ ! -f "$project_dir/environment.yaml" ]]; then
		return 1
	fi

	# Check if environment directory exists
	if [[ ! -d "$project_dir/$ENV_DIR" ]]; then
		return 1
	fi

	# Check if python3 is available in the environment
	if [[ -x "$project_dir/$ENV_DIR/bin/python3" ]]; then
		return 0
	fi

	return 1
}

# Ensure project environment is set up
function ensure_project_env() {
	local project_dir
	project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

	cd "$project_dir"

	# Find the environment file
	local env_file=""
	if [[ -f "environment.yml" ]]; then
		env_file="environment.yml"
	elif [[ -f "environment.yaml" ]]; then
		env_file="environment.yaml"
	else
		log_warn "No environment.yml found in project root, skipping environment setup"
		return 0
	fi

	local mamba_cmd
	mamba_cmd=$(find_mamba)

	# Create or update the environment
	# Note: Use "./$ENV_DIR" to ensure micromamba treats it as a relative path
	# Without the "./" prefix, micromamba interprets it as an environment name
	if [[ -d "$ENV_DIR" ]]; then
		log_info "Updating mamba environment..."
		if ! $mamba_cmd update -p "./$ENV_DIR" -f "$env_file" -y; then
			log_error "Failed to update mamba environment"
			return 1
		fi
	else
		log_info "Creating mamba environment..."
		if ! $mamba_cmd create -p "./$ENV_DIR" -f "$env_file" -y; then
			log_error "Failed to create mamba environment"
			return 1
		fi
	fi

	log_info "mamba environment set up successfully"

	# Generate activation script
	generate_activation_script "$project_dir"
}

# Generate activation script
function generate_activation_script() {
	local project_dir="$1"
	local activate_script="$project_dir/.mamba-activate.sh"

	cat >"$activate_script" <<'EOF'
# Auto-generated mamba activation script
# Source this file to activate the mamba environment

_PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
_ENV_DIR="$_PROJECT_DIR/.venv"

# Find micromamba or mamba
if command -v micromamba >/dev/null 2>&1; then
    _MAMBA_CMD="micromamba"
elif command -v mamba >/dev/null 2>&1; then
    _MAMBA_CMD="mamba"
elif [[ -x "$HOME/.local/bin/micromamba" ]]; then
    _MAMBA_CMD="$HOME/.local/bin/micromamba"
else
    echo "Warning: mamba/micromamba not found" >&2
    unset _PROJECT_DIR _ENV_DIR _MAMBA_CMD
    return 1 2>/dev/null || exit 1
fi

# Activate the environment if it exists
if [[ -d "$_ENV_DIR" ]]; then
    eval "$($_MAMBA_CMD shell activate -p "$_ENV_DIR" 2>/dev/null)" || true
fi

unset _PROJECT_DIR _ENV_DIR _MAMBA_CMD
EOF

	chmod +x "$activate_script"
	log_info "Generated activation script: $activate_script"
}

# Main entry point
function main() {
	# Fast path: if environment is already set up, skip
	if is_environment_ready; then
		log_info "mamba environment already configured"
		return 0
	fi

	# Find or install mamba
	local mamba_cmd
	if mamba_cmd=$(find_mamba); then
		log_info "Found mamba: $mamba_cmd"
	else
		log_info "mamba/micromamba not found, installing micromamba..."
		install_micromamba
	fi

	# Ensure project environment
	ensure_project_env
}

# Only run main when script is executed directly, not when sourced
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
	main "$@"
fi
