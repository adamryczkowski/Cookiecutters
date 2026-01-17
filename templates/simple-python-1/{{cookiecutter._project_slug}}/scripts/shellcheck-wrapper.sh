#!/usr/bin/env bash
# Wrapper script for shellcheck that finds it in Spack if not in PATH
# This is needed because shellcheck may be installed via Spack but not in PATH

set -euo pipefail

# Check if shellcheck is already in PATH
if command -v shellcheck >/dev/null 2>&1; then
    exec shellcheck "$@"
fi

# Try to find shellcheck in Spack
SPACK_DIR="${HOME}/.local/share/spack"
if [ -d "$SPACK_DIR" ]; then
    # Source Spack environment
    if [ -f "$SPACK_DIR/share/spack/setup-env.sh" ]; then
        # shellcheck disable=SC1091
        . "$SPACK_DIR/share/spack/setup-env.sh"

        # Load shellcheck if available
        if spack find shellcheck >/dev/null 2>&1; then
            spack load shellcheck 2>/dev/null || true
        fi

        # Try again after loading
        if command -v shellcheck >/dev/null 2>&1; then
            exec shellcheck "$@"
        fi
    fi

    # Fallback: search for shellcheck in Spack's opt directory
    SHELLCHECK_PATH=$(find "$SPACK_DIR/opt" -name shellcheck -type f -executable 2>/dev/null | head -1)
    if [ -n "$SHELLCHECK_PATH" ]; then
        exec "$SHELLCHECK_PATH" "$@"
    fi
fi

echo "ERROR: shellcheck not found in PATH or Spack" >&2
echo "Install shellcheck via: apt install shellcheck" >&2
echo "Or via Spack: spack install shellcheck" >&2
exit 1
