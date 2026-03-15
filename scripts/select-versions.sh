#!/usr/bin/env bash
# Interactive version selection for templates using spack-version-discovery
# Usage: select-versions.sh TEMPLATE_PATH
# Output: cookiecutter extra_context arguments (e.g., _gcc_version=15.2.0 _llvm_version=21.1.8)
#
# This script is a thin wrapper around the Python-based spack-version-discovery CLI
# with --interactive mode enabled for TUI-based version selection.

set -euo pipefail

TEMPLATE_PATH="${1:-}"
if [ -z "$TEMPLATE_PATH" ]; then
	echo "Usage: $0 TEMPLATE_PATH [--favor-managers MANAGER ...]" >&2
	exit 1
fi
shift
EXTRA_ARGS=("$@")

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

# Run the Python-based template-versions command with interactive TUI selection
# Extra args (e.g., --favor-managers brew) are forwarded to the Python CLI
cd "$VERSION_DISCOVERY_DIR" && poetry run spack-version-discovery template-versions --interactive "$TEMPLATE_PATH" "${EXTRA_ARGS[@]}"
