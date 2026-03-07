#!/usr/bin/env bash
# run-in-env.sh - Run a command within the project environment
# Usage: ./scripts/run-in-env.sh <command> [args...]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Source the environment activation script
# shellcheck disable=SC1091
source "$SCRIPT_DIR/ensure-environment.sh"

# Execute the command
exec "$@"
