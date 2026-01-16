# Cookiecutter Framework Templates

A collection of high-quality Cookiecutter templates with consistent project setup, shared `just` actions, and integrated environment provisioning via **Spack** and **mise**.

## Overview

This repository provides opinionated, production-ready project scaffolds for multiple languages and frameworks. Each template includes:

- **Standardized `just` tasks** for setup, testing, validation, and packaging
- **Environment provisioning** via Spack (compilers, system packages) and mise (development tools)
- **Pre-commit hooks** via prek for code quality enforcement
- **Reproducible developer experience** across languages and platforms

### Key Features

- **Interactive version selection**: Choose Python, GCC, LLVM, Node.js, Rust versions during project creation
- **Spack integration**: Automatic installation and management of compilers and build tools
- **mise support**: Development tool version management (Node.js, pnpm, etc.)
- **Monorepo support**: Combine multiple templates into a unified monorepo (experimental)

## Available Templates

| Template | Category | Description |
|----------|----------|-------------|
| [`simple-python-1`](templates/simple-python-1) | Python | Simple Python library with Poetry, pytest, coverage, and pre-commit |
| [`complex-python-1`](templates/complex-python-1) | Python | Multi-package Python monorepo (library + application) |
| [`mcp-server-python`](templates/mcp-server-python) | Python | MCP server for AI agent integration with FastMCP |
| [`simple-cpp23`](templates/simple-cpp23) | C++ | Modern C++23 project with CMake, Conan, GoogleTest, and Spack |
| [`nanobind-cpp23-poetry`](templates/nanobind-cpp23-poetry) | Mixed | Python bindings for C++23 using nanobind + scikit-build-core |
| [`simple-rust`](templates/simple-rust) | Rust | Rust project with Cargo, rustfmt, clippy, and nextest |
| [`bash`](templates/bash) | Shell | Bash project with shellcheck, shfmt, and bats-core testing |
| [`asciidoc-framework`](templates/asciidoc-framework) | Documentation | AsciiDoc documentation with Asciidoctor, PlantUML, and diagrams |
| [`slidev-presentation`](templates/slidev-presentation) | Presentation | Slidev presentation-as-code with Node.js |
| [`flutter-cpp-ffi`](templates/flutter-cpp-ffi) | Mobile | Flutter application with C++ native code via FFI |
| [`streamlit-component`](templates/streamlit-component) | Mixed | Streamlit V2 custom component with React/TypeScript frontend |

## Prerequisites

Before using this repository, ensure you have the following tools installed:

