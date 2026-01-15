# Cookiecutter Hook Library Developer Guide

This document describes the shared hook library used by cookiecutter templates in this repository.

## Overview

The `cookiecutter-hooks` library (`scripts/cookiecutter-hooks/`) provides common utilities for post-generation hooks. It extracts duplicated code from individual template hooks into a single, tested library.

## Installation

The library is used during template development and testing:

```bash
cd scripts/cookiecutter-hooks
poetry install
```

## Architecture

```
scripts/cookiecutter-hooks/
├── pyproject.toml
├── README.md
└── cookiecutter_hooks/
    ├── __init__.py           # Public API exports
    ├── core.py               # Core utilities (run, is_monorepo_context, etc.)
    ├── git.py                # Git operations (git_init, ensure_executable_scripts)
    ├── logging.py            # PostGenLogger class
    ├── features.py           # FeatureManager for optional features
    ├── justfile_modules.py   # JustfileModuleManager for justfile modules
    ├── precommit.py          # PrecommitConfigManager for pre-commit configs
    └── env_managers/
        ├── __init__.py
        ├── base.py           # EnvManager abstract base class
        ├── spack.py          # SpackManager implementation
        ├── mise.py           # MiseManager implementation
        └── mamba.py          # MambaManager implementation
```

## Module Reference

### Core Module (`cookiecutter_hooks.core`)

Basic utilities used across all hooks.

#### `is_monorepo_context() -> bool`

Check if running in monorepo-builder context. Returns `True` when `MONOREPO_BUILDER=1` environment variable is set.

```python
from cookiecutter_hooks import is_monorepo_context

if is_monorepo_context():
    # Skip git init, the monorepo has its own git repository
    pass
```

#### `run(cmd: list[str], env: dict | None = None) -> tuple[int, str]`

Run a command and return (returncode, combined output).

```python
from cookiecutter_hooks import run

code, output = run(["git", "init", "-q"])
if code == 0:
    print("Git initialized successfully")
else:
    print(f"Git init failed: {output}")
```

#### `ensure_trailing_newlines(root: Path, files: list[str] | None = None) -> list[str]`

Ensure specified files have exactly one trailing newline. Returns list of messages describing modifications.

```python
from pathlib import Path
from cookiecutter_hooks import ensure_trailing_newlines

root = Path.cwd()
messages = ensure_trailing_newlines(root)
# Default files: justfile, spack.yaml, .pre-commit-config.yaml, Cargo.toml, pyproject.toml
```

### Git Module (`cookiecutter_hooks.git`)

Git-related operations.

#### `git_init(root: Path) -> tuple[bool, str]`

Initialize a git repository if none exists. Skips initialization in monorepo context.

```python
from pathlib import Path
from cookiecutter_hooks import git_init

root = Path.cwd()
success, message = git_init(root)
# message: "git init: OK" or "git init: SKIPPED (monorepo context)"
```

#### `ensure_executable_scripts(root: Path, patterns: list[str] | None = None) -> list[str]`

Make shell scripts executable. Default pattern: `["scripts/*.sh"]`.

```python
from pathlib import Path
from cookiecutter_hooks import ensure_executable_scripts

root = Path.cwd()
messages = ensure_executable_scripts(root, patterns=["scripts/*.sh", "bin/*"])
```

### Logging Module (`cookiecutter_hooks.logging`)

#### `PostGenLogger`

Logger for post-generation hook operations. Collects messages and writes them to `.cookiecutter_postgen.log`.

```python
from pathlib import Path
from cookiecutter_hooks import PostGenLogger

root = Path.cwd()
logger = PostGenLogger(root)

logger.log("Initialized project")
logger.log_all(["Step 1 complete", "Step 2 complete"])

logger.add_next_steps([
    "just setup      # install deps, install pre-commit hooks",
    "just test       # run tests with coverage",
    "just validate   # run pre-commit hooks on all files",
])

logger.write()  # Writes to .cookiecutter_postgen.log
```

### Features Module (`cookiecutter_hooks.features`)

#### `FeatureManager`

Manages optional features for generated projects.

```python
from pathlib import Path
from cookiecutter_hooks import FeatureManager

root = Path.cwd()
features = FeatureManager(root, {
    "spack": "{{ cookiecutter.use_spack }}",
    "mamba": "{{ cookiecutter.use_mamba }}",
})

# Check if a feature is enabled
if features.is_enabled("spack"):
    # Keep Spack files
    pass
else:
    # Remove Spack-related files
    messages = features.remove_files([
        "spack.yaml",
        "scripts/spack-ensure.sh",
    ])
    logger.log_all(messages)

# Remove files for disabled features in one call
messages = features.remove_feature_files(
    "mamba",
    files=["environment.yml", "scripts/mamba-ensure.sh"],
    dirs=["scripts"],  # Remove if empty after file removal
)
```

### Justfile Modules (`cookiecutter_hooks.justfile_modules`)

#### `JustfileModuleManager`

Manages copying justfile modules to generated projects.

```python
from pathlib import Path
from cookiecutter_hooks import JustfileModuleManager

root = Path.cwd()
manager = JustfileModuleManager(root)

# Copy modules to .justfile-modules/
messages = manager.copy_modules(["common", "prek-hooks", "python-poetry"])
logger.log_all(messages)

# Generate import statements
imports = manager.generate_imports(
    modules=["common", "prek-hooks", "python-poetry"],
    optional=["spack-env", "mamba-env"],
)
# Result:
# import '.justfile-modules/common.just'
# import '.justfile-modules/prek-hooks.just'
# import '.justfile-modules/python-poetry.just'
# import? '.justfile-modules/spack-env.just'
# import? '.justfile-modules/mamba-env.just'
```

