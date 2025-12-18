#!/usr/bin/env bash
# Auto-select tool versions for template testing using spack-version-discovery
# Usage: auto-select-versions.sh TEMPLATE_PATH
# Output: cookiecutter extra_context arguments (e.g., _gcc_version=15.2.0 _llvm_version=21.1.8)
#
# This script is a thin wrapper around the Python-based spack-version-discovery CLI.
# All version selection logic is implemented in Python for better maintainability.

set -euo pipefail

TEMPLATE_PATH="${1:-}"
if [ -z "$TEMPLATE_PATH" ]; then
    echo "Usage: $0 TEMPLATE_PATH" >&2
    exit 1
fi

# Find the version-discovery directory (relative to this script)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION_DISCOVERY_DIR="$(cd "$SCRIPT_DIR/../version-discovery" && pwd)"

if [ ! -f "$VERSION_DISCOVERY_DIR/pyproject.toml" ]; then
    echo "Error: version-discovery module not found at $VERSION_DISCOVERY_DIR" >&2
    exit 1
fi

# Convert template path to absolute path before changing directory
# This is necessary because we cd into version-discovery to run poetry
if [[ "$TEMPLATE_PATH" != /* ]]; then
    # Relative path - make it absolute from the original working directory
    TEMPLATE_PATH="$(cd "$(dirname "$TEMPLATE_PATH")" && pwd)/$(basename "$TEMPLATE_PATH")"
fi

# Run the Python-based template-versions command
# All version selection logic (including tool-specific compatibility rules) is in Python
cd "$VERSION_DISCOVERY_DIR" && poetry run spack-version-discovery template-versions "$TEMPLATE_PATH"
