#!/usr/bin/env bash
# install-cargo-tools.sh - Install additional cargo tools for development

set -euo pipefail

# Colors for output
if [[ -t 1 ]]; then
    GREEN='\033[0;32m'
    YELLOW='\033[0;33m'
    NC='\033[0m'
else
    GREEN='' YELLOW='' NC=''
fi

log_info() { echo -e "${GREEN}[cargo-tools]${NC} $*"; }
log_warn() { echo -e "${YELLOW}[cargo-tools]${NC} $*" >&2; }

# Install a cargo tool, optionally with a version constraint
install_tool() {
    local tool="$1"
    local version="${2:-}"

    # Extract binary name (remove cargo- prefix for check)
    local bin_name="${tool#cargo-}"

    # Check if already installed
    if cargo "$bin_name" --version >/dev/null 2>&1; then
        log_info "$tool already installed"
        return 0
    fi

    log_info "Installing $tool${version:+@$version}..."

    # Use --locked to ensure compatible dependency versions
    if [[ -n "$version" ]]; then
        cargo install --locked "$tool" --version "$version"
    else
        cargo install --locked "$tool"
    fi
}

# Tools to install (tool:version format, version is optional)
# Note: Some tools require specific versions to be compatible with the Rust version
install_tool "cargo-nextest"
install_tool "cargo-llvm-cov"
install_tool "cargo-audit"
install_tool "cargo-deny" "=0.18.3"  # 0.18.4+ requires rustc 1.88+
install_tool "cargo-watch"

log_info "All cargo tools installed"
