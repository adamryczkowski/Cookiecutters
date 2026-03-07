# Environment Managers Guide

This document describes the environment manager support in the cookiecutter templates.

## Overview

Environment managers handle the setup and activation of development environments for generated projects. The templates support three environment managers:

| Manager | Best For | Speed | Disk Usage |
|---------|----------|-------|------------|
| **Spack** | C++, HPC, mixed language projects | Slow (first run) | High |
| **mise** | Tool version management, Node.js, Rust | Fast | Low |
| **mamba** | Python environments, conda packages | Fast | Medium |

## Spack

[Spack](https://spack.io/) is a package manager for HPC that supports building packages from source with specific versions and configurations.

### When to Use Spack

- C++ projects requiring specific compiler versions (GCC, LLVM/Clang)
- Projects needing HPC libraries (MPI, BLAS, etc.)
- Mixed C++/Python projects with native extensions
- When you need reproducible builds from source

### Spack Configuration

Templates using Spack include a `spack.yaml` file:

```yaml
spack:
  specs:
    - python@3.12
    - gcc@14
    - cmake@3.28
  view: true
  concretizer:
    unify: true
    reuse: true
```

### Spack Files

| File | Purpose |
|------|---------|
| `spack.yaml` | Environment specification |
| `spack.lock` | Locked versions (generated) |
| `scripts/spack-ensure.sh` | Bootstrap script |
| `.spack-activate.sh` | Activation script (generated) |
| `.spack-env/` | Environment directory (generated) |

### Using Spack in Generated Projects

```bash
# Initial setup (installs Spack if needed, creates environment)
just setup

# Activate the environment in your shell
source .spack-activate.sh

# Upgrade Spack packages
just upgrade-spack-dependencies
```

### Spack Readiness Check

The ensure script checks for a "readiness binary" to determine if the environment is fully set up. This is configurable per template:

- Python templates: `python3`
- C++ templates: `gcc` or `clang++`
- Rust templates: `rustc`

## mise

[mise](https://mise.jdx.dev/) (formerly rtx) is a polyglot tool version manager that supports many languages and tools.

### When to Use mise

- Node.js projects (manages Node.js and pnpm versions)
- Rust projects (manages Rust toolchain)
- Projects needing multiple tool versions
- When you want fast, simple tool management

### mise Configuration

Templates using mise include a `mise.toml` file:

```toml
[tools]
node = "22"
pnpm = "9"

[env]
NODE_ENV = "development"
```

### mise Files

| File | Purpose |
|------|---------|
| `mise.toml` or `.mise.toml` | Tool version specification |
| `scripts/mise-ensure.sh` | Bootstrap script |
| `.mise-activate.sh` | Activation script (generated) |

### Using mise in Generated Projects

```bash
# Initial setup (installs mise if needed, installs tools)
just setup

# Activate mise in your shell
eval "$(mise activate bash)"

# Or source the generated activation script
source .mise-activate.sh
```

## mamba

[mamba](https://mamba.readthedocs.io/) is a fast, cross-platform package manager compatible with conda. [micromamba](https://mamba.readthedocs.io/en/latest/user_guide/micromamba.html) is a minimal, standalone version.

### When to Use mamba

- Python projects with complex dependencies
- Projects needing conda packages (scientific computing, ML)
- When you want isolated Python environments
- Cross-platform development

### mamba Configuration

Templates using mamba include an `environment.yml` file:

```yaml
name: my-project
channels:
  - conda-forge
dependencies:
  - python=3.12
  - pip
  - pip:
      - poetry
```

### mamba Files

| File | Purpose |
|------|---------|
| `environment.yml` | Environment specification |
| `scripts/mamba-ensure.sh` | Bootstrap script |
| `.mamba-activate.sh` | Activation script (generated) |
| `.venv/` | Environment directory (generated) |

### Using mamba in Generated Projects

```bash
# Initial setup (installs micromamba if needed, creates environment)
just setup

# Activate the environment
source .mamba-activate.sh

# Or use micromamba directly
micromamba activate ./.venv
```

## Homebrew

[Homebrew](https://brew.sh/) is a popular package manager for macOS and Linux.

### When to Use Homebrew

- macOS development environments
- Projects needing common development tools
- When you want simple formula-based package management
- Cross-platform projects targeting macOS and Linux

### Homebrew Configuration

Templates using Homebrew include a `Brewfile`:

```
# Brewfile
brew "python@3.12"
brew "node@22"
```

### Homebrew Files

| File | Purpose |
|------|---------|
| `Brewfile` | Package specification |
| `scripts/brew-ensure.sh` | Bootstrap script |

### Using Homebrew in Generated Projects

```bash
# Initial setup (installs Homebrew if needed, installs Brewfile deps)
just setup

# Or run directly
brew bundle install
```

## Choosing an Environment Manager

### Decision Matrix

| Requirement | Recommended Manager |
|-------------|---------------------|
| Python-only project | mamba or mise |
| C++ with modern compilers | Spack |
| Node.js/JavaScript | mise |
| Rust | mise |
| Mixed C++/Python | Spack |
| HPC/Scientific computing | Spack or mamba |
| Simple tool versioning | mise |
| Conda package ecosystem | mamba |
| macOS-native development | Homebrew |

### Template Defaults

| Template | Default Manager | Alternatives |
|----------|-----------------|--------------|
| `simple-python-1` | None (optional) | Spack, mamba, brew |
| `simple-cpp23` | Spack (required) | - |
| `simple-rust` | None (optional) | Spack, mise |
| `bash` | None | - |
| `mcp-server-python` | None (optional) | Spack, mamba, brew |
| `slidev-presentation` | mise (optional) | Spack |
| `flutter-cpp-ffi` | Spack + mise | - |
| `nanobind-cpp23-poetry` | Spack (required) | - |
| `streamlit-component` | None (optional) | Spack, mamba, mise, brew |

## Environment Manager API

The hook library provides a unified API for environment managers.

### EnvManager Base Class

All managers implement this interface:

```python
from abc import ABC, abstractmethod
from pathlib import Path

class EnvManager(ABC):
    name: str  # "spack", "mise", "mamba"

    @abstractmethod
    def is_available(self) -> bool:
        """Check if this manager is installed on the system."""

    @abstractmethod
    def is_environment_ready(self, project_dir: Path) -> bool:
        """Check if the project environment is fully set up."""

    @abstractmethod
    def get_config_files(self) -> list[str]:
        """Return list of config files used by this manager."""

    @abstractmethod
    def get_activation_script_content(self) -> str:
        """Return the content for the activation script."""

    @abstractmethod
    def get_ensure_script_content(self, **kwargs: str) -> str:
        """Return the content for the ensure script."""
```

### Using Managers in Hooks

```python
from pathlib import Path
from cookiecutter_hooks import SpackManager, MiseManager, MambaManager

project_dir = Path.cwd()

# Generate Spack ensure script
spack = SpackManager(readiness_check="python3")
spack.generate_ensure_script(project_dir)

# Generate mise ensure script
mise = MiseManager()
mise.generate_ensure_script(project_dir)

# Generate mamba ensure script
mamba = MambaManager(readiness_check="python3")
mamba.generate_ensure_script(project_dir)
```

## Justfile Integration

Environment managers integrate with justfiles through modules in `.justfile-modules/`:

### Spack Module (`spack-env.just`)

```just
# Ensure Spack environment is set up
ensure-spack:
    @./scripts/spack-ensure.sh

# Upgrade Spack dependencies
upgrade-spack-dependencies:
    spack -e . concretize --force --reuse
    spack -e . install
```

### mise Module (`mise-env.just`)

```just
# Ensure mise tools are installed
ensure-mise:
    @./scripts/mise-ensure.sh

# Upgrade mise tools
upgrade-mise-dependencies:
    mise upgrade
```

### mamba Module (`mamba-env.just`)

```just
# Ensure mamba environment is set up
ensure-mamba:
    @./scripts/mamba-ensure.sh

# Upgrade mamba dependencies
upgrade-mamba-dependencies:
    micromamba update -p .venv -f environment.yml -y
```

## Troubleshooting

### Spack Issues

**Problem**: Spack concretization is slow

**Solution**: Enable buildcache mirrors in `~/.spack/mirrors.yaml`:

```yaml
mirrors:
  spack-public:
    url: https://binaries.spack.io/releases/v0.22
    signed: true
```

**Problem**: Compiler not found

**Solution**: Run `spack compiler find` to detect system compilers.

### mise Issues

**Problem**: mise not found after installation

**Solution**: Add mise to your PATH:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

**Problem**: Tool installation fails

**Solution**: Trust the mise configuration:

```bash
mise trust
```

### mamba Issues

**Problem**: micromamba not found

**Solution**: Ensure `~/.local/bin` is in your PATH:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

**Problem**: Environment activation fails

**Solution**: Initialize micromamba for your shell:

```bash
micromamba shell init -s bash -p ~/.local/share/mamba
```

## Adding a New Environment Manager

To add support for a new environment manager:

1. **Create manager class** in `scripts/cookiecutter-hooks/cookiecutter_hooks/env_managers/`:

   ```python
   from cookiecutter_hooks.env_managers.base import EnvManager

   class NewManager(EnvManager):
       name = "new-manager"
       # Implement abstract methods...
   ```

2. **Export in `__init__.py`**:

   ```python
   from cookiecutter_hooks.env_managers.new_manager import NewManager
   __all__ = [..., "NewManager"]
   ```

3. **Create justfile module** in `scripts/justfile-modules/new-manager-env.just`

4. **Add tests** in `scripts/cookiecutter-hooks/tests/`

5. **Update documentation** in this file
