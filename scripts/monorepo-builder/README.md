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

## Quick Start

The easiest way to use the monorepo builder is through the root justfile:

```bash
# From the Cookiecutters repository root
just create-monorepo

# List available templates
just list-monorepo-templates

# Show verbose template details
just list-monorepo-templates -V
```

## Installation

### Via Root Justfile (Recommended)

The monorepo builder is automatically set up when you run `just create-monorepo`
from the Cookiecutters repository root. No manual installation required.

### Manual Installation

If you need to run the tool directly:

```bash
cd scripts/monorepo-builder
poetry install
```

## Usage

### Creating a Monorepo

```bash
# Interactive mode (recommended)
just create-monorepo

# Specify output directory
just create-monorepo --output /path/to/output

# Specify monorepo name
just create-monorepo --name my-project
```

The interactive wizard will guide you through:

1. **Monorepo configuration**: Name, location, and environment settings
2. **Template selection**: Choose from available cookiecutter templates
3. **Subproject configuration**: Configure each subproject's settings
4. **Dependencies**: Specify dependencies between subprojects

### Listing Templates

```bash
# List all available templates
just list-monorepo-templates

# Show excluded templates too
just list-monorepo-templates --show-excluded

# Filter by category
just list-monorepo-templates --category python

# Verbose output with variable details
just list-monorepo-templates --verbose
```

### Direct CLI Usage

If you prefer to run the CLI directly:

```bash
cd scripts/monorepo-builder

# Show help
poetry run monorepo-builder --help

# Create a new monorepo
poetry run monorepo-builder create

# List templates
poetry run monorepo-builder list-templates
```

## Generated Monorepo Structure

When you create a monorepo, the following structure is generated:

```text
my-monorepo/
├── .git/
├── .gitignore                      # Root gitignore (aggregated)
├── .pre-commit-config.yaml         # Root pre-commit config
├── .editorconfig                   # Editor configuration
├── .monorepo.yaml                  # Monorepo metadata
├── justfile                        # Root justfile with modules
├── README.md                       # Monorepo documentation
├── spack.yaml                      # Spack environment (if enabled)
├── mise.toml                       # mise configuration (if enabled)
├── scripts/
│   └── common.just                 # Shared justfile recipes
│
├── lib-core/                       # Example: simple-python-1
│   ├── .pre-commit-config.yaml     # orphan: true
│   ├── justfile                    # Works as module
│   ├── pyproject.toml
│   └── ...
│
├── app-main/                       # Example: mcp-server-python
│   ├── .pre-commit-config.yaml     # orphan: true
│   ├── justfile                    # Works as module
│   └── ...
│
└── docs/                           # Example: asciidoc-framework
    ├── .pre-commit-config.yaml     # orphan: true
    ├── justfile                    # Works as module
    └── ...
```

## Available Templates

The following templates can be combined into a monorepo:

| Template                | Category      | Description                     |
| ----------------------- | ------------- | ------------------------------- |
| `simple-python-1`       | Python        | Simple Python library           |
| `mcp-server-python`     | Python        | MCP server with Python          |
| `simple-cpp23`          | C++           | C++23 project with CMake        |
| `nanobind-cpp23-poetry` | Mixed         | Python bindings for C++23       |
| `bash`                  | Shell         | Bash script project             |
| `asciidoc-framework`    | Documentation | AsciiDoc documentation          |
| `slidev-presentation`   | Presentation  | Slidev presentation project     |
| `flutter-cpp-ffi`       | Mobile        | Flutter app with C++ FFI        |

Note: `complex-python-1` is excluded as it generates its own monorepo structure.

## Development

### Running Tests

```bash
cd scripts/monorepo-builder

# Run tests with coverage
poetry run pytest --cov=monorepo_builder --cov-report=term-missing

# Run specific test
poetry run pytest -v -k "test_name"
```

### Type Checking

```bash
poetry run pyright
```

### Validation

```bash
# Run all checks
just validate

# Format code
just format
```

## Environment Management

The monorepo builder supports two environment management tools:

| Tool      | Purpose                                          | Default |
| --------- | ------------------------------------------------ | ------- |
| **Spack** | System-level packages, compilers, C++ toolchains | Off     |
| **mise**  | Development tool versions (Node.js, pnpm, etc.)  | On      |

### Generated Recipes

When environment tools are enabled, the root justfile includes:

- `setup-env` - Sets up all configured environment tools
- `_setup-spack` - Sets up Spack environment (if enabled)
- `_setup-mise` - Sets up mise environment (if enabled)

The `setup` recipe automatically calls `setup-env` before setting up subprojects:

```bash
# Setup environment and all projects
just setup

# Setup only environment tools
just setup-env

# Check environment status
just check-env
```

### Configuration

Environment tools are configured during monorepo creation:

```python
environment=EnvironmentConfig(
    python_version="3.12",
    use_spack=True,   # Enable Spack
    use_mise=True,    # Enable mise (default)
)
```

For detailed documentation, see
[docs/monorepo-environment-management.md](../../docs/monorepo-environment-management.md).

## Architecture

The monorepo builder is organized into the following modules:

- **`core/`**: Main orchestrator, models, and exceptions
- **`prompts/`**: Interactive prompt handlers
- **`templates/`**: Template discovery and generation
- **`config/`**: Configuration file processors (YAML, TOML, justfile)
- **`metadata/`**: `.monorepo.yaml` schema and handling
- **`graph/`**: Dependency graph and topological sort
- **`output/`**: Root file generation
- **`environment/`**: Environment tool detection and management

For detailed architecture documentation, see
[docs/monorepo-builder-plan.md](../../docs/monorepo-builder-plan.md).

## License

MIT
