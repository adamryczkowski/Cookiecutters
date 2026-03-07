#!/usr/bin/env bash
# Install required cargo tools for development
set -euo pipefail

echo "[cargo-tools] Installing required cargo tools..."

install_if_missing() {
    local tool="$1"
    local bin_name="${2:-${tool#cargo-}}"

    if cargo "$bin_name" --version >/dev/null 2>&1; then
        echo "[cargo-tools] $tool already installed"
        return 0
    fi

    echo "[cargo-tools] Installing $tool..."
    cargo install --locked "$tool"
}

# Core testing tools
install_if_missing cargo-nextest nextest

# Coverage tools
install_if_missing cargo-llvm-cov llvm-cov

# Security audit tools
install_if_missing cargo-audit audit
install_if_missing cargo-deny deny

# Development tools
install_if_missing cargo-watch watch

echo "[cargo-tools] All cargo tools installed"
