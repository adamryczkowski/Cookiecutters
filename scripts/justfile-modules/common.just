# Common justfile recipes shared across all templates
# This module provides base utilities used by other modules

# Ensure pipx is available (user-local, no sudo)
[private]
install-pipx:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v pipx >/dev/null 2>&1; then
      exit 0
    fi
    python3 -m pip install --user pipx
    python3 -m pipx ensurepath 2>/dev/null || pipx ensurepath || true

# Install a tool via pipx if not present
[private]
install-pipx-dependency name command_name="{{name}}": install-pipx
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v {{ command_name }} >/dev/null 2>&1; then
      exit 0
    fi
    pipx install {{ name }}

# Clean common build artifacts and caches
[private]
clean-common:
    #!/usr/bin/env bash
    set -euo pipefail
    rm -rf .pytest_cache/ .coverage* htmlcov/ .ruff_cache/ .mypy_cache/ 2>/dev/null || true
    find . -name "__pycache__" -type d -prune -exec rm -rf {} + 2>/dev/null || true
    find . -type d -name ".cache" -prune -exec rm -rf {} + 2>/dev/null || true
