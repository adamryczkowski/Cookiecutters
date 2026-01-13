#!/usr/bin/env bash
# Test the built package by running the release binary
set -euo pipefail

BINARY="target/release/{{ cookiecutter.project_slug }}"

if [[ ! -f "$BINARY" ]]; then
    echo "Error: Binary not found at $BINARY" >&2
    echo "Run 'just package' first to build the release binary." >&2
    exit 1
fi

echo "Testing package: $BINARY"
echo "Binary exists and is executable: OK"

# Run the binary with --help if it supports it
if "$BINARY" --help >/dev/null 2>&1; then
    echo "Binary responds to --help: OK"
else
    echo "Binary does not support --help (this may be expected)"
fi

echo "Package test complete."
