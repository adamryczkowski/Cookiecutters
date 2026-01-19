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

### Interactive Mode

#### Creating a Monorepo

```bash
# Interactive mode (recommended for first-time users)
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

#### Adding Subprojects to an Existing Monorepo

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

### Non-Interactive Mode

For automation, CI/CD pipelines, or scripted monorepo creation, use the
non-interactive commands.

#### Initialize an Empty Monorepo

Create an empty monorepo structure without any subprojects:

```bash
# Basic initialization
monorepo-builder init ./my-monorepo

# With custom options
monorepo-builder init ./my-monorepo \
    --name "My Project" \
    --python-version 3.12 \
    --use-spack \
    --use-mise
```

**Options:**

| Option             | Description                       | Default     |
| ------------------ | --------------------------------- | ----------- |
| `--name, -n`       | Monorepo name                     | Dir name    |
| `--python-version` | Python version to use             | 3.12        |
| `--use-spack`      | Enable Spack for env management   | false       |
| `--use-mise`       | Enable mise for env management    | true        |
| `--templates-dir`  | Path to templates directory       | Auto-detect |
| `--force, -f`      | Overwrite if directory exists     | false       |

#### Add a Subproject Non-Interactively

Add a subproject using command-line arguments:

```bash
# Basic usage
monorepo-builder add-project ./my-monorepo \
    --template simple-python-1 \
    --name my-lib

# With custom path and arguments
monorepo-builder add-project ./my-monorepo \
    --template simple-python-1 \
    --name my-lib \
    --path libs/my-lib \
    --arg project_description="My library" \
    --arg author_name="Your Name"

# With dependencies
monorepo-builder add-project ./my-monorepo \
    --template simple-python-1 \
    --name my-app \
    --depends-on my-lib \
    --depends-on core-lib

# Using a configuration file
monorepo-builder add-project ./my-monorepo --config subproject.toml
```

**Options:**

| Option              | Description                                    |
| ------------------- | ---------------------------------------------- |
| `--template, -T`    | Template name (required unless --config)       |
| `--name, -n`        | Subproject name (required unless --config)     |
| `--path, -p`        | Subproject path (defaults to name)             |
| `--arg`             | Template argument in KEY=VALUE format          |
| `--tool-version`    | Tool version in TOOL=VERSION format            |
| `--tool-source`     | Tool source in TOOL=SOURCE format              |
| `--config, -c`      | TOML configuration file                        |
| `--run-update-prek` | Run 'just update-prek' after generation        |
| `--run-validate`    | Run 'just validate' after generation           |
| `--no-hooks`        | Skip cookiecutter hooks                        |
| `--depends-on`      | Dependency on another subproject (repeatable)  |
| `--templates-dir`   | Path to templates directory                    |

#### Build a Complete Monorepo from Configuration

Create an entire monorepo with all subprojects from a TOML configuration file:

```bash
# Build from configuration file
monorepo-builder build monorepo.toml

# With custom output directory
monorepo-builder build monorepo.toml --output /tmp/my-monorepo

# Preview what would be created (dry run)
monorepo-builder build monorepo.toml --dry-run

# Force overwrite existing directory
monorepo-builder build monorepo.toml --force
```

**Options:**

| Option              | Description                              | Default     |
| ------------------- | ---------------------------------------- | ----------- |
| `--output, -o`      | Output directory (overrides config)      | From config |
| `--templates-dir`   | Templates directory (overrides config)   | From config |
| `--force, -f`       | Overwrite existing directory             | false       |
| `--dry-run`         | Show what would be created               | false       |

### Template and Tool Discovery

#### List Available Templates

```bash
# List all templates
monorepo-builder list-templates

# Show excluded templates too
monorepo-builder list-templates --show-excluded

# Filter by category
monorepo-builder list-templates --category python

# Verbose output with variable details
monorepo-builder list-templates --verbose
```

#### List Required Tools for a Template

```bash
# Show tools required by a template
monorepo-builder list-tools simple-python-1

# JSON output for scripting
monorepo-builder list-tools simple-python-1 --format json
```

#### List Available Versions for a Tool

```bash
# Show available Python versions
monorepo-builder list-versions python

# Filter by constraint
monorepo-builder list-versions python --constraint ">=3.12"

