# Python/Poetry project recipes
# This module provides recipes for Poetry-based Python projects
# Uses unified environment activation via ensure-environment.sh

# Install Poetry if missing (prefers pipx, falls back to user pip in Docker)
install-poetry: install-pipx
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v poetry >/dev/null 2>&1; then
      exit 0
    fi
    if [ -f /.dockerenv ] && [ "$(whoami)" != "root" ]; then
      python3 -m pip install --user poetry
      if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
        export PATH="$HOME/.local/bin:$PATH"
      fi
      exit 0
    fi
    just install-pipx-dependency "poetry"

# Install project dependencies inside an in-project venv
[private]
install-deps-poetry: install-poetry
    #!/usr/bin/env bash
    set -euo pipefail
    # Disable keyring to avoid hangs on systems with misconfigured keyring
    export POETRY_KEYRING_ENABLED=false

    # Source unified environment activation (handles Spack, mamba, mise, etc.)
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi

    # Load project configuration if present (contains PYTHON_PATH overrides)
    PYTHON_PATH=""
    if [ -f ".project-config" ]; then
      # shellcheck disable=SC1091
      source ./.project-config
    fi

    # Deactivate any foreign venv to avoid confusion with Poetry's .venv
    if [ -n "${VIRTUAL_ENV-}" ]; then
      PATH=$(echo "$PATH" | tr ':' '\n' | grep -v "^${VIRTUAL_ENV}/bin$" | tr '\n' ':' | sed 's/:$//')
      unset VIRTUAL_ENV
    fi

    # Tell Poetry which Python to use for the virtualenv
    # Priority: PYTHON_PATH from config > Spack view Python > auto-detect
    if [ -n "$PYTHON_PATH" ] && [ -x "$PYTHON_PATH" ]; then
      echo "Configuring Poetry to use specified Python: $PYTHON_PATH"
      poetry env use "$PYTHON_PATH"
    elif [ -x ".spack-env/view/bin/python3" ]; then
      echo "Configuring Poetry to use Spack view Python: .spack-env/view/bin/python3"
      poetry env use .spack-env/view/bin/python3
    fi
    poetry install --with dev,test

# Install prek hooks for Poetry projects
[private]
install-hooks-poetry: install-deps-poetry
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi
    poetry run prek install --install-hooks

# Run unit tests with coverage report
test-poetry:
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi
    poetry run coverage run -m pytest -q
    poetry run coverage report -m

# Static type checking with pyright
typecheck-poetry:
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi
    poetry run pyright

# Run formatting hooks for Python projects
format-poetry: install-deps-poetry
    #!/usr/bin/env bash
    set -euo pipefail

    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi

    run_fmt() {
      local hook_id="$1"
      local extra_args="${2:-}"
      echo "Running $hook_id..."
      local output
      output=$(poetry run prek run "$hook_id" --all-files $extra_args 2>&1) || true
      if echo "$output" | grep -q "No hook with id"; then
        return 0
      fi
      if echo "$output" | grep -qE "(Fixing|Fixed|files were modified)"; then
        echo "$output" | grep -E "^Fixing" | head -20 || true
      fi
    }

    echo "==> Running formatting hooks"
    run_fmt end-of-file-fixer
    run_fmt trailing-whitespace
    run_fmt mixed-line-ending
    run_fmt ruff
    run_fmt ruff-format
    run_fmt yamlfix
    run_fmt shfmt
    run_fmt taplo-format
    run_fmt format-justfiles
    echo "==> Formatting complete"

# Run all prek hooks for Poetry projects
validate-poetry: format-poetry
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi
    echo "==> Running all prek hooks"
    poetry run prek run --all-files

# Upgrade Poetry dependencies
upgrade-pip-dependencies:
    #!/usr/bin/env bash
    set -euo pipefail
    poetry update

# Build wheel package into dist/
package-poetry:
    #!/usr/bin/env bash
    set -euo pipefail
    poetry check
    poetry build -f wheel

# Clean Python build artifacts
clean-poetry:
    #!/usr/bin/env bash
    set -euo pipefail
    rm -rf build/ dist/ .pytest_cache/ .coverage* htmlcov/ .ruff_cache/ .mypy_cache/
    find . -name "__pycache__" -type d -prune -exec rm -rf {} +
