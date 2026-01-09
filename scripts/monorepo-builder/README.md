# Monorepo Builder

A tool for combining multiple cookiecutter templates into a single, coherent
monorepo with shared instrumentation.

## Overview

The monorepo builder allows users to:

- Select multiple cookiecutter templates from the Cookiecutters repository
- Configure each subproject with its own settings
- Specify dependencies between subprojects
- Generate a unified monorepo with:
  - Root justfile with module declarations
  - Shared pre-commit configuration
  - Dependency-ordered build/test commands
  - `.monorepo.yaml` metadata file

## Installation

```bash
cd scripts/monorepo-builder
poetry install
```

## Usage

```bash
# Show help
poetry run monorepo-builder --help

# Create a new monorepo (interactive)
poetry run monorepo-builder create

# List available templates
poetry run monorepo-builder list-templates
```

## Development

```bash
# Install development dependencies
poetry install

# Run tests
poetry run pytest

# Run tests with coverage
poetry run pytest --cov=monorepo_builder --cov-report=term-missing

# Type checking
poetry run pyright
```

## Project Structure

```text
monorepo_builder/
├── __init__.py
├── __main__.py          # Entry point for python -m
├── cli.py               # CLI commands (Typer)
├── core/
│   ├── __init__.py
│   ├── builder.py       # Main orchestrator (future)
│   ├── models.py        # Pydantic models
│   └── exceptions.py    # Custom exceptions
├── prompts/             # Interactive prompts (future)
├── templates/           # Template discovery/generation (future)
├── config/              # Config file processors (future)
├── metadata/            # .monorepo.yaml handling (future)
├── graph/               # Dependency graph (future)
└── output/              # Root file generation (future)
```

## License

MIT
