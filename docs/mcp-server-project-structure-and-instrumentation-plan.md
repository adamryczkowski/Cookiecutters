# MCP Server Project Structure and Instrumentation Plan

This document provides a comprehensive guide for creating a well-structured, production-ready MCP (Model Context Protocol) server project. It is based on analysis of three reference projects (Imagen-MCP, MCP-remove-background, SVG-MCP) and current MCP best practices from the official documentation and industry sources.

## Table of Contents

1. [Project Structure](#project-structure)
2. [Justfile Actions](#justfile-actions)
3. [Pre-commit Hooks](#pre-commit-hooks)
4. [Testing Strategy](#testing-strategy)
5. [Documentation](#documentation)
6. [Best Practices from Web Research](#best-practices-from-web-research)
7. [References](#references)

---

## Project Structure

### Directory Layout

A well-organized MCP server project should follow this structure:

```
Project_Name/
├── .pre-commit-config.yaml    # Pre-commit hooks configuration
├── .gitignore                 # Git ignore patterns
├── .roo/                      # Roo Code configuration (optional)
├── justfile                   # Just command runner recipes
├── pyproject.toml             # Poetry project configuration
├── poetry.lock                # Locked dependencies
├── README.md                  # Project documentation
├── LICENSE                    # License file
│
├── Project_Name/              # Main package (use underscores for Python packages)
│   ├── __init__.py            # Package exports and version
│   ├── cli.py                 # CLI entry point using Click
│   ├── config.py              # Configuration management (pydantic-settings)
│   ├── constants.py           # Constants and type definitions
│   ├── exceptions.py          # Custom exception classes
│   ├── server.py              # FastMCP server definition
│   │
│   ├── models/                # Pydantic data models
│   │   ├── __init__.py
│   │   └── *.py               # Domain-specific models
│   │
│   ├── resources/             # MCP resources (read-only data sources)
│   │   ├── __init__.py
│   │   └── *.py               # Resource implementations
│   │
│   ├── services/              # Business logic and external integrations
│   │   ├── __init__.py
│   │   └── *.py               # Service implementations
│   │
│   ├── tools/                 # MCP tools (actions/functions)
│   │   ├── __init__.py
│   │   └── *.py               # Tool implementations
│   │
│   └── utils/                 # Utility functions
│       ├── __init__.py
│       └── *.py               # Helper utilities
│
├── tests/                     # Test suite
│   ├── conftest.py            # Shared pytest fixtures
│   ├── pytest.ini             # Pytest configuration (can be empty if using pyproject.toml)
│   │
│   ├── unit/                  # Unit tests
│   │   └── test_*.py
│   │
│   ├── integration/           # Integration tests
│   │   └── test_*.py
│   │
│   ├── e2e/                   # End-to-end tests (optional)
│   │   └── test_*.py
│   │
│   ├── mocks/                 # Mock implementations
│   │   └── *.py
│   │
│   └── fixtures/              # Test fixtures/data files
│       ├── valid/
│       └── invalid/
│
├── scripts/                   # Shell scripts for automation
│   ├── test-package.sh        # Package smoke test
│   ├── spack-ensure.sh        # Spack environment setup (optional)
│   └── *.service.template     # Systemd service templates
│
├── docs/                      # Documentation
│   └── *.md                   # Design docs, plans, guides
│
└── output/                    # Generated output (gitignored)
```

### Key Files and Their Purpose

#### `pyproject.toml`

The central configuration file for the project. Should include:

```toml
[build-system]
requires = ["poetry-core>=2.0.0"]
build-backend = "poetry.core.masonry.api"

[project]
name = "Project_Name"
version = "0.1.0"
description = "MCP server description"
readme = "README.md"
requires-python = ">= 3.12"
authors = [{ name = "Author Name" }]
keywords = ["mcp", "relevant", "keywords"]

[project.urls]
Homepage = "https://github.com/username/project"
Documentation = "https://github.com/username/project#readme"
Repository = "https://github.com/username/project"

[project.scripts]
project-name = "Project_Name.cli:main"

[tool.poetry]
packages = [{ include = "Project_Name" }]

[tool.poetry.dependencies]
python = "^3.12"
fastmcp = "^2.3.0"
pydantic = "^2.10.0"
pydantic-settings = "^2.7.0"
click = "^8.1.0"

[tool.poetry.group.dev.dependencies]
pre-commit = "^4.0.1"
pyright = "^1.1.405"

[tool.poetry.group.test.dependencies]
pytest = "^8.3.0"
pytest-asyncio = "^0.25.0"
coverage = "^7.6.0"

[tool.pyright]
venvPath = "."
venv = ".venv"

[tool.pytest.ini_options]
python_files = ["test-*.py", "test_*.py", "*_test.py"]
testpaths = ["tests"]
asyncio_mode = "auto"
markers = [
    "unit: Unit tests",
    "integration: Integration tests",
    "e2e: End-to-end tests",
    "slow: Slow tests",
]

[tool.coverage.run]
source = ["Project_Name"]
branch = true

[tool.coverage.report]
show_missing = true
skip_empty = true
fail_under = 0
```

#### `__init__.py` (Package Root)

Export public API and version:

```python
"""Project_Name: MCP server description."""

from importlib.metadata import PackageNotFoundError, version

from .server import create_server, mcp
from .config import ProjectConfig
from .exceptions import ProjectError

try:
    __version__ = version("Project_Name")
except PackageNotFoundError:
    __version__ = "0.0.0.dev"

__all__ = [
    "create_server",
    "mcp",
    "ProjectConfig",
    "ProjectError",
    "__version__",
]
```

#### `cli.py`

CLI entry point using Click:

```python
"""CLI entry point for Project_Name MCP Server."""

import click

from Project_Name.server import mcp


@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx: click.Context) -> None:
    """Project_Name MCP Server CLI.

    If no command is specified, runs the server with default stdio transport.
    """
    if ctx.invoked_subcommand is None:
        ctx.invoke(serve)


@cli.command()
@click.option(
    "--transport",
    type=click.Choice(["stdio", "sse", "streamable-http", "http"]),
    default="stdio",
    help="Transport protocol for the MCP server.",
)
@click.option(
    "--port",
    type=int,
    default=8080,
    help="Port for HTTP/SSE transport.",
)
@click.option(
    "--host",
    type=str,
    default="127.0.0.1",
    help="Host for HTTP/SSE transport.",
)
@click.option(
    "--log-level",
    type=click.Choice(["debug", "info", "warning", "error"]),
    default="info",
    help="Log level for the server.",
)
def serve(transport: str, port: int, host: str, log_level: str) -> None:
    """Start the MCP server."""
    if transport == "stdio":
        mcp.run()
    elif transport == "sse":
        mcp.run(transport="sse", host=host, port=port, log_level=log_level)
    elif transport in ("streamable-http", "http"):
        mcp.run(transport="streamable-http", host=host, port=port, log_level=log_level)


def main() -> None:
    """Run the MCP server."""
    cli()


if __name__ == "__main__":
    main()
```

#### `server.py`

FastMCP server definition:

```python
"""FastMCP server definition for Project_Name."""

from fastmcp import FastMCP

from Project_Name.config import get_config

# Create the MCP server instance
mcp = FastMCP("Project_Name")


def create_server() -> FastMCP:
    """Create and configure the MCP server."""
    return mcp


# Import tools and resources to register them
from Project_Name.tools import *  # noqa: F401, F403, E402
from Project_Name.resources import *  # noqa: F401, F403, E402
```

---

## Justfile Actions

The justfile provides a consistent interface for common development tasks. All reference projects use a similar structure with strict shell settings.

### Complete Justfile Template

```just
# Strict shell for all recipes
set shell := ["bash", "-euo", "pipefail", "-c"]

# Default help
[private]
help:
    just --list

# =============================================================================
# Dependency Management
# =============================================================================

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

# Install Poetry if missing (prefers pipx, falls back to user pip in Docker)
install-poetry:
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
install-deps: install-poetry
    #!/usr/bin/env bash
    set -euo pipefail
    # Disable keyring to avoid hangs on systems with misconfigured keyring
    export POETRY_KEYRING_ENABLED=false
    # Load project configuration if present
    PYTHON_PATH=""
    USE_SPACK=""
    if [ -f ".project-config" ]; then
      source ./.project-config
    fi
    # Spack integration (optional)
    if [ -f "spack.yaml" ]; then
      if [ "$USE_SPACK" = "true" ] || command -v spack >/dev/null 2>&1; then
        bash ./scripts/spack-ensure.sh
        if [ -f ".spack-activate.sh" ]; then
          source ./.spack-activate.sh
        fi
      fi
    fi
    # Deactivate any foreign venv
    if [ -n "${VIRTUAL_ENV-}" ]; then
      PATH=$(echo "$PATH" | tr ':' '\n' | grep -v "^${VIRTUAL_ENV}/bin$" | tr '\n' ':' | sed 's/:$//')
      unset VIRTUAL_ENV
    fi
    # Configure Poetry Python
    if [ -n "$PYTHON_PATH" ] && [ -x "$PYTHON_PATH" ]; then
      echo "Configuring Poetry to use specified Python: $PYTHON_PATH"
      poetry env use "$PYTHON_PATH"
    elif [ -x ".spack-env/view/bin/python3" ]; then
      echo "Configuring Poetry to use Spack view Python: .spack-env/view/bin/python3"
      poetry env use .spack-env/view/bin/python3
    fi
    poetry install --with dev,test

# Install pre-commit hooks into .git/hooks
install-hooks: install-deps
    #!/usr/bin/env bash
    set -euo pipefail
    poetry run pre-commit install --install-hooks

# =============================================================================
# Setup
# =============================================================================

# Setup development environment: poetry deps + pre-commit hooks
setup: install-deps install-hooks
    #!/usr/bin/env bash
    set -euo pipefail
    echo "Setup complete."

# =============================================================================
# Testing
# =============================================================================

# Run all tests with coverage report
test:
    #!/usr/bin/env bash
    set -euo pipefail
    poetry run coverage run -m pytest -q
    poetry run coverage report -m

# Run only unit tests
test-unit:
    #!/usr/bin/env bash
    set -euo pipefail
    poetry run pytest tests/unit/ -v

# Run only integration tests
test-integration:
    #!/usr/bin/env bash
    set -euo pipefail
    poetry run pytest tests/integration/ -v

# Run only end-to-end tests
test-e2e:
    #!/usr/bin/env bash
    set -euo pipefail
    poetry run pytest tests/e2e/ -v

# =============================================================================
# Code Quality
# =============================================================================

# Static type checking
typecheck:
    #!/usr/bin/env bash
    set -euo pipefail
    poetry run pyright

# Run formatting hooks (fixers that modify files)
format: install-deps
    #!/usr/bin/env bash
    set -euo pipefail

    run_fmt() {
      local hook_id="$1"
      local extra_args="${2:-}"
      echo "Running $hook_id..."
      local output
      output=$(poetry run pre-commit run "$hook_id" --all-files $extra_args 2>&1) || true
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
    run_fmt beautysh
    echo "==> Formatting complete"

# Run all pre-commit hooks on all files (runs format first)
validate: format
    #!/usr/bin/env bash
    set -euo pipefail
    echo "==> Running all pre-commit hooks"
    poetry run pre-commit run --all-files

# Update pre-commit hooks to the latest versions
update-pre-commit:
    #!/usr/bin/env bash
    set -euo pipefail
    poetry run pre-commit autoupdate --freeze

# =============================================================================
# Build & Package
# =============================================================================

# Build wheel package into dist/
package:
    #!/usr/bin/env bash
    set -euo pipefail
    poetry check
    poetry build -f wheel

# Clean build artifacts and temporary files
clean:
    #!/usr/bin/env bash
    set -euo pipefail
    rm -rf build/ dist/ .pytest_cache/ .coverage* htmlcov/ .ruff_cache/ .mypy_cache/
    find . -name "__pycache__" -type d -prune -exec rm -rf {} +

# Build wheel, install into a clean venv, and smoke-test import & version
test-package:
    #!/usr/bin/env bash
    set -euo pipefail
    bash ./scripts/test-package.sh

# Recreate virtual environment with a specific Python version
recreate-venv python_version="3.12":
    #!/usr/bin/env bash
    set -euo pipefail
    echo "==> Installing Python {{ python_version }} via mise if needed..."
    mise install python@{{ python_version }} || true
    mise use python@{{ python_version }}
    PYTHON_PATH=$(find "$HOME/.local/share/mise/installs/python" -name "python" -path "*{{ python_version }}*" -type f 2>/dev/null | head -1)
    if [ ! -x "$PYTHON_PATH" ]; then
      echo "ERROR: Could not find Python {{ python_version }} executable"
      exit 1
    fi
    echo "==> Using Python: $PYTHON_PATH"
    $PYTHON_PATH --version
    echo "==> Removing existing virtual environment..."
    rm -rf .venv
    rm -f poetry.lock
    echo "==> Configuring Poetry to use Python {{ python_version }}..."
    poetry env use "$PYTHON_PATH"
    echo "==> Regenerating lock file..."
    poetry lock
    echo "==> Installing dependencies..."
    poetry install --with dev,test
    echo "==> Virtual environment recreated with Python {{ python_version }}"

# =============================================================================
# MCP Server Operations
# =============================================================================

# Run MCP server with stdio transport (default)
serve:
    #!/usr/bin/env bash
    set -euo pipefail
    poetry run project-name serve

# Run MCP server in development mode with FastMCP dev tools
dev:
    #!/usr/bin/env bash
    set -euo pipefail
    poetry run fastmcp dev Project_Name/server.py

# Run MCP server with Streamable HTTP transport (shared mode)
serve-http host="127.0.0.1" port="8080":
    #!/usr/bin/env bash
    set -euo pipefail
    echo "Starting MCP server in shared HTTP mode..."
    echo "Configure VS Code to connect to: http://{{ host }}:{{ port }}/mcp"
    poetry run project-name serve --transport streamable-http --host "{{ host }}" --port "{{ port }}"

# Check if MCP HTTP server is running
mcp-status port="8080":
    #!/usr/bin/env bash
    set -euo pipefail
    if curl -s --max-time 2 "http://127.0.0.1:{{ port }}/mcp" >/dev/null 2>&1; then
      echo "MCP HTTP server is running on port {{ port }}"
    else
      echo "MCP HTTP server is NOT running on port {{ port }}"
      exit 1
    fi

# =============================================================================
# Systemd Service Management
# =============================================================================

# Install and enable systemd user service for MCP HTTP server
install-systemd-service:
    #!/usr/bin/env bash
    set -euo pipefail
    WORKING_DIR="$(pwd)"

    # Install via pipx
    echo "Installing/updating project via pipx..."
    if pipx list 2>/dev/null | grep -q "project-name"; then
      pipx install --force "$WORKING_DIR"
    else
      pipx install "$WORKING_DIR"
    fi

    MCP_PATH="$HOME/.local/bin/project-name"
    if [ ! -x "$MCP_PATH" ]; then
      echo "Error: project-name not found at $MCP_PATH after pipx install"
      exit 1
    fi

    echo "Creating systemd user service..."
    mkdir -p ~/.config/systemd/user/
    sed -e "s|__WORKING_DIR__|$WORKING_DIR|g" \
        -e "s|__MCP_PATH__|$MCP_PATH|g" \
        scripts/project-name.service.template > ~/.config/systemd/user/project-name.service

    systemctl --user daemon-reload
    systemctl --user enable project-name
    systemctl --user start project-name

    echo ""
    echo "✓ MCP systemd service installed and started!"

# Uninstall systemd user service
uninstall-systemd-service:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "Stopping and disabling MCP systemd service..."
    systemctl --user stop project-name 2>/dev/null || true
    systemctl --user disable project-name 2>/dev/null || true
    rm -f ~/.config/systemd/user/project-name.service
    systemctl --user daemon-reload
    echo "✓ MCP systemd service uninstalled."
```

### Summary of Justfile Actions

| Action | Purpose |
|--------|---------|
| `setup` | Initialize development environment (deps + hooks) |
| `test` | Run all tests with coverage |
| `test-unit` | Run only unit tests |
| `test-integration` | Run only integration tests |
| `test-e2e` | Run only end-to-end tests |
| `typecheck` | Run static type checking with pyright |
| `format` | Run formatting hooks (auto-fix) |
| `validate` | Run all pre-commit hooks |
| `update-pre-commit` | Update pre-commit hooks to latest versions |
| `package` | Build wheel package |
| `clean` | Clean build artifacts |
| `test-package` | Build and smoke-test the package |
| `recreate-venv` | Recreate venv with specific Python version |
| `serve` | Run MCP server with stdio transport |
| `dev` | Run MCP server in development mode |
| `serve-http` | Run MCP server with HTTP transport |
| `mcp-status` | Check if HTTP server is running |
| `install-systemd-service` | Install systemd user service |
| `uninstall-systemd-service` | Uninstall systemd user service |

---

## Pre-commit Hooks

Pre-commit hooks ensure code quality and consistency. The configuration uses frozen commit hashes for reproducibility.

### `.pre-commit-config.yaml`

```yaml
---
repos:
  # Standard pre-commit hooks
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: 3e8a8703264a2f4a69428a0aa4dcb512790b2c8c  # frozen: v6.0.0
    hooks:
      - id: end-of-file-fixer
        exclude: ^spack\.lock$
      - id: trailing-whitespace
      - id: check-added-large-files
      - id: check-merge-conflict
      - id: check-case-conflict
      - id: check-json
      - id: check-toml
      - id: check-yaml
      - id: mixed-line-ending
      - id: debug-statements

  # Security: detect secrets in code
  - repo: https://github.com/sirwart/ripsecrets
    rev: 7d94620933e79b8acaa0cd9e60e9864b07673d86  # frozen: v0.1.11
    hooks:
      - id: ripsecrets

  # Python linting and formatting with Ruff
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: 5ba58aca0bd5bc7c0e1c0fc45af2e88d6a2bde83  # frozen: v0.14.10
    hooks:
      - id: ruff
        name: ruff lint
        args: [--fix]
      - id: ruff-format
        name: ruff-format

  # Poetry configuration validation
  - repo: https://github.com/python-poetry/poetry
    rev: b9e5d79fc57de2f2e60973019d56662b7398440b  # frozen: 2.2.1
    hooks:
      - id: poetry-check
        name: poetry check

  # Static type checking
  - repo: https://github.com/RobertCraigie/pyright-python
    rev: 53e8efb4638daca6c541d18ad35dafb0e5d9f34d  # frozen: v1.1.407
    hooks:
      - id: pyright
        name: pyright

  # Spell checking for documentation
  - repo: https://github.com/codespell-project/codespell
    rev: 63c8f8312b7559622c0d82815639671ae42132ac  # frozen: v2.4.1
    hooks:
      - id: codespell
        files: \.(md|rst|adoc|txt)$
        args: [-L, thirdparty]

  # Local hooks for testing
  - repo: local
    hooks:
      - id: pytest
        name: pytest with coverage
        entry: bash -c 'poetry run coverage run --source Project_Name -m pytest -W error::RuntimeWarning && poetry run coverage report -m'
        language: system
        pass_filenames: false
        always_run: true
      - id: valgrind-pytests
        name: valgrind memcheck for pytest (manual)
        entry: bash scripts/valgrind-pytests.sh
        language: system
        pass_filenames: false
        stages: [manual]
        always_run: true

  # YAML formatting
  - repo: https://github.com/lyz-code/yamlfix
    rev: f857ca370af3db7e5e181373d45c06a148fac3f8  # frozen: 1.19.1
    hooks:
      - id: yamlfix

  # YAML linting
  - repo: https://github.com/adrienverge/yamllint
    rev: 79a6b2b1392eaf49cdd32ac4f14be1a809bbd8f7  # frozen: v1.37.1
    hooks:
      - id: yamllint
        args:
          - -d
          - '{extends: default, rules: {line-length: {max: 120}, truthy: disable}}'

  # Shell script formatting
  - repo: https://github.com/adamryczkowski/beautysh
    rev: 852c59e69c197d05e69e4fc9388abbef3f79f524  # frozen: v6.2.3
    hooks:
      - id: beautysh
        args: [--indent-size=4, --tab, --force-function-style=fnpar]

  # Shell script linting (manual stage)
  - repo: https://github.com/detailyang/pre-commit-shell
    rev: 062f0b028ae65827e04f91c1e6738cfcbe9b337f  # frozen: 1.0.5
    hooks:
      - id: shell-lint
        stages: [manual]
```

### Pre-commit Hooks Summary

| Hook | Purpose | Category |
|------|---------|----------|
| `end-of-file-fixer` | Ensure files end with newline | Formatting |
| `trailing-whitespace` | Remove trailing whitespace | Formatting |
| `check-added-large-files` | Prevent large files in commits | Safety |
| `check-merge-conflict` | Detect merge conflict markers | Safety |
| `check-case-conflict` | Detect case-insensitive filename conflicts | Safety |
| `check-json` | Validate JSON syntax | Validation |
| `check-toml` | Validate TOML syntax | Validation |
| `check-yaml` | Validate YAML syntax | Validation |
| `mixed-line-ending` | Normalize line endings | Formatting |
| `debug-statements` | Detect debug statements (print, pdb) | Safety |
| `ripsecrets` | Detect hardcoded secrets | Security |
| `ruff` | Python linting with auto-fix | Linting |
| `ruff-format` | Python code formatting | Formatting |
| `poetry-check` | Validate pyproject.toml | Validation |
| `pyright` | Static type checking | Type Safety |
| `codespell` | Spell checking in docs | Documentation |
| `pytest` | Run tests with coverage | Testing |
| `yamlfix` | YAML formatting | Formatting |
| `yamllint` | YAML linting | Linting |
| `beautysh` | Shell script formatting | Formatting |
| `shell-lint` | Shell script linting (manual) | Linting |

---

## Testing Strategy

### Test-Driven Development Approach

Following TDD principles:

1. **Write tests first** before implementing features
2. **Red-Green-Refactor** cycle:
   - Red: Write a failing test
   - Green: Write minimal code to pass
   - Refactor: Improve code while keeping tests green
3. **Test coverage** as a metric, not a goal

### Test Organization

```
tests/
├── conftest.py           # Shared fixtures
├── pytest.ini            # Pytest configuration (optional, use pyproject.toml)
│
├── unit/                 # Fast, isolated tests
│   ├── test_config.py
│   ├── test_constants.py
│   ├── test_exceptions.py
│   ├── test_models.py
│   ├── test_services.py
│   └── test_tools.py
│
├── integration/          # Tests with external dependencies
│   ├── test_server.py
│   └── test_api_client.py
│
├── e2e/                  # End-to-end tests
│   └── test_full_workflow.py
│
├── mocks/                # Mock implementations
│   └── mock_client.py
│
└── fixtures/             # Test data
    ├── valid/
    └── invalid/
```

### Testing Frameworks and Tools

| Tool | Purpose |
|------|---------|
| `pytest` | Test framework |
| `pytest-asyncio` | Async test support |
| `coverage` | Code coverage measurement |
| `inline-snapshot` | Snapshot testing (optional) |
| `pytest-httpx` | HTTP mocking for httpx (optional) |

### Pytest Configuration in `pyproject.toml`

```toml
[tool.pytest.ini_options]
python_files = ["test-*.py", "test_*.py", "*_test.py"]
testpaths = ["tests"]
asyncio_mode = "auto"
markers = [
    "unit: Unit tests",
    "integration: Integration tests",
    "e2e: End-to-end tests",
    "slow: Slow tests (rendering, etc.)",
]

[tool.coverage.run]
source = ["Project_Name"]
branch = true

[tool.coverage.report]
show_missing = true
skip_empty = true
fail_under = 0
```

### Sample Test Fixtures (`conftest.py`)

```python
"""Shared pytest fixtures for Project_Name tests."""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.fixture
def fixtures_dir() -> Path:
    """Return the path to the test fixtures directory."""
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def valid_fixtures_dir(fixtures_dir: Path) -> Path:
    """Return the path to valid fixtures."""
    return fixtures_dir / "valid"


@pytest.fixture
def invalid_fixtures_dir(fixtures_dir: Path) -> Path:
    """Return the path to invalid fixtures."""
    return fixtures_dir / "invalid"


@pytest.fixture
def temp_output_dir(tmp_path: Path) -> Path:
    """Provide a temporary directory for test output."""
    output_dir = tmp_path / "test_output"
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


@pytest.fixture
def mock_client() -> MagicMock:
    """Provide a mock API client for testing."""
    client = MagicMock()
    client.call = AsyncMock(return_value={"success": True})
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=None)
    return client
```

### Sample Unit Test

```python
"""Unit tests for validator module."""

import pytest

from Project_Name.services.validator import Validator
from Project_Name.models.types import ValidationResult


class TestValidatorValidInputs:
    """Tests for validating correct inputs."""

    def test_validate_minimal_input(self, minimal_input: str) -> None:
        """Test validation of a minimal valid input."""
        validator = Validator()
        result = validator.validate(minimal_input)

        assert isinstance(result, ValidationResult)
        assert result.valid is True
        assert len(result.errors) == 0

    def test_validate_complex_input(self, complex_input: str) -> None:
        """Test validation of a complex valid input."""
        validator = Validator()
        result = validator.validate(complex_input)

        assert result.valid is True
        assert len(result.errors) == 0


class TestValidatorInvalidInputs:
    """Tests for validating incorrect inputs."""

    def test_validate_malformed_input(self, malformed_input: str) -> None:
        """Test validation of malformed input."""
        validator = Validator()
        result = validator.validate(malformed_input)

        assert result.valid is False
        assert len(result.errors) > 0
        assert any(e.line is not None for e in result.errors)
```

### In-Memory Testing with FastMCP Client

FastMCP provides efficient in-memory testing:

```python
"""Integration tests using FastMCP in-memory transport."""

import pytest
from fastmcp import Client

from Project_Name.server import mcp


@pytest.mark.asyncio
async def test_tool_execution():
    """Test tool execution via in-memory transport."""
    async with Client(mcp) as client:
        tools = await client.list_tools()
        assert len(tools) > 0

        result = await client.call_tool("my_tool", {"param": "value"})
        assert result.content[0].text == "expected_output"
```

---

## Documentation

### Required Documentation Files

| File | Purpose |
|------|---------|
| `README.md` | Project overview, installation, usage |
| `LICENSE` | License terms (MIT recommended) |
| `CHANGELOG.md` | Version history and changes |
| `CONTRIBUTING.md` | Contribution guidelines (optional) |
| `docs/*.md` | Design documents, plans, guides |

### README.md Structure

A comprehensive README should include:

1. **Title and Description** - What the project does
2. **Features** - Key capabilities
3. **Supported Models/Options** - If applicable
4. **Installation** - Multiple installation methods
   - pipx (recommended for CLI)
   - Poetry (development)
   - pip
5. **Usage** - Running the server
6. **MCP Client Configuration** - Examples for:
   - Claude Desktop
   - Cline / Roo Code
   - Generic MCP clients
7. **Tools Reference** - Documentation for each tool
8. **Resources Reference** - Documentation for each resource
9. **Development** - Setup, testing, code quality
10. **Project Structure** - Directory layout
11. **License** - License information

### Example README Template

See the reference projects for comprehensive README examples:
- [Imagen-MCP README](https://github.com/adamryczkowski/Imagen-MCP)
- [SVG-MCP README](https://github.com/adamryczkowski/SVG-MCP)
- [MCP-remove-background README](https://github.com/adamryczkowski/MCP-remove-background)

---

## Best Practices from Web Research

Based on research from official MCP documentation and industry sources, here are the key best practices for MCP server development:

### 1. Treat Each Server as a Bounded Context

- Model your MCP server around a single microservice domain
- Expose only capabilities that belong to that domain
- Keep tools cohesive and uniquely named
- Use clear, JSON-schema'd inputs and outputs

**Source:** [The New Stack - 15 Best Practices for Building MCP Servers](https://thenewstack.io/15-best-practices-for-building-mcp-servers-in-production/)

### 2. Prefer Stateless, Idempotent Tool Design

- Make tool calls idempotent
- Accept client-generated request IDs
- Return deterministic results for the same inputs
- Use pagination tokens and cursors for list operations

### 3. Choose the Right Transport

- **stdio**: Maximum client compatibility, best for development
- **Streamable HTTP**: Networked, horizontally scalable servers (production)
- **SSE**: Deprecated, replaced by Streamable HTTP in 2025-06-18 spec

**Source:** [MCP Specification - Transports](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports)

### 4. Build for Security First

- OAuth 2.1 is mandatory for HTTP-based transports (March 2025 spec)
- Don't use session IDs for auth
- Generate non-predictable session identifiers
- Verify all authorized requests
- Minimize data exposure
- Never echo secrets in tool results

**Source:** [MCP Security Best Practices](https://modelcontextprotocol.io/specification/2025-06-18/basic/security_best_practices)

### 5. Adopt Dual UX (Agent and Human)

- Responses must be LLM-parsable AND human-readable
- Use structured content with JSON schemas for the model
- Use traditional content blocks for users
- Keep error messages actionable with machine-readable codes

### 6. Instrument Like a Production Microservice

- Emit structured logs with correlation IDs
- Include tool name and invocation ID
- Record latency, success/failure, and token-cost hints
- Surface soft limits and rate limits explicitly

### 7. Version Your Surface Area

- Use semantic versioning for your server and individual tools
- Publish tool list, resource types, and optional features at handshake
- Allow clients to adapt behavior programmatically

### 8. Keep Prompts, Tools, and Resources Decoupled

- Store reusable prompts server-side via MCP prompts interface
- Don't hardcode long templates into tools
- Treat resources as read-only context surfaces with explicit URIs

### 9. Handle Streaming and Large Outputs Responsibly

- Emit incremental chunks for long operations
- Advertise total counts where feasible
- Return handles/URIs to resources instead of inlining large payloads

### 10. Test with Real Hosts and Failure Injection

- Validate against multiple MCP clients/hosts
- Inject faults: slow downstreams, partial failures, malformed inputs
- Use official quickstart and inspector tools
- Test both traditional and structured content outputs

### 11. Package and Ship Like a Microservice

- Containerize your servers
- Clearly declare transport and invocation commands
- Publish minimal runtime images
- Provide README with tool catalog, schemas, examples, security notes

### 12. Respect Platform Ecosystem Realities

- Capabilities differ by host
- OAuth 2.1 and structured content may not be universally available
- Implement graceful degradation and feature flags

### 13. Mind API Design Fundamentals

- Keep microservice API clean with least-privilege operations
- Clear resource lifecycles
- Eventual consistency where appropriate
- Idempotent mutations

### 14. Document Risks and Obtain Consent

- For state-changing or costly actions, require confirmation
- Support "dry-run" mode
- Return diff of intended changes before execution

---

## References

### Official Documentation

- [Model Context Protocol Specification](https://modelcontextprotocol.io/specification/)
- [MCP Security Best Practices](https://modelcontextprotocol.io/specification/2025-06-18/basic/security_best_practices)
- [MCP Roadmap](https://modelcontextprotocol.io/development/roadmap)

### FastMCP

- [FastMCP Documentation](https://gofastmcp.com)
- [FastMCP GitHub Repository](https://github.com/jlowin/fastmcp)

### Industry Best Practices

- [The New Stack - 15 Best Practices for Building MCP Servers in Production](https://thenewstack.io/15-best-practices-for-building-mcp-servers-in-production/)

### Reference Projects

- [Imagen-MCP](https://github.com/adamryczkowski/Imagen-MCP) - Image generation MCP server
- [SVG-MCP](https://github.com/adamryczkowski/SVG-MCP) - SVG operations MCP server
- [MCP-remove-background](https://github.com/adamryczkowski/MCP-remove-background) - Background removal MCP server

### Tools and Libraries

- [Poetry](https://python-poetry.org/) - Python dependency management
- [Just](https://just.systems/) - Command runner
- [Pre-commit](https://pre-commit.com/) - Git hooks framework
- [Ruff](https://docs.astral.sh/ruff/) - Python linter and formatter
- [Pyright](https://github.com/microsoft/pyright) - Static type checker
- [Pytest](https://docs.pytest.org/) - Testing framework

---

## Appendix: Scripts

### `scripts/test-package.sh`

```bash
#!/usr/bin/env bash
set -euo pipefail

# test-package.sh - Build wheel, install into a clean virtualenv, and smoke test

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
project_root="${script_dir%/scripts}"
cd "${project_root}"

if ! command -v poetry >/dev/null 2>&1; then
    echo "poetry not found on PATH. Run 'just install-poetry' first." >&2
    exit 127
fi

# Deactivate any foreign venv
if [ -n "${VIRTUAL_ENV-}" ]; then
    deactivate || true
fi

# Clean and build
rm -rf dist build
poetry check
poetry build -f wheel

wheel="$(ls -t dist/*.whl 2>/dev/null | head -n1)"
if [ -z "${wheel}" ] || [ ! -f "${wheel}" ]; then
    echo "Wheel not found in dist/ after build." >&2
    exit 2
fi

venv_dir=".testpkg-venv"
rm -rf "${venv_dir}"
python3 -m venv "${venv_dir}"
source "${venv_dir}/bin/activate"
python -m pip install --upgrade pip setuptools wheel
python -m pip install "${wheel}"

# Read expected version
expected_version="$(python - <<'PY'
import tomllib
with open("pyproject.toml","rb") as f:
    data = tomllib.load(f)
print(data.get("project",{}).get("version",""))
PY
)"

if [ -z "${expected_version}" ]; then
    echo "Failed to extract version from pyproject.toml" >&2
    deactivate || true
    exit 3
fi

dist_name="Project_Name"
module_name="Project_Name"

# Smoke tests
python - <<PY
import importlib, importlib.metadata
name = "${dist_name}"
mod = importlib.import_module("${module_name}")
ver = importlib.metadata.version(name)
print(f"Installed {name}=={ver}")
assert ver == "${expected_version}", f"Version mismatch: {ver} != ${expected_version}"
PY

deactivate
rm -rf "${venv_dir}"
echo "test-package: success"
```

### `scripts/project-name.service.template`

```ini
[Unit]
Description=Project_Name MCP Server
After=network.target

[Service]
Type=simple
WorkingDirectory=__WORKING_DIR__
ExecStart=__MCP_PATH__ serve --transport streamable-http --port 8080
Restart=on-failure
RestartSec=5
Environment=PATH=/usr/local/bin:/usr/bin:/bin

[Install]
WantedBy=default.target
```

---

*Document created: 2025-12-30*
*Based on analysis of Imagen-MCP, MCP-remove-background, and SVG-MCP reference projects*