- **just** — Command runner ([installation guide](https://github.com/casey/just#installation))
- **pipx** — Python application installer
- **git** — Version control

On Ubuntu 24.04:

```bash
sudo apt update && sudo apt install -y just pipx git
pipx ensurepath
```

## Installation

Clone the repository and run the setup command:

```bash
git clone https://github.com/your-username/Cookiecutters.git
cd Cookiecutters
just setup
```

The `just setup` command will:

1. **Install Spack** to `~/.local/share/spack` (if not already present)
2. **Install required tools** via pipx: `cookiecutter`, `prek`, `poetry`
3. **Install version-discovery** package for interactive tool version selection
4. **Install pre-commit hooks** via prek

### Spack Integration

Spack is used to provision compilers (GCC, LLVM/Clang), build tools (CMake, Ninja), and language runtimes (Python, Ruby, Node.js). During project creation, you'll be prompted to select versions, and Spack will install them automatically if needed.

To use Spack in your shell after setup:

```bash
source ~/.local/share/spack/share/spack/setup-env.sh
```

### mise Integration

For templates that use mise (e.g., `slidev-presentation`), mise manages development tool versions. Install mise following the [official guide](https://mise.jdx.dev/getting-started.html).

## Usage

### Listing Available Templates

```bash
just list-templates
```

Output:

```
templates/asciidoc-framework
templates/bash
templates/complex-python-1
templates/flutter-cpp-ffi
templates/mcp-server-python
templates/nanobind-cpp23-poetry
templates/simple-cpp23
templates/simple-python-1
templates/simple-rust
templates/slidev-presentation
```

### Creating a New Project

Use `apply-the-template` to create a new project from a template:

```bash
just apply-the-template TEMPLATE_NAME PROJECT_PATH
```

#### Example: Create a Python project

```bash
just apply-the-template simple-python-1 ~/projects/my-python-app
```

The command will:

1. Prompt for Python version selection (system, Spack-installed, or install via Spack)
2. Prompt for project metadata (name, description, author)
3. Generate the project at the specified path
4. Initialize a git repository
5. Optionally run `just setup` and `just validate` in the new project

#### Example: Create a C++23 project

```bash
just apply-the-template simple-cpp23 ~/projects/my-cpp-project
```

This will prompt for:

- GCC version (14+ required for C++23)
- LLVM/Clang version (18+ required for C++23)
- CMake version
- Ninja version

### Testing a Template

Validate a template end-to-end without creating a permanent project:

```bash
just test-the-template simple-python-1
```

This creates a temporary project with default values and runs:

1. `just setup` — Install dependencies and hooks
2. `just test` — Run unit tests
3. `just validate` — Run all pre-commit hooks
4. Cleanup — Remove temporary directory

### Standard Project Actions

All generated projects include a `justfile` with standardized actions:

| Action | Description |
|--------|-------------|
| `just setup` | Install dependencies and pre-commit hooks |
| `just test` | Run unit tests with coverage |
| `just validate` | Run all pre-commit hooks (format + lint) |
| `just format` | Run formatting hooks only |
| `just package` | Build distributable package |
| `just test-package` | Build and verify package installation |
| `just clean` | Remove build artifacts and caches |
| `just upgrade-dependencies` | Upgrade all dependency categories |

**C++ projects** have additional actions:

| Action | Description |
|--------|-------------|
| `just build [compiler] [build_type]` | Build with gcc/llvm, debug/release |
| `just build-matrix` | Build all four configurations |
| `just coverage-report` | Generate HTML coverage report |
| `just asan-ubsan` | Run AddressSanitizer + UBSan |
| `just valgrind` | Run tests under Valgrind |

## Monorepo Features (Experimental)

> **⚠️ Experimental**: Monorepo features are new and under active development. APIs and behavior may change.

The monorepo builder allows combining multiple templates into a single repository with shared configuration.

### Creating a Monorepo

```bash
just create-monorepo
```

The interactive wizard guides you through:

1. **Monorepo configuration**: Name, location, environment settings
2. **Template selection**: Choose templates for subprojects
3. **Subproject configuration**: Configure each subproject
4. **Dependencies**: Specify inter-project dependencies

### Listing Monorepo-Compatible Templates

```bash
just list-monorepo-templates

# Show verbose details
just list-monorepo-templates -V

# Filter by category
just list-monorepo-templates --category python
```

### Adding Subprojects to an Existing Monorepo

From within a generated monorepo:

```bash
# Interactive subproject addition
monorepo-builder add .

# Specify templates directory explicitly
monorepo-builder add . --templates-dir /path/to/templates
```

### Monorepo Structure

Generated monorepos have this structure:

```
my-monorepo/
├── .monorepo.yaml          # Monorepo metadata
├── justfile                # Root justfile with module declarations
├── .pre-commit-config.yaml # Shared pre-commit config
├── .gitignore
├── .editorconfig
├── README.md
├── spack.yaml              # Spack environment (if enabled)
├── mise.toml               # mise configuration (if enabled)
├── scripts/
│   └── common.just         # Shared justfile recipes
├── lib-core/               # Subproject 1
│   ├── justfile
│   └── ...
├── app-main/               # Subproject 2
│   ├── justfile
│   └── ...
└── docs/                   # Subproject 3
    ├── justfile
    └── ...
```

### Monorepo Commands

| Command | Description |
|---------|-------------|
| `just setup` | Setup all subprojects |
| `just test` | Test all subprojects (respects dependencies) |
| `just validate` | Validate entire monorepo |
| `just <subproject>::setup` | Setup specific subproject |
| `just <subproject>::test` | Test specific subproject |

## Documentation

Detailed documentation is available in the [`docs/`](docs/) directory:

| Document | Description |
|----------|-------------|
| [Hook Library Guide](docs/hook-library.md) | Developer guide for the shared cookiecutter hook library |
| [Environment Managers](docs/environment-managers.md) | Guide for Spack, mise, and mamba environment management |
| [Optional Features](docs/optional-features.md) | User guide for optional feature configuration |

### Internal Documentation

Additional planning and research documents:

- [Template Cleaning Plan](docs/30-cleaning-research-plan.md) — Architecture refactoring plan
- [Monorepo Builder Plan](docs/monorepo-builder-plan.md) — Monorepo feature design
- [Prek Migration](docs/prek-migration-plan.md) — Pre-commit to prek migration

## Project Structure

```
Cookiecutters/
├── justfile                    # Root orchestration commands
├── README.md                   # This file
├── .gitignore
├── docs/                       # Documentation
│   ├── hook-library.md         # Hook library developer guide
│   ├── environment-managers.md # Environment manager guide
│   └── optional-features.md    # Optional features guide
├── templates/                  # Cookiecutter templates
│   ├── simple-python-1/
│   ├── simple-cpp23/
│   ├── complex-python-1/
│   ├── mcp-server-python/
│   ├── nanobind-cpp23-poetry/
│   ├── simple-rust/
│   ├── bash/
│   ├── asciidoc-framework/
│   ├── slidev-presentation/
│   └── flutter-cpp-ffi/
├── scripts/
│   ├── cookiecutter-hooks/     # Shared hook library
│   │   ├── cookiecutter_hooks/ # Python package
│   │   ├── tests/              # Unit tests
│   │   └── pyproject.toml
│   ├── justfile-modules/       # Reusable justfile modules
│   ├── precommit-fragments/    # Pre-commit config fragments
│   └── monorepo-builder/       # Monorepo builder tool
│       ├── monorepo_builder/   # Python package
│       ├── pyproject.toml
│       └── README.md
└── version-discovery/          # Spack version discovery tool
    ├── spack_version_discovery/
    ├── pyproject.toml
    └── README.md
```

### Key Components

- **[`justfile`](justfile)**: Root command runner with template management actions
- **[`templates/`](templates/)**: Cookiecutter template directories
- **[`scripts/monorepo-builder/`](scripts/monorepo-builder/)**: Tool for creating monorepos from multiple templates
- **[`version-discovery/`](version-discovery/)**: Spack-based version discovery for interactive tool selection

## Template Constraints

All templates follow these conventions:

### Required `just` Actions

Every template must expose these actions in its generated `justfile`:

- `setup` — Install dependencies and configure environment
- `test` — Run unit tests
- `validate` — Run all pre-commit hooks

### Optional Actions

- `package` — Build distributable package (if present, `test-package` is also required)
- `test-package` — Verify package installation and basic functionality
- `format` — Run formatting hooks only
- `clean` — Remove build artifacts

### Private Variables

Template variables prefixed with `_` are private and not prompted during generation:

- `_python_version` — Python version (selected interactively)
- `_gcc_version` — GCC version for C++ templates
- `_llvm_version` — LLVM/Clang version for C++ templates
- `_use_spack` — Whether to use Spack for environment management

### Environment Configuration

Generated projects may include:

- `.project-config` — Machine-specific settings (gitignored)
- `spack.yaml` — Spack environment specification
- `mise.toml` — mise tool versions
- `.spack-activate.sh` — Generated Spack activation script

## Spack Management

### Upgrading Spack

```bash
just upgrade-spack
```

### Cleaning Spack Cache

```bash
just spack-cleanup
```

### Removing Spack Completely

```bash
just spack-purge
```

## Development

### Validating the Repository

```bash
just validate
```

### Formatting Code

```bash
just format
```

### Updating Pre-commit Hooks

```bash
just update-prek
```

## Troubleshooting

### Python ctypes Error During Setup

If you see an error about Python's ctypes module being broken:

```bash
sudo apt install --reinstall python3 python3-minimal libpython3-stdlib
```

### Spack Environment Active Warning

If warned about an active Spack environment during template generation:

```bash
despacktivate  # or: spack env deactivate
```

### Poetry Keyring Issues

Poetry keyring is disabled by default in generated projects. If you encounter keyring issues:

```bash
export POETRY_KEYRING_ENABLED=false
```

## References

- [Just Manual](https://just.systems/man/en/)
- [Cookiecutter Documentation](https://cookiecutter.readthedocs.io/en/stable/)
- [Spack Documentation](https://spack.readthedocs.io/)
- [mise Documentation](https://mise.jdx.dev/)
- [prek (pre-commit wrapper)](https://github.com/pre-commit/pre-commit)

## License

See individual template licenses or headers inside generated projects.
