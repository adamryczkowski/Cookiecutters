"""Justfile integration with unified environment activation.

This module provides utilities for integrating the unified environment
activation mechanism (ensure-environment.sh) into justfile templates.
It generates consistent recipe patterns that source the environment
before executing commands.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class ActivationStrategy(Enum):
    """Strategy for activating the environment in justfile recipes."""

    EXPLICIT_SOURCE = "explicit_source"
    """Source ensure-environment.sh explicitly in each recipe that needs it."""

    WRAPPER_SCRIPT = "wrapper_script"
    """Use run-in-env.sh wrapper for commands that need the environment."""


@dataclass(frozen=True)
class JustfileConfig:
    """Configuration for justfile generation."""

    activation_strategy: ActivationStrategy = ActivationStrategy.EXPLICIT_SOURCE
    use_poetry: bool = True
    use_spack: bool = False
    use_mamba: bool = False
    use_mise: bool = False


# Shell fragment to source the unified environment script
_SOURCE_ENV_FRAGMENT = """\
    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi"""

# Compact version for inline use
_SOURCE_ENV_INLINE = "source ./scripts/ensure-environment.sh 2>/dev/null || true"


def generate_source_env_fragment(indent: int = 4) -> str:
    """Generate the shell fragment to source ensure-environment.sh.

    Args:
        indent: Number of spaces for indentation.

    Returns:
        Shell fragment that sources the environment script.
    """
    lines = [
        "# Source unified environment activation",
        'if [ -f "./scripts/ensure-environment.sh" ]; then',
        "  # shellcheck disable=SC1091",
        "  source ./scripts/ensure-environment.sh",
        "fi",
    ]
    prefix = " " * indent
    return "\n".join(prefix + line for line in lines)


def generate_wrapper_command(command: str) -> str:
    """Generate a command that uses run-in-env.sh wrapper.

    Args:
        command: The command to wrap.

    Returns:
        Command string using the wrapper script.
    """
    return f"./scripts/run-in-env.sh {command}"


def generate_private_ensure_env_recipe() -> str:
    """Generate a private recipe that ensures the environment is set up.

    This recipe can be used as a dependency for other recipes.
    """
    return """\
# Ensure unified environment is activated (sources ensure-environment.sh)
[private]
ensure-env:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi
    # Verify environment is ready
    if [ -z "${_PROJECT_ENV_LOADED:-}" ]; then
      echo "Warning: Environment activation script did not set _PROJECT_ENV_LOADED" >&2
    fi
"""


def generate_recipe_with_env(
    name: str,
    commands: list[str],
    *,
    dependencies: list[str] | None = None,
    private: bool = False,
    doc: str | None = None,
    strategy: ActivationStrategy = ActivationStrategy.EXPLICIT_SOURCE,
) -> str:
    """Generate a justfile recipe that activates the environment.

    Args:
        name: Recipe name.
        commands: List of shell commands to execute.
        dependencies: Optional list of recipe dependencies.
        private: Whether the recipe should be private.
        doc: Optional documentation comment.
        strategy: Activation strategy to use.

    Returns:
        Complete justfile recipe as a string.
    """
    lines: list[str] = []

    # Add documentation comment
    if doc:
        lines.append(f"# {doc}")

    # Add private attribute
    if private:
        lines.append("[private]")

    # Recipe header with dependencies
    deps_str = " ".join(dependencies) if dependencies else ""
    if deps_str:
        lines.append(f"{name}: {deps_str}")
    else:
        lines.append(f"{name}:")

    # Recipe body
    lines.append("    #!/usr/bin/env bash")
    lines.append("    set -euo pipefail")

    if strategy == ActivationStrategy.EXPLICIT_SOURCE:
        # Add environment sourcing
        lines.append("    # Source unified environment activation")
        lines.append('    if [ -f "./scripts/ensure-environment.sh" ]; then')
        lines.append("      # shellcheck disable=SC1091")
        lines.append("      source ./scripts/ensure-environment.sh")
        lines.append("    fi")

    # Add commands
    for cmd in commands:
        if strategy == ActivationStrategy.WRAPPER_SCRIPT:
            lines.append(f"    ./scripts/run-in-env.sh {cmd}")
        else:
            lines.append(f"    {cmd}")

    return "\n".join(lines)


def generate_install_deps_recipe(config: JustfileConfig) -> str:
    """Generate the install-deps recipe with unified environment activation.

    Args:
        config: Justfile configuration.

    Returns:
        Complete install-deps recipe as a string.
    """
    recipe = """\
