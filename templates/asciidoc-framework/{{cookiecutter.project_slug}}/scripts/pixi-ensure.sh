#!/usr/bin/env bash
# pixi-ensure.sh - Ensure Pixi is installed and the project environment is ready
# This script is called by the justfile to bootstrap Pixi if needed.
#
# Pixi is a fast, cross-platform package manager built on conda-forge.
# It provides reproducible environments with lockfiles and supports
# multiple Python versions in the same project.
#
# See: https://pixi.sh/

set -euo pipefail

# Configuration
PIXI_VERSION="${PIXI_VERSION:-latest}"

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
  echo -e "${GREEN}[pixi-ensure]${NC} $*"
}

function log_warn() {
  echo -e "${YELLOW}[pixi-ensure]${NC} $*" >&2
}

function log_error() {
  echo -e "${RED}[pixi-ensure]${NC} $*" >&2
}

# Check if Pixi is installed
function find_pixi() {
  if command -v pixi >/dev/null 2>&1; then
    command -v pixi
    return 0
  fi

  # Check common installation locations
  local locations=(
    "$HOME/.pixi/bin/pixi"
    "$HOME/.local/bin/pixi"
    "/usr/local/bin/pixi"
  )

  for loc in "${locations[@]}"; do
    if [[ -x "$loc" ]]; then
      echo "$loc"
      return 0
    fi
  done

  return 1
}

# Install Pixi
function install_pixi() {
  log_info "Installing Pixi..."

  # Use the official installer
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL https://pixi.sh/install.sh | bash
  elif command -v wget >/dev/null 2>&1; then
    wget -qO- https://pixi.sh/install.sh | bash
  else
    log_error "Neither curl nor wget found. Please install Pixi manually:"
    log_error "  https://pixi.sh/latest/#installation"
    return 1
  fi

  # Add to PATH for this session
  export PATH="$HOME/.pixi/bin:$PATH"

  if command -v pixi >/dev/null 2>&1; then
    log_info "Pixi installed successfully: $(pixi --version)"
    return 0
  else
    log_error "Pixi installation failed"
    return 1
  fi
}

# Ensure Pixi environment is set up
function ensure_pixi_env() {
  local project_dir
  project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

  # Check for pixi.toml in plots/ directory (new architecture)
  local plots_dir="$project_dir/plots"
  if [[ -f "$plots_dir/pixi.toml" ]]; then
    log_info "Found pixi.toml in plots/ directory"
    cd "$plots_dir"

    # Check if environment is already set up
    if [[ -d ".pixi" ]] && [[ -f "pixi.lock" ]]; then
      log_info "Pixi environment already set up"
      return 0
    fi

    # Install dependencies
    log_info "Installing Pixi dependencies (this may take a while on first run)..."
    if ! pixi install; then
      log_error "Failed to install Pixi dependencies"
      return 1
    fi

    log_info "Pixi environment set up successfully"
    return 0
  fi

  # Fallback: check for pixi.toml in project root (legacy)
  if [[ -f "$project_dir/pixi.toml" ]]; then
    cd "$project_dir"

    # Check if environment is already set up
    if [[ -d ".pixi" ]] && [[ -f "pixi.lock" ]]; then
      log_info "Pixi environment already set up"
      return 0
    fi

    # Install dependencies
    log_info "Installing Pixi dependencies (this may take a while on first run)..."
    if ! pixi install; then
      log_error "Failed to install Pixi dependencies"
      return 1
    fi

    log_info "Pixi environment set up successfully"

    # Generate activation script for use by justfile
    generate_activation_script "$project_dir"
    return 0
  fi

  log_warn "No pixi.toml found in project root or plots/, skipping environment setup"
  return 0
}

# Generate a script that can be sourced to activate the Pixi environment
function generate_activation_script() {
  local project_dir="$1"
  local activate_script="$project_dir/.pixi-activate.sh"

  cat >"$activate_script" <<'EOF'
# Auto-generated Pixi activation script
# Source this file to activate the Pixi environment

# Find pixi
if command -v pixi >/dev/null 2>&1; then
    : # Pixi already available
elif [[ -x "$HOME/.pixi/bin/pixi" ]]; then
    export PATH="$HOME/.pixi/bin:$PATH"
fi

# Activate the default environment
if command -v pixi >/dev/null 2>&1 && [[ -f "pixi.toml" ]]; then
    eval "$(pixi shell-hook)"
fi
EOF

  chmod +x "$activate_script"
  log_info "Generated activation script: $activate_script"
}

# Main entry point
function main() {
  local pixi_path

  # Find or install Pixi
  if pixi_path=$(find_pixi); then
    log_info "Found Pixi at: $pixi_path"

    # Add pixi to PATH if it's not already available
    if ! command -v pixi >/dev/null 2>&1; then
      local pixi_dir
      pixi_dir="$(dirname "$pixi_path")"
      export PATH="$pixi_dir:$PATH"
    fi

    log_info "Version: $(pixi --version)"
  else
    log_info "Pixi not found, installing..."
    install_pixi
  fi

  # Ensure project environment
  ensure_pixi_env
}

main "$@"