#### `get_modules_for_template(template_type: str) -> tuple[list[str], list[str]]`

Get recommended modules for a template type. Returns (required_modules, optional_modules).

```python
from cookiecutter_hooks import get_modules_for_template

required, optional = get_modules_for_template("python")
# required: ["common", "prek-hooks", "python-poetry"]
# optional: ["spack-env", "mamba-env"]
```

### Pre-commit Module (`cookiecutter_hooks.precommit`)

#### `PrecommitConfigManager`

Manages pre-commit configuration by merging fragments.

```python
from pathlib import Path
from cookiecutter_hooks import PrecommitConfigManager

root = Path.cwd()
manager = PrecommitConfigManager(root)

# Load and merge fragments
messages = manager.load_fragments(["base", "python", "shell", "yaml"])
logger.log_all(messages)

# Add custom local hooks
manager.add_local_hooks([
    {
        "id": "my-custom-hook",
        "name": "My Custom Hook",
        "entry": "python scripts/my-hook.py",
        "language": "system",
        "types": ["python"],
    }
])

# Write the merged config
message = manager.write_config(fail_fast=False)
logger.log(message)
```

#### `get_fragments_for_template(template_type: str) -> list[str]`

Get recommended fragments for a template type.

```python
from cookiecutter_hooks import get_fragments_for_template

fragments = get_fragments_for_template("python")
# ["base", "shell", "yaml", "local-common", "python", "toml", "docs"]
```

### Environment Managers (`cookiecutter_hooks.env_managers`)

#### `EnvManager` (Abstract Base Class)

All environment managers implement this interface:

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

#### `SpackManager`

Spack environment manager for HPC and C++ projects.

```python
from pathlib import Path
from cookiecutter_hooks import SpackManager

manager = SpackManager(readiness_check="python3")

# Check if Spack is available
if manager.is_available():
    print("Spack is installed")

# Generate ensure script
project_dir = Path.cwd()
script_path = manager.generate_ensure_script(project_dir, readiness_check="gcc")

# Check if environment is ready
if manager.is_environment_ready(project_dir):
    print("Spack environment is set up")
```

#### `MiseManager`

mise environment manager for tool version management.

```python
from pathlib import Path
from cookiecutter_hooks import MiseManager

manager = MiseManager()

# Generate ensure script
project_dir = Path.cwd()
script_path = manager.generate_ensure_script(project_dir)
```

#### `MambaManager`

mamba/micromamba environment manager for Python projects.

```python
from pathlib import Path
from cookiecutter_hooks import MambaManager

manager = MambaManager(readiness_check="python3")

# Generate ensure script
project_dir = Path.cwd()
script_path = manager.generate_ensure_script(project_dir)
```

## Writing a Post-Generation Hook

Here's a complete example of a post-generation hook using the library:

```python
#!/usr/bin/env python3
"""Post-generation hook for my-template."""

from pathlib import Path

from cookiecutter_hooks import (
    FeatureManager,
    JustfileModuleManager,
    PostGenLogger,
    ensure_executable_scripts,
    ensure_trailing_newlines,
    git_init,
)

def main():
    root = Path.cwd()
    logger = PostGenLogger(root)

    # Initialize git repository
    success, message = git_init(root)
    logger.log(message)

    # Handle optional features
    features = FeatureManager(root, {
        "spack": "{{ cookiecutter.use_spack }}",
        "mamba": "{{ cookiecutter.use_mamba }}",
    })

    # Remove files for disabled features
    if not features.is_enabled("spack"):
        messages = features.remove_files([
            "spack.yaml",
            "scripts/spack-ensure.sh",
        ])
        logger.log_all(messages)

    if not features.is_enabled("mamba"):
        messages = features.remove_files([
            "environment.yml",
            "scripts/mamba-ensure.sh",
        ])
        logger.log_all(messages)

    # Copy justfile modules
    jf_manager = JustfileModuleManager(root)
    required_modules = ["common", "prek-hooks", "python-poetry"]
    optional_modules = []

    if features.is_enabled("spack"):
        optional_modules.append("spack-env")
    if features.is_enabled("mamba"):
        optional_modules.append("mamba-env")

    messages = jf_manager.copy_modules(required_modules + optional_modules)
    logger.log_all(messages)

    # Ensure trailing newlines
    messages = ensure_trailing_newlines(root)
    logger.log_all(messages)

    # Make scripts executable
    messages = ensure_executable_scripts(root)
    logger.log_all(messages)

    # Add next steps
    logger.add_next_steps([
        "just setup      # install deps, install pre-commit hooks",
        "just test       # run tests with coverage",
        "just validate   # run pre-commit hooks on all files",
    ])

    # Write log
    logger.write()


if __name__ == "__main__":
    main()
```

## Testing

Run the test suite:

```bash
cd scripts/cookiecutter-hooks
poetry run pytest
```

Run with coverage:

```bash
poetry run pytest --cov=cookiecutter_hooks --cov-report=term-missing
```

## Adding New Functionality

When adding new functionality to the hook library:

1. **Create or update the appropriate module** in `cookiecutter_hooks/`
2. **Export public API** in `cookiecutter_hooks/__init__.py`
3. **Add unit tests** in `tests/`
4. **Update this documentation** if adding new public APIs
5. **Update the README.md** in `scripts/cookiecutter-hooks/` with usage examples

## Best Practices

1. **Keep functions focused**: Each function should do one thing well
2. **Return messages**: Functions that modify files should return descriptive messages
3. **Handle errors gracefully**: Catch exceptions and return error messages rather than crashing
4. **Support monorepo context**: Check `is_monorepo_context()` for operations that should be skipped in monorepos
5. **Use type hints**: All public APIs should have complete type annotations
6. **Write tests**: Every public function should have unit tests
