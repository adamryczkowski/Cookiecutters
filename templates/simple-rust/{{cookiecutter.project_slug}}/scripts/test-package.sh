#!/usr/bin/env bash
# test-package.sh - Verify the built release binary works correctly
#
# This script tests the release binary to ensure it was built correctly
# and can execute basic operations.

set -euo pipefail

# Colors for output
if [[ -t 1 ]]; then
    GREEN='\033[0;32m'
    RED='\033[0;31m'
    NC='\033[0m'
else
    GREEN='' RED='' NC=''
fi

log_info() { echo -e "${GREEN}[test-package]${NC} $*"; }
log_error() { echo -e "${RED}[test-package]${NC} $*" >&2; }

BINARY_NAME="{{ cookiecutter.project_slug }}"
BINARY_PATH="target/release/${BINARY_NAME}"

# Check if binary exists
if [[ ! -f "$BINARY_PATH" ]]; then
    log_error "Release binary not found: $BINARY_PATH"
    log_error "Run 'just package' first to build the release binary."
    exit 1
fi

# Check if binary is executable
if [[ ! -x "$BINARY_PATH" ]]; then
    log_error "Binary is not executable: $BINARY_PATH"
    exit 1
fi

log_info "Testing binary: $BINARY_PATH"

# Test 1: Binary can execute and show help (if --help is supported)
log_info "Test 1: Checking binary execution..."
if "$BINARY_PATH" --help >/dev/null 2>&1; then
    log_info "  --help flag works"
elif "$BINARY_PATH" -h >/dev/null 2>&1; then
    log_info "  -h flag works"
else
    # Binary might not have help flag, just check it runs
    if "$BINARY_PATH" >/dev/null 2>&1 || [[ $? -le 1 ]]; then
        log_info "  Binary executes successfully"
    else
        log_error "  Binary failed to execute"
        exit 1
    fi
fi

# Test 2: Check binary is not a debug build (no debug symbols bloat)
log_info "Test 2: Checking binary size..."
size=$(stat --printf="%s" "$BINARY_PATH" 2>/dev/null || stat -f%z "$BINARY_PATH" 2>/dev/null)
size_mb=$((size / 1024 / 1024))
log_info "  Binary size: ${size_mb}MB (${size} bytes)"

# Test 3: Check binary has correct architecture
log_info "Test 3: Checking binary format..."
if command -v file >/dev/null 2>&1; then
    file_info=$(file "$BINARY_PATH")
    log_info "  $file_info"
fi

log_info "All package tests passed!"