# Show only installed versions
monorepo-builder list-versions gcc --installed-only

# Filter by source
monorepo-builder list-versions python --source spack_installed

# JSON output
monorepo-builder list-versions python --format json
```

#### List Template Arguments

```bash
# Show configurable arguments for a template
monorepo-builder list-args simple-python-1

# Include private variables
monorepo-builder list-args simple-python-1 --include-private

# JSON output
monorepo-builder list-args simple-python-1 --format json
```

## Configuration Files

### Monorepo Configuration (`monorepo.toml`)

For use with `monorepo-builder build`:

```toml
[monorepo]
name = "my-awesome-project"
output_directory = "./my-awesome-project"
# templates_directory = "~/.local/share/Cookiecutters/templates"  # Optional

[environment]
python_version = "3.12"
use_spack = false
use_mise = true

[[subproject]]
template = "simple-python-1"
name = "core-lib"
path = "libs/core"

[subproject.cookiecutter]
project_description = "Core library with shared utilities"
author_name = "Your Name"
author_email = "you@example.com"

[subproject.tools]
python = "3.12"

[subproject.post_generation]
run_update_prek = true
run_validate = false

[[subproject]]
template = "simple-python-1"
name = "api-service"
path = "services/api"
dependencies = ["core-lib"]

[subproject.cookiecutter]
project_description = "REST API service"
author_name = "Your Name"
author_email = "you@example.com"
```

### Subproject Configuration (`subproject.toml`)

For use with `monorepo-builder add-project --config`:

```toml
[subproject]
template = "simple-python-1"
name = "my-library"
path = "libs/my-library"  # Optional, defaults to name
dependencies = []  # Optional

[cookiecutter]
project_description = "A utility library"
author_name = "Your Name"
author_email = "you@example.com"

[tools]
# Simple version string:
python = "3.12"

# Or with source preference:
# gcc = { version = "14", source = "spack_installed" }

[post_generation]
run_update_prek = true
run_validate = false
```

### Tool Version Specification

Tools can be specified in two ways:

```toml
[subproject.tools]
# Simple version string
python = "3.12"

# With source preference
gcc = { version = "14", source = "spack_installed" }
```

Available sources:

- `system_path`: Use version found in PATH
- `spack_installed`: Use version installed via Spack
- `mise`: Use version managed by mise

### Example Configuration Files

See the `examples/` directory for complete configuration examples:

- `examples/monorepo.toml` - Basic Python monorepo
- `examples/monorepo-with-cpp.toml` - Mixed Python/C++ monorepo
- `examples/subproject.toml` - Single subproject configuration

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

## Template Source Configuration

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

### Handling New Environment Tools

When adding a subproject that requires new environment tools (e.g., adding a C++
project to a Python-only monorepo), the tool will:

1. **Detect new requirements**: Identify tools like Spack, mise, or mamba
2. **Warn about required actions**: List configuration files that need to be created
3. **Offer automatic configuration**: Optionally create minimal config files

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

## Command Reference

| Command          | Description                         | Mode        |
| ---------------- | ----------------------------------- | ----------- |
| `create`         | Create a new monorepo               | Interactive |
| `add`            | Add subproject to monorepo          | Interactive |
| `init`           | Initialize empty monorepo           | Non-inter.  |
| `add-project`    | Add subproject non-interactively    | Non-inter.  |
| `build`          | Build monorepo from config          | Non-inter.  |
| `list-templates` | List available templates            | Query       |
| `list-tools`     | List tools for a template           | Query       |
| `list-versions`  | List versions for a tool            | Query       |
| `list-args`      | List template arguments             | Query       |
| `info`           | Display monorepo information        | Query       |
| `remove`         | Remove a subproject                 | Interactive |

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
- **`noninteractive/`**: Non-interactive mode support
  - `commands.py`: Command implementations for init, add-project, build
  - `config_parser.py`: TOML configuration parsing
  - `config_models.py`: Pydantic models for configuration files
- **`tools/`**: Tool discovery integration
  - `discovery.py`: Integration with spack-version-discovery
  - `requirements.py`: Template requirements extraction

For detailed architecture documentation, see
[docs/monorepo-builder-plan.md](../../docs/monorepo-builder-plan.md).

## License

MIT
