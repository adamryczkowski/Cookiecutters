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

### Adding Subprojects to an Existing Monorepo

After creating a monorepo, you can add new subprojects at any time:

```bash
# From within the generated monorepo directory
just add-subproject

# Or specify the monorepo path explicitly
cd /path/to/my-monorepo
monorepo-builder add .

# Override template source location
monorepo-builder add . --templates-dir /path/to/templates
```

The add command will:

1. **Detect template source**: Automatically finds templates from:
   - The `template_source` stored in `.monorepo.yaml` (if available)
   - Fallback to `~/.local/share/Cookiecutters/templates`
2. **Show available templates**: Lists templates compatible with the monorepo
3. **Configure the new subproject**: Name, path, and template settings
4. **Handle dependencies**: Specify dependencies on existing subprojects
5. **Update root files**: Automatically updates justfile, pre-commit config, etc.

#### Template Source Configuration

When a monorepo is created, the template source is stored in `.monorepo.yaml`:

```yaml
# .monorepo.yaml
version: "1.1"
name: my-monorepo
template_source:
  type: "local"
  path: "/home/user/Cookiecutters/templates"
  # OR for remote:
  # type: "git"
  # url: "https://github.com/user/Cookiecutters.git"
  # checkout: "main"
```

If the template source is not available, you can:

1. **Clone to the standard location**:

   ```bash
   git clone https://github.com/user/Cookiecutters.git ~/.local/share/Cookiecutters
   ```

2. **Symlink an existing checkout**:

   ```bash
   ln -s /path/to/existing/Cookiecutters ~/.local/share/Cookiecutters
   ```

3. **Specify explicitly** with `--templates-dir`:

   ```bash
   monorepo-builder add . --templates-dir /path/to/templates
   ```

#### Handling New Environment Tools

When adding a subproject that requires new environment tools (e.g., adding a C++
project to a Python-only monorepo), the tool will:

1. **Detect new requirements**: Identify tools like Spack, mise, or mamba
2. **Warn about required actions**: List configuration files that need to be created
3. **Offer automatic configuration**: Optionally create minimal config files

Example output:

```text
⚠ New Environment Tools Required

The new subproject requires environment tools not currently configured:
  • spack

Required actions:
  1. Create root spack.yaml with Spack environment configuration
  2. Update justfile with Spack setup recipes

How would you like to proceed?
  ❯ Proceed and create configuration files automatically
    Proceed but I will configure manually
    Cancel and choose a different template
```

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

# Add a subproject to an existing monorepo
poetry run monorepo-builder add /path/to/monorepo

# Add with explicit templates directory
poetry run monorepo-builder add /path/to/monorepo --templates-dir /path/to/templates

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
  - `builder.py`: Main `MonorepoBuilder` class for create/add operations
  - `models.py`: Pydantic models including `TemplateSourceConfig`
  - `exceptions.py`: Custom exceptions like `TemplateSourceError`
- **`prompts/`**: Interactive prompt handlers
- **`templates/`**: Template discovery, generation, and source resolution
  - `discovery.py`: Discovers available templates from a directory
  - `generator.py`: Generates subprojects from templates
  - `source_detector.py`: Detects template source from metadata or fallback
  - `source_resolver.py`: Resolves sources (local/git) to local paths
  - `adapters.py`: Adapts generated templates for monorepo context
- **`config/`**: Configuration file processors (YAML, TOML, justfile)
- **`metadata/`**: `.monorepo.yaml` schema and handling
- **`graph/`**: Dependency graph and topological sort
- **`output/`**: Root file generation
- **`environment/`**: Environment tool detection and management
  - `detector.py`: Detects environment tools from subprojects
  - `config_generator.py`: Generates environment config files (spack.yaml, etc.)

For detailed architecture documentation, see
[docs/monorepo-builder-plan.md](../../docs/monorepo-builder-plan.md).

## License

MIT
