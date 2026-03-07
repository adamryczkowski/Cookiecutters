# Optional Features Guide

This document describes the optional features system in the cookiecutter templates.

## Overview

Templates support optional features that allow users to customize generated projects. Features can be enabled or disabled during project creation, and the post-generation hook removes files associated with disabled features.

## Available Features

### Environment Managers

| Feature | Description | Templates |
|---------|-------------|-----------|
| `spack` | Spack environment management | Python, Rust, C++, AsciiDoc |
| `mise` | mise tool version management | Rust, Slidev, Flutter |
| `mamba` | mamba/micromamba environment | Python |
| `brew` | Homebrew package management | Python, Streamlit |

### Development Tools

| Feature | Description | Templates |
|---------|-------------|-----------|
| `pre_commit` | Pre-commit hooks via prek | All templates |
| `coverage` | Test coverage support | Python, C++, Rust |

## Using Features

### During Project Creation

When creating a project with cookiecutter, you'll be prompted for feature options:

```bash
$ cookiecutter templates/simple-python-1

project_name [My Project]: my-app
use_spack [n]: y
use_mamba [n]: n
```

### Feature Values

Features accept various boolean representations:

| True Values | False Values |
|-------------|--------------|
| `y`, `yes`, `true`, `1` | `n`, `no`, `false`, `0` |

### Default Values

Most features default to disabled (`n`) to generate minimal projects. This follows the principle of "opt-in to complexity."

Exceptions:

- `pre_commit`: Enabled by default (code quality is important)
- `coverage`: Enabled by default for testable projects

## Feature Configuration in Templates

### cookiecutter.json

Features are defined in the template's `cookiecutter.json`:

```json
{
  "project_name": "My Project",
  "_project_slug": "{{ cookiecutter.project_name | lower | replace(' ', '-') }}",
  "use_spack": ["n", "y"],
  "use_mamba": ["n", "y"],
  "use_mise": ["n", "y"]
}
```

The first value in the list is the default.

### Post-Generation Hook

The hook uses `FeatureManager` to handle features:

```python
from pathlib import Path
from cookiecutter_hooks import FeatureManager, PostGenLogger

root = Path.cwd()
logger = PostGenLogger(root)

# Initialize with cookiecutter variables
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

# Or use the convenience method
messages = features.remove_feature_files(
    "mamba",
    files=["environment.yml", "scripts/mamba-ensure.sh"],
    dirs=["scripts"],  # Remove if empty
)
logger.log_all(messages)
```

## Feature Matrix by Template

### Python Templates

| Template | Spack | mamba | mise | brew | pre_commit | coverage |
|----------|-------|-------|------|------|------------|----------|
| `simple-python-1` | opt | opt | - | opt | ✓ | ✓ |
| `mcp-server-python` | opt | opt | - | opt | ✓ | ✓ |
| `complex-python-1` | opt | opt | - | - | ✓ | ✓ |

### C++ Templates

| Template | Spack | mamba | mise | brew | pre_commit | coverage |
|----------|-------|-------|------|------|------------|----------|
| `simple-cpp23` | req | - | - | - | ✓ | ✓ |
| `nanobind-cpp23-poetry` | req | - | - | - | ✓ | ✓ |

### Other Templates

| Template | Spack | mamba | mise | brew | pre_commit | coverage |
|----------|-------|-------|------|------|------------|----------|
| `simple-rust` | opt | - | opt | - | ✓ | ✓ |
| `bash` | - | - | - | - | ✓ | - |
| `slidev-presentation` | opt | - | opt | - | ✓ | - |
| `asciidoc-framework` | opt | - | - | - | ✓ | - |
| `flutter-cpp-ffi` | req | - | req | - | ✓ | - |
| `streamlit-component` | opt | opt | opt | opt | ✓ | - |

Legend: `req` = required, `opt` = optional, `-` = not applicable, `✓` = always enabled

## Files Removed by Feature

### Spack Feature

When `use_spack=n`:

- `spack.yaml`
- `spack.lock` (if present)
- `scripts/spack-ensure.sh`
- `.spack-activate.sh` (if present)

### mamba Feature

When `use_mamba=n`:

- `environment.yml`
- `scripts/mamba-ensure.sh`
- `.mamba-activate.sh` (if present)

### mise Feature

When `use_mise=n`:

- `mise.toml` or `.mise.toml`
- `scripts/mise-ensure.sh`
- `.mise-activate.sh` (if present)

### brew Feature

When `use_brew=n`:

- `Brewfile`
- `scripts/brew-ensure.sh`

## Implementing Features in New Templates

### Step 1: Define Features in cookiecutter.json

```json
{
  "project_name": "My Project",
  "use_spack": ["n", "y"],
  "use_mamba": ["n", "y"],
  "_features": {
    "spack": {"default": false, "description": "Use Spack for environment management"},
    "mamba": {"default": false, "description": "Use mamba for Python environment"}
  }
}
```

### Step 2: Include Feature-Specific Files

Create all files that might be needed, regardless of feature settings:

```
my-template/
├── {{cookiecutter.project_slug}}/
│   ├── spack.yaml              # Spack feature
│   ├── environment.yml         # mamba feature
│   ├── scripts/
│   │   ├── spack-ensure.sh     # Spack feature
│   │   └── mamba-ensure.sh     # mamba feature
│   └── ...
└── hooks/
    └── post_gen_project.py
```

### Step 3: Handle Features in Post-Gen Hook

```python
#!/usr/bin/env python3
"""Post-generation hook."""

from pathlib import Path
from cookiecutter_hooks import FeatureManager, PostGenLogger

def main():
    root = Path.cwd()
    logger = PostGenLogger(root)

    features = FeatureManager(root, {
        "spack": "{{ cookiecutter.use_spack }}",
        "mamba": "{{ cookiecutter.use_mamba }}",
    })

    # Remove Spack files if not using Spack
    messages = features.remove_feature_files(
        "spack",
        files=["spack.yaml", "scripts/spack-ensure.sh"],
    )
    logger.log_all(messages)

    # Remove mamba files if not using mamba
    messages = features.remove_feature_files(
        "mamba",
        files=["environment.yml", "scripts/mamba-ensure.sh"],
    )
    logger.log_all(messages)

    # Clean up empty directories
    messages = features.remove_empty_dirs(["scripts"])
    logger.log_all(messages)

    logger.write()

if __name__ == "__main__":
    main()
```

### Step 4: Update Justfile for Optional Imports

Use optional imports for feature-specific modules:

```just
# Required imports
import '.justfile-modules/common.just'
import '.justfile-modules/prek-hooks.just'
import '.justfile-modules/python-poetry.just'

# Optional imports (won't fail if file doesn't exist)
import? '.justfile-modules/spack-env.just'
import? '.justfile-modules/mamba-env.just'
```

## FeatureManager API Reference

### Constructor

```python
FeatureManager(root: Path, features: dict[str, Any] | None = None)
```

- `root`: Root directory of the generated project
- `features`: Dictionary mapping feature names to their enabled status

### Methods

#### `is_enabled(feature_name: str) -> bool`

Check if a feature is enabled.

```python
if features.is_enabled("spack"):
    # Feature is enabled
    pass
```

#### `set_feature(feature_name: str, enabled: Any) -> None`

Set the enabled status of a feature.

```python
features.set_feature("spack", True)
```

#### `remove_files(files: list[str]) -> list[str]`

Remove specified files. Returns list of messages.

```python
messages = features.remove_files(["spack.yaml", "scripts/spack-ensure.sh"])
```

#### `remove_empty_dirs(dirs: list[str]) -> list[str]`

Remove directories only if they are empty.

```python
messages = features.remove_empty_dirs(["scripts"])
```

#### `remove_feature_files(feature_name: str, files: list[str], dirs: list[str] | None = None) -> list[str]`

Remove files associated with a disabled feature. If the feature is enabled, no files are removed.

```python
messages = features.remove_feature_files(
    "spack",
    files=["spack.yaml", "scripts/spack-ensure.sh"],
    dirs=["scripts"],
)
```

### Properties

- `root`: Project root directory
- `removed_files`: List of files that were removed
- `removed_dirs`: List of directories that were removed
- `errors`: List of errors encountered

## Best Practices

1. **Default to minimal**: Features should default to disabled unless essential
2. **Document features**: Include feature descriptions in cookiecutter.json
3. **Clean removal**: Remove all files associated with a disabled feature
4. **Handle dependencies**: If feature A depends on feature B, check both
5. **Log operations**: Use PostGenLogger to record what was removed
6. **Test both states**: Test project generation with features enabled and disabled
