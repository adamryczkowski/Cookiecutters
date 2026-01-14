# Justfile Modules

This directory contains reusable justfile modules that can be imported into generated projects.

## Available Modules

| Module | Description |
|--------|-------------|
| `common.just` | Base utilities: pipx installation, common cleanup |
| `prek-hooks.just` | Pre-commit/prek hook management |
| `spack-env.just` | Spack environment management |
| `mise-env.just` | mise tool version management |
| `mamba-env.just` | mamba/micromamba environment management |
| `python-poetry.just` | Poetry-based Python project recipes |
| `cpp-cmake.just` | CMake/Conan C++ project recipes |
| `rust-cargo.just` | Cargo Rust project recipes |

## Usage

Generated projects import these modules using just's `import` statement:

```just
# Import shared modules
import '.justfile-modules/common.just'
import '.justfile-modules/prek-hooks.just'
import? '.justfile-modules/spack-env.just'  # Optional import

# Project-specific recipes...
setup: install-deps install-hooks
    @echo "Setup complete"
```

## Module Naming Conventions

- **Private recipes** (prefixed with `[private]`) are internal helpers
- **Public recipes** are meant to be called directly or composed
- Recipe names use suffixes to avoid conflicts when multiple modules are imported:
  - `-poetry` for Python/Poetry recipes
  - `-cpp` for C++ recipes
  - `-rust` for Rust recipes
  - `-prek` for prek-related recipes

## Adding New Modules

1. Create a new `.just` file in this directory
2. Follow the naming conventions above
3. Mark internal helpers as `[private]`
4. Update this README
5. Update the post-gen hooks to copy the module when needed

## Dependencies Between Modules

Some modules depend on recipes from other modules:

- `python-poetry.just` depends on `common.just` (for `install-pipx`)
- `rust-cargo.just` depends on `prek-hooks.just` (for `install-prek`)
- `cpp-cmake.just` depends on `common.just` (for `install-pipx`)

When using these modules, ensure all dependencies are imported.