# Install project dependencies inside an in-project venv
[private]
install-deps: install-poetry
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
      # Remove VIRTUAL_ENV/bin from PATH
      PATH=$(echo "$PATH" | tr ':' '\\n' | grep -v "^${VIRTUAL_ENV}/bin$" | \\
        tr '\\n' ':' | sed 's/:$//')
      unset VIRTUAL_ENV
    fi

    # Configure Poetry Python
    # Priority: PYTHON_PATH from config > Spack view Python > mamba Python > auto-detect
    if [ -n "$PYTHON_PATH" ] && [ -x "$PYTHON_PATH" ]; then
      echo "Configuring Poetry to use specified Python: $PYTHON_PATH"
      poetry env use "$PYTHON_PATH"
    elif [ -x ".spack-env/view/bin/python3" ]; then
      echo "Configuring Poetry to use Spack view Python: .spack-env/view/bin/python3"
      poetry env use .spack-env/view/bin/python3
    fi

    poetry install --with dev,test
"""
    return recipe


def generate_install_hooks_recipe() -> str:
    """Generate the install-hooks recipe with unified environment activation."""
    return """\
# Install prek hooks into .git/hooks
install-hooks: install-deps
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi
    poetry run prek install --install-hooks
"""


def generate_format_recipe() -> str:
    """Generate the format recipe with unified environment activation."""
    return """\
# Run formatting hooks (fixers that modify files)
format: install-deps
    #!/usr/bin/env bash
    set -euo pipefail

    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi

    # Helper function to run a formatter with clean output
    run_fmt() {
      local hook_id="$1"
      local extra_args="${2:-}"
      echo "Running $hook_id..."
      local output
      output=$(poetry run prek run "$hook_id" --all-files $extra_args 2>&1) || true
      # Check if hook exists
      if echo "$output" | grep -q "No hook with id"; then
        return 0
      fi
      # Show files that were modified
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
"""


def generate_validate_recipe() -> str:
    """Generate the validate recipe with unified environment activation."""
    return """\
# Run all prek hooks on all files (runs format first)
validate: format
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi
    echo "==> Running all prek hooks"
    poetry run prek run --all-files
"""


def generate_test_recipe() -> str:
    """Generate the test recipe with unified environment activation."""
    return """\
# Run unit tests with coverage report
test:
    #!/usr/bin/env bash
    set -euo pipefail
    # Source unified environment activation
    if [ -f "./scripts/ensure-environment.sh" ]; then
      # shellcheck disable=SC1091
      source ./scripts/ensure-environment.sh
    fi
    poetry run coverage run -m pytest -q
    poetry run coverage report -m
"""


def update_justfile_with_env_activation(
    justfile_path: Path,
    config: JustfileConfig,
) -> str:
    """Read a justfile and update recipes to use unified environment activation.

    This is a helper for migration - it reads an existing justfile and
    returns a modified version with environment activation added.

    Args:
        justfile_path: Path to the justfile to update.
        config: Justfile configuration.

    Returns:
        Updated justfile content.

    Note:
        This function performs a best-effort transformation. Complex justfiles
        may need manual adjustment.
    """
    content = justfile_path.read_text()

    # Add ensure-env recipe if not present
    if "ensure-env:" not in content and "[private]\nensure-env:" not in content:
        # Find a good insertion point (after shell setting)
        lines = content.split("\n")
        insert_idx = 0
        for i, line in enumerate(lines):
            if line.startswith("set shell"):
                insert_idx = i + 2  # After shell setting and blank line
                break

        ensure_env_recipe = generate_private_ensure_env_recipe()
        lines.insert(insert_idx, ensure_env_recipe)
        content = "\n".join(lines)

    return content


def generate_justfile_header() -> str:
    """Generate the standard justfile header with shell settings."""
    return """\
# Strict shell for all recipes
set shell := ["bash", "-euo", "pipefail", "-c"]

# Default help
[private]
help:
    just --list

"""
