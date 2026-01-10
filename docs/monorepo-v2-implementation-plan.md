# Monorepo V2 Implementation Plan

## Overview

This document provides a comprehensive plan for implementing the new monorepo functionality as specified in the requirements. The key changes from the existing monorepo-builder are:

1. **`create-monorepo`** - Creates an empty monorepo shell (no subprojects at creation time)
2. **`add-project`** - Adds subprojects to an existing monorepo using Cookiecutter templates

**Plan Date:** January 10, 2025

---

## Design Principles

The following design principles MUST be followed throughout the implementation:

### Output Location

- **Default monorepo location:** `<Cookiecutter-root>/../<monorepo-name>` (NOT inside monorepo-builder)
- Monorepos are created as siblings to the Cookiecutters repository, not inside it

### Python Version Compatibility

- The monorepo-builder tool MUST be compatible with **Python >= 3.12**
- Pure monorepos should not depend on any specific language version
- When instrumentation depends on Python (as in this tool), it must not impose constraints on the Python version used by subprojects
- **Do NOT ask users about Python version** during monorepo creation

### Sane Defaults from Git Configuration

- Project configuration prompts MUST use the same sane defaults as standalone project instantiation
- User's name and email MUST be read from git configuration (`git config user.name`, `git config user.email`)
- Minimize prompts by inferring values from existing configuration

### Dependency Cycle Prevention

- When prompting for inter-project dependencies, **do NOT offer dependencies that would introduce cycles**
- The dependency dialog must filter out projects that would create circular dependencies
- Implement cycle detection before presenting dependency choices

### Git Repository Initialization

- **Subprojects MUST NOT initialize their own git repository**
- The whole point of a monorepo is to have a single git repository for all projects
- Template post-generation hooks must be modified to skip `git init` when running in monorepo context
- Only the monorepo root should have a `.git` directory

### Tool Configuration Inference

- **Do NOT ask about mise/Spack or other tooling** during add-project
- These configurations MUST be inferred from the template configuration
- The decision on whether to use Spack/Mise is made dynamically by the user when they instantiate the template
- Template metadata should indicate what tooling options are available, but the choice is made at generation time

---

## Table of Contents

0. [Design Principles](#design-principles)
1. [Template Compatibility Standard](#1-template-compatibility-standard)
   - 1.1 [Required Justfile Actions](#11-required-justfile-actions)
   - 1.2 [Required Prek Integration](#12-required-prek-integration)
   - 1.3 [Required Template Metadata File](#13-required-template-metadata-file)
   - 1.4 [Required Scripts Structure](#14-required-scripts-structure)
   - 1.5 [Justfile Module Compatibility](#15-justfile-module-compatibility)
   - 1.6 [Justfile Hierarchy Design](#16-justfile-hierarchy-design)
   - 1.7 [Unified Build and Distribution Directories](#17-unified-build-and-distribution-directories)
2. [Repository Structure Changes](#2-repository-structure-changes)
3. [Project Discovery Mechanism](#3-project-discovery-mechanism)
4. [Inter-Project Dependency API](#4-inter-project-dependency-api)
   - 4.2.1 [C++ (CMake) Dependencies](#c-cmake-dependencies) - Build directory strategy and FetchContent patterns
5. [Implementation of Actions](#5-implementation-of-actions)
6. [Monorepo-Builder Tool Modifications](#6-monorepo-builder-tool-modifications)
7. [Implementation Milestones](#7-implementation-milestones)
8. [End-to-End Test Scenarios](#8-end-to-end-test-scenarios)
   - 8.1 [E2E Test 1: Python-Only Monorepo](#81-e2e-test-1-python-only-monorepo)
   - 8.2 [E2E Test 2: Mixed Language Monorepo](#82-e2e-test-2-mixed-language-monorepo-python--c)
   - 8.3 [E2E Test 3: Nested Project Structure](#83-e2e-test-3-nested-project-structure)
   - 8.4 [E2E Test Implementation](#84-e2e-test-implementation)

---

## 1. Template Compatibility Standard

Each template in the Cookiecutter repository must meet the following standards to be compatible with the monorepo functionality.

### 1.1 Required Justfile Actions

Every template MUST provide these justfile actions with consistent semantics:

| Action | Description | Required |
|--------|-------------|----------|
| `setup` | Install all dependencies and configure the development environment | ✓ |
| `test` | Run the project's test suite | ✓ |
| `format` | Run formatting hooks (fixers that modify files) | ✓ |
| `validate` | Run all prek hooks on all files (includes format) | ✓ |
| `upgrade-dependencies` | Upgrade all project dependencies | ✓ |
| `upgrade-prek-dependencies` | Upgrade prek hooks to latest versions | ✓ |
| `clean` | Clean build artifacts and temporary files | ✓ |

**Optional but recommended:**
| Action | Description |
|--------|-------------|
| `build` | Build the project (if applicable) |
| `package` | Create distributable package |
| `typecheck` | Run static type checking |

### 1.2 Required Prek Integration

Every template MUST:
- Include a `.pre-commit-config.yaml` file
- Use `prek` (not `pre-commit`) for hook management
- Support `orphan: true` mode for monorepo integration
- Include these language-agnostic hooks at minimum:
  - `end-of-file-fixer`
  - `trailing-whitespace`
  - `check-yaml`
  - `check-toml`
  - `check-json`
  - `check-added-large-files`
  - `check-merge-conflict`

### 1.3 Required Template Metadata File

Each template MUST include a `template-meta.toml` file in the template root (alongside `cookiecutter.json`). This file contains **only essential metadata** that cannot be reliably inferred from other sources.

```toml
# template-meta.toml - Minimal required metadata

[template]
# Whether this template is itself a monorepo template (should be excluded from add-project)
# Used during: Template selection in add-project to filter out monorepo templates
is_monorepo_template = false

# How to add inter-project path dependencies
# Used during: Adding dependencies between subprojects after generation
# Values: "poetry" | "cmake" | "npm" | "cargo" | "none"
# If "none", the template doesn't support inter-project dependencies
dependency_format = "poetry"
```

**Why only these two fields?**

| Field | When Used | Why Not Inferred |
|-------|-----------|------------------|
| `is_monorepo_template` | Template selection in `add-project` | No reliable way to detect if a template generates a monorepo structure |
| `dependency_format` | Adding path dependencies after generation | While we could check for `pyproject.toml` vs `CMakeLists.txt`, some templates have both (e.g., `nanobind-cpp23-poetry`) |

**Fields intentionally NOT included:**

| Removed Field | Reason |
|---------------|--------|
| `name` | Already known from directory name |
| `version` | Not used during subproject creation |
| `description` | Can be added to `cookiecutter.json` as `_description` if needed |
| `category` | Already inferred by existing `TemplateDiscovery` from file patterns |
| `monorepo_compatible` | All templates should be compatible; incompatibility is a bug |
| `languages`, `tools` | Informational only, not used in any workflow |
| `actions`, `custom_actions` | We assume standard actions exist; validation is separate |
| `supports_path_dependencies` | Implied by `dependency_format != "none"` |

### 1.4 Required Scripts Structure

Templates MUST organize scripts in a `scripts/` folder with:
- All shell scripts must be POSIX-compatible or explicitly require bash
- Scripts should be self-contained and not depend on being run from a specific directory
- Scripts should support being called from the monorepo root via justfile modules

### 1.5 Justfile Module Compatibility

Templates MUST ensure their justfiles work correctly as just modules:
- Use relative paths for all file operations
- Avoid hardcoded absolute paths
- Support the `just <module>::<action>` calling convention
- Private recipes should be marked with `[private]`

### 1.6 Justfile Hierarchy Design

The justfile system uses a hierarchical structure to share common recipes while maintaining flexibility for both standalone and monorepo contexts.

#### 1.6.1 Key Justfile Concepts

Based on the [Just Programmer's Manual](https://just.systems/man/en/):

| Feature | Syntax | Behavior |
|---------|--------|----------|
| **Import** | `import 'path.just'` | Merges recipes into current namespace |
| **Optional Import** | `import? 'path.just'` | No error if file missing |
| **Module** | `mod name 'path'` | Creates namespaced submodule (`name::recipe`) |
| **Optional Module** | `mod? name 'path'` | No error if file missing |
| **Working Directory** | (automatic) | Module recipes run in module's directory |

**Important behaviors:**
- Import paths are relative to the justfile containing the import
- `justfile()` and `justfile_directory()` always return the root justfile path
- Importing the same file multiple times is not an error (since v1.37.0)
- Modules can't reference variables from other modules (current limitation)

#### 1.6.2 Cookiecutters Repository Structure

The Cookiecutters repository uses shared justfile modules to avoid duplication:

```
Cookiecutters/
├── scripts/
│   └── just/                           # Shared justfile modules
│       ├── common.just                 # Universal recipes (pipx, prek, poetry)
│       ├── python.just                 # Python-specific recipes
│       ├── cpp.just                    # C++-specific recipes
│       ├── node.just                   # Node.js-specific recipes
│       └── monorepo.just               # Monorepo management recipes
│
├── templates/
│   ├── simple-python-1/
│   │   └── {{cookiecutter._project_slug}}/
│   │       ├── justfile                # Imports from scripts/just/
│   │       └── scripts/
│   │           └── just/               # Template-specific overrides
│   │               └── local.just      # Local customizations
│   │
│   └── ... (other templates)
```

**Template justfile pattern:**

```just
# templates/simple-python-1/{{cookiecutter._project_slug}}/justfile

# Import shared recipes (optional - works standalone if missing)
import? '../../scripts/just/common.just'
import? '../../scripts/just/python.just'

# Import local customizations
import? 'scripts/just/local.just'

# Template-specific recipes below...
```

**Note:** During template generation, the `post_gen_project.py` hook copies the shared justfile modules into the generated project's `scripts/just/` folder, making the project standalone.

#### 1.6.3 Generated Monorepo Structure

Generated monorepos use modules for subproject namespacing:

```
my-monorepo/
├── justfile                            # Root justfile with monorepo commands
├── scripts/
│   └── just/
│       ├── common.just                 # Shared recipes (copied from Cookiecutters)
│       ├── python.just                 # Python recipes (if any Python projects)
│       └── monorepo.just               # Monorepo-specific recipes
│
├── lib-core/
│   ├── justfile                        # Subproject justfile
│   └── scripts/just/                   # Subproject-specific recipes
│
└── app-main/
    ├── justfile
    └── scripts/just/
```

**Root justfile pattern:**

```just
# my-monorepo/justfile
set shell := ["bash", "-euo", "pipefail", "-c"]

# Import shared recipes
import 'scripts/just/common.just'
import 'scripts/just/monorepo.just'

# Subproject modules (added by add-project action)
# Modules are namespaced - access via: just lib-core::test
mod lib-core 'lib-core'
mod app-main 'app-main'

# Monorepo-wide commands (from monorepo.just or defined here)
# ...
```

**Subproject justfile pattern:**

```just
# my-monorepo/lib-core/justfile
set shell := ["bash", "-euo", "pipefail", "-c"]

# Import shared recipes from monorepo root
import? '../scripts/just/common.just'
import? '../scripts/just/python.just'

# Import local customizations
import? 'scripts/just/local.just'

# Project-specific recipes
# ...
```

#### 1.6.4 Standalone Project Structure

When a template is used standalone (not in a monorepo), the shared modules are copied in-place:

```
my-standalone-project/
├── justfile                            # Main justfile
└── scripts/
    └── just/
        ├── common.just                 # Copied from Cookiecutters
        ├── python.just                 # Copied from Cookiecutters
        └── local.just                  # Project-specific customizations
```

**Standalone justfile pattern:**

```just
# my-standalone-project/justfile
set shell := ["bash", "-euo", "pipefail", "-c"]

# Import shared recipes (now local copies)
import 'scripts/just/common.just'
import 'scripts/just/python.just'

# Import local customizations
import? 'scripts/just/local.just'

# Project-specific recipes
# ...
```

#### 1.6.5 Shared Recipe Modules

**`scripts/just/common.just`** - Universal recipes for all project types:

```just
# scripts/just/common.just - Universal shared recipes

# Ensure pipx is available
[private]
_ensure-pipx:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v pipx >/dev/null 2>&1; then exit 0; fi
    python3 -m pip install --user pipx
    python3 -m pipx ensurepath 2>/dev/null || pipx ensurepath || true

# Install a tool via pipx if not present
[private]
_install-pipx-tool name:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v {{ name }} >/dev/null 2>&1; then exit 0; fi
    just _ensure-pipx
    pipx install {{ name }}

# Ensure prek is installed
[private]
_ensure-prek:
    just _install-pipx-tool prek

# Run prek on all files
[private]
_prek-run-all:
    prek run --all-files

# Run prek formatting hooks only
[private]
_prek-format:
    prek run --all-files end-of-file-fixer trailing-whitespace

# Upgrade prek hooks
upgrade-prek-dependencies: _ensure-prek
    prek auto-update --freeze
```

**`scripts/just/python.just`** - Python-specific recipes:

```just
# scripts/just/python.just - Python shared recipes

# Ensure poetry is installed
[private]
_ensure-poetry:
    just _install-pipx-tool poetry

# Install Python dependencies
[private]
_poetry-install: _ensure-poetry
    poetry install

# Run pytest
[private]
_pytest *args:
    poetry run pytest {{ args }}

# Run ruff format
[private]
_ruff-format:
    poetry run ruff format .

# Run ruff check with fixes
[private]
_ruff-fix:
    poetry run ruff check --fix .

# Upgrade Python dependencies
[private]
_poetry-upgrade: _ensure-poetry
    poetry up --latest
```

**`scripts/just/monorepo.just`** - Monorepo management recipes:

```just
# scripts/just/monorepo.just - Monorepo management recipes

# Get projects in dependency order (topological sort)
[private]
_get-ordered-projects:
    #!/usr/bin/env python3
    import yaml
    from pathlib import Path

    config_path = Path('.monorepo.yaml')
    if not config_path.exists():
        exit(0)

    with open(config_path) as f:
        config = yaml.safe_load(f)

    projects = config.get('projects', {})
    if not projects:
        exit(0)

    # Simple topological sort
    ordered = []
    remaining = set(projects.keys())

    while remaining:
        for name in sorted(remaining):
            deps = set(projects[name].get('dependencies', []))
            if deps.issubset(set(ordered)):
                ordered.append(name)
                remaining.remove(name)
                break
        else:
            ordered.extend(sorted(remaining))
            break

    print(' '.join(ordered))

# Run a command in all projects
[private]
_for-each-project cmd:
    #!/usr/bin/env bash
    set -euo pipefail
    for project in $(just _get-ordered-projects); do
        echo "==> $project"
        just "${project}::{{ cmd }}" || true
    done
```

#### 1.6.6 Post-Generation Hook for Copying Shared Modules

The `post_gen_project.py` hook copies shared justfile modules:

```python
# hooks/post_gen_project.py (relevant section)

import shutil
from pathlib import Path

def copy_shared_just_modules():
    """Copy shared justfile modules from Cookiecutters to the generated project."""
    # Determine Cookiecutters location (passed via environment or config)
    cookiecutters_path = Path(os.environ.get('COOKIECUTTERS_PATH', ''))
    if not cookiecutters_path.exists():
        return  # Skip if not available

    source_just_dir = cookiecutters_path / 'scripts' / 'just'
    if not source_just_dir.exists():
        return

    target_just_dir = Path('.') / 'scripts' / 'just'
    target_just_dir.mkdir(parents=True, exist_ok=True)

    # Copy relevant modules based on template type
    modules_to_copy = ['common.just']

    # Add language-specific modules based on template
    if (Path('.') / 'pyproject.toml').exists():
        modules_to_copy.append('python.just')
    if (Path('.') / 'CMakeLists.txt').exists():
        modules_to_copy.append('cpp.just')
    if (Path('.') / 'package.json').exists():
        modules_to_copy.append('node.just')

    for module in modules_to_copy:
        source = source_just_dir / module
        if source.exists():
            shutil.copy2(source, target_just_dir / module)
```

#### 1.6.7 Import Path Resolution

When templates are used in different contexts, import paths must resolve correctly:

| Context | Import Path | Resolves To |
|---------|-------------|-------------|
| Standalone project | `'scripts/just/common.just'` | `./scripts/just/common.just` |
| Monorepo subproject | `'../scripts/just/common.just'` | `../scripts/just/common.just` |
| Template in Cookiecutters | `'../../scripts/just/common.just'` | `Cookiecutters/scripts/just/common.just` |

**Solution:** Use optional imports (`import?`) with multiple fallback paths:

```just
# Try monorepo path first, then local path
import? '../scripts/just/common.just'
import? 'scripts/just/common.just'
```

Or use a single canonical path and ensure the hook copies files to the right location.

---

### 1.7 Unified Build and Distribution Directories

When templates are used within a monorepo, all build artifacts and distribution files MUST be placed in unified root-level directories. This ensures consistent artifact management, simplifies CI/CD pipelines, and avoids scattered build outputs.

#### 1.7.1 Directory Structure

```
my-monorepo/
├── build/                          # All compiled/intermediate artifacts
│   ├── lib-core/                   # C++ build artifacts for lib-core
│   ├── lib-utils/                  # C++ build artifacts for lib-utils
│   ├── python-bindings/            # nanobind build artifacts
│   └── .cmake/                     # CMake cache and metadata
│
├── dist/                           # All release/distribution files
│   ├── wheels/                     # Python wheel files
│   │   ├── lib_core-1.0.0-py3-none-any.whl
│   │   └── lib_utils-1.0.0-py3-none-any.whl
│   ├── sdist/                      # Python source distributions
│   │   └── lib_core-1.0.0.tar.gz
│   ├── bin/                        # Installed C++ binaries
│   │   └── my-app
│   ├── lib/                        # Installed C++ libraries
│   │   ├── libcore.so
│   │   └── libutils.so
│   └── npm/                        # Node.js packages (if applicable)
│       └── my-package-1.0.0.tgz
│
├── lib-core/                       # Subproject (no local build/dist)
├── lib-utils/                      # Subproject (no local build/dist)
└── app-main/                       # Subproject (no local build/dist)
```

#### 1.7.2 Template Requirements for Monorepo Context

Each template MUST support configurable output paths for build and distribution artifacts:

| Template Type | Build Artifacts | Distribution Files |
|---------------|-----------------|-------------------|
| **Python (Poetry)** | N/A (no compiled artifacts) | `dist/wheels/`, `dist/sdist/` |
| **C++ (CMake)** | `build/<project>/` | `dist/bin/`, `dist/lib/` |
| **nanobind (Python+C++)** | `build/<project>/` | `dist/wheels/` |
| **Node.js** | `build/<project>/` (if compiled) | `dist/npm/` |
| **Flutter** | `build/<project>/` | `dist/apk/`, `dist/ipa/` |

#### 1.7.3 Monorepo Context Detection

Templates MUST detect whether they are running in a monorepo context and adjust paths accordingly:

```python
# In template's justfile or build scripts
def get_build_dir() -> Path:
    """Get the appropriate build directory based on context."""
    # Check for monorepo marker
    current = Path.cwd()
    for parent in [current] + list(current.parents):
        if (parent / ".monorepo.yaml").exists():
            # In monorepo - use root build directory
            project_name = current.name
            return parent / "build" / project_name

    # Standalone - use local build directory
    return current / "build"


def get_dist_dir() -> Path:
    """Get the appropriate distribution directory based on context."""
    current = Path.cwd()
    for parent in [current] + list(current.parents):
        if (parent / ".monorepo.yaml").exists():
            # In monorepo - use root dist directory
            return parent / "dist"

    # Standalone - use local dist directory
    return current / "dist"
```

#### 1.7.4 Justfile Recipes for Unified Directories

**Root justfile recipes:**

```just
# scripts/just/monorepo.just - Monorepo artifact management

# Get the monorepo root directory
[private]
_monorepo-root:
    #!/usr/bin/env bash
    dir="$PWD"
    while [[ "$dir" != "/" ]]; do
        if [[ -f "$dir/.monorepo.yaml" ]]; then
            echo "$dir"
            exit 0
        fi
        dir="$(dirname "$dir")"
    done
    echo "$PWD"  # Fallback to current directory

# Get the build directory for a project
[private]
_build-dir project:
    #!/usr/bin/env bash
    root=$(just _monorepo-root)
    if [[ -f "$root/.monorepo.yaml" ]]; then
        echo "$root/build/{{ project }}"
    else
        echo "$PWD/build"
    fi

# Get the dist directory
[private]
_dist-dir:
    #!/usr/bin/env bash
    root=$(just _monorepo-root)
    if [[ -f "$root/.monorepo.yaml" ]]; then
        echo "$root/dist"
    else
        echo "$PWD/dist"
    fi

# Clean all build artifacts
clean-build:
    rm -rf build/

# Clean all distribution files
clean-dist:
    rm -rf dist/

# Clean everything
clean-all: clean-build clean-dist
```

#### 1.7.5 Python (Poetry) Configuration

For Python projects, configure Poetry to output wheels and sdists to the unified dist directory:

```just
# Python project justfile recipe
package:
    #!/usr/bin/env bash
    set -euo pipefail
    dist_dir=$(just _dist-dir)
    mkdir -p "$dist_dir/wheels" "$dist_dir/sdist"

    # Build wheel and sdist
    poetry build

    # Move to unified dist directory
    mv dist/*.whl "$dist_dir/wheels/" 2>/dev/null || true
    mv dist/*.tar.gz "$dist_dir/sdist/" 2>/dev/null || true

    # Clean local dist
    rm -rf dist/
```

**Alternative using Poetry's output option (Poetry 1.5+):**

```just
package:
    #!/usr/bin/env bash
    set -euo pipefail
    dist_dir=$(just _dist-dir)
    mkdir -p "$dist_dir/wheels" "$dist_dir/sdist"

    # Build directly to unified directory
    poetry build --output "$dist_dir/wheels" --format wheel
    poetry build --output "$dist_dir/sdist" --format sdist
```

#### 1.7.6 C++ (CMake) Configuration

For C++ projects, configure CMake to use the root build directory and install to dist:

```cmake
# CMakeLists.txt configuration for monorepo context

# Detect monorepo context
set(MONOREPO_ROOT "")
set(SEARCH_DIR ${CMAKE_CURRENT_SOURCE_DIR})
while(NOT SEARCH_DIR STREQUAL "/")
    if(EXISTS "${SEARCH_DIR}/.monorepo.yaml")
        set(MONOREPO_ROOT ${SEARCH_DIR})
        break()
    endif()
    get_filename_component(SEARCH_DIR ${SEARCH_DIR} DIRECTORY)
endwhile()

# Set install prefix based on context
if(MONOREPO_ROOT)
    set(CMAKE_INSTALL_PREFIX "${MONOREPO_ROOT}/dist" CACHE PATH "Install prefix" FORCE)
    message(STATUS "Monorepo detected, installing to: ${CMAKE_INSTALL_PREFIX}")
else()
    set(CMAKE_INSTALL_PREFIX "${CMAKE_CURRENT_SOURCE_DIR}/dist" CACHE PATH "Install prefix" FORCE)
endif()

# Install targets
install(TARGETS ${PROJECT_NAME}
    RUNTIME DESTINATION bin
    LIBRARY DESTINATION lib
    ARCHIVE DESTINATION lib
)
```

**Justfile recipe for C++ build:**

```just
# C++ project justfile recipe
build:
    #!/usr/bin/env bash
    set -euo pipefail
    build_dir=$(just _build-dir {{ project_name }})
    mkdir -p "$build_dir"
    cmake -B "$build_dir" -S .
    cmake --build "$build_dir"

install:
    #!/usr/bin/env bash
    set -euo pipefail
    build_dir=$(just _build-dir {{ project_name }})
    cmake --install "$build_dir"
```

#### 1.7.7 nanobind (Python+C++) Configuration

For nanobind projects that combine C++ and Python:

```just
# nanobind project justfile recipe
build:
    #!/usr/bin/env bash
    set -euo pipefail
    build_dir=$(just _build-dir {{ project_name }})
    mkdir -p "$build_dir"

    # Build C++ extension
    cmake -B "$build_dir" -S .
    cmake --build "$build_dir"

    # Copy built extension to Python package
    cp "$build_dir"/*.so src/{{ package_name }}/ 2>/dev/null || true
    cp "$build_dir"/*.pyd src/{{ package_name }}/ 2>/dev/null || true

package: build
    #!/usr/bin/env bash
    set -euo pipefail
    dist_dir=$(just _dist-dir)
    mkdir -p "$dist_dir/wheels"

    # Build wheel with compiled extension
    poetry build --format wheel
    mv dist/*.whl "$dist_dir/wheels/"
    rm -rf dist/
```

#### 1.7.8 Standalone vs Monorepo Behavior

| Aspect | Standalone | Monorepo |
|--------|------------|----------|
| Build directory | `./build/` | `<monorepo>/build/<project>/` |
| Dist directory | `./dist/` | `<monorepo>/dist/` |
| CMake configure | `cmake -B build` | `cmake -B <root>/build/<project>` |
| Poetry build | `poetry build` | `poetry build --output <root>/dist/wheels` |
| Clean | Cleans local dirs | Cleans project's portion of root dirs |

#### 1.7.9 Template Metadata Extension

Add optional fields to `template-meta.toml` for artifact configuration:

```toml
# template-meta.toml

[template]
is_monorepo_template = false
dependency_format = "poetry"

[artifacts]
# Types of build artifacts this template produces
build_types = ["python"]  # Options: python, cmake, node, none

# Types of distribution files this template produces
dist_types = ["wheel", "sdist"]  # Options: wheel, sdist, binary, library, npm, none
```

#### 1.7.10 CI/CD Integration

The unified directory structure simplifies CI/CD pipelines:

```yaml
# .github/workflows/build.yml
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Setup
        run: just setup

      - name: Build all projects
        run: just build

      - name: Package all projects
        run: just package

      - name: Upload wheels
        uses: actions/upload-artifact@v4
        with:
          name: wheels
          path: dist/wheels/*.whl

      - name: Upload binaries
        uses: actions/upload-artifact@v4
        with:
          name: binaries
          path: dist/bin/*
```

#### 1.7.11 .gitignore Updates

The root `.gitignore` should include:

```gitignore
# Build artifacts (root-level for monorepo)
/build/

# Distribution files (root-level for monorepo)
/dist/
```

---

## 2. Repository Structure Changes

### 2.1 Monorepo Root Structure

When `create-monorepo` is executed, it creates:

```
my-monorepo/
├── .git/                           # Empty git repository
├── .gitignore                      # Basic language-agnostic gitignore
├── .pre-commit-config.yaml         # Language-agnostic prek config
├── .editorconfig                   # Editor configuration
├── .monorepo.yaml                  # Monorepo metadata
├── .cookiecutter-path              # Path to Cookiecutter templates repository
├── justfile                        # Root justfile with standard actions
├── README.md                       # Basic README
├── build/                          # Unified build artifacts (created on first build)
├── dist/                           # Unified distribution files (created on first package)
│   ├── wheels/                     # Python wheel files
│   ├── sdist/                      # Python source distributions
│   ├── bin/                        # Installed C++ binaries
│   └── lib/                        # Installed C++ libraries
└── scripts/
    ├── common.just                 # Shared justfile recipes
    ├── add-project.py              # Script for adding new projects
    └── discover-projects.py        # Script for discovering subprojects
```

**Note:** The `build/` and `dist/` directories are created on-demand when projects are built or packaged. They are included in `.gitignore` and should not be committed. See [Section 1.7 - Unified Build and Distribution Directories](#17-unified-build-and-distribution-directories) for detailed configuration.

### 2.2 Root Justfile Structure

The root justfile will:
1. Import shared recipes from `scripts/common.just`
2. Dynamically discover and declare subproject modules
3. Provide monorepo-wide commands that iterate over subprojects

```just
# Root justfile for monorepo
set shell := ["bash", "-euo", "pipefail", "-c"]

# Import shared recipes
import 'scripts/common.just'

# Subproject modules are declared dynamically based on .monorepo.yaml
# These are added by the add-project action
# mod lib-core
# mod app-main

# === Monorepo-wide commands ===

# Show available commands
[private]
default:
    just --list

# Setup all projects in dependency order
setup:
    #!/usr/bin/env bash
    set -euo pipefail
    for project in $(just _get-ordered-projects); do
      echo "==> Setting up $project"
      just "${project}::setup" || echo "Warning: setup failed for $project"
    done

# Run tests in dependency order
test:
    #!/usr/bin/env bash
    set -euo pipefail
    failed=0
    for project in $(just _get-ordered-projects); do
      echo "==> Testing $project"
      just "${project}::test" || { echo "FAILED: $project"; failed=1; }
    done
    exit $failed

# Run formatting on all files
format:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "==> Running formatting hooks"
    prek run --all-files end-of-file-fixer trailing-whitespace || true
    for project in $(just _get-ordered-projects); do
      echo "==> Formatting $project"
      just "${project}::format" || true
    done
    echo "==> Formatting complete"

# Validate all projects
validate: format
    #!/usr/bin/env bash
    set -euo pipefail
    echo "==> Running all prek hooks"
    prek run --all-files

# Upgrade prek hooks
upgrade-prek-dependencies:
    #!/usr/bin/env bash
    set -euo pipefail
    prek auto-update --freeze

# Upgrade all dependencies in all projects
upgrade-dependencies:
    #!/usr/bin/env bash
    set -euo pipefail
    just upgrade-prek-dependencies
    for project in $(just _get-ordered-projects); do
      echo "==> Upgrading dependencies for $project"
      just "${project}::upgrade-dependencies" || true
    done

# Clean all projects
clean:
    #!/usr/bin/env bash
    set -euo pipefail
    for project in $(just _get-ordered-projects); do
      echo "==> Cleaning $project"
      just "${project}::clean" || true
    done

# Add a new project to the monorepo
add-project:
    #!/usr/bin/env bash
    set -euo pipefail
    python3 scripts/add-project.py

# Get projects in dependency order (topological sort)
[private]
_get-ordered-projects:
    #!/usr/bin/env python3
    import yaml
    from pathlib import Path

    config_path = Path('.monorepo.yaml')
    if not config_path.exists():
        exit(0)

    with open(config_path) as f:
        config = yaml.safe_load(f)

    projects = config.get('projects', {})
    if not projects:
        exit(0)

    # Simple topological sort
    ordered = []
    remaining = set(projects.keys())

    while remaining:
        for name in sorted(remaining):  # sorted for deterministic order
            deps = set(projects[name].get('dependencies', []))
            if deps.issubset(set(ordered)):
                ordered.append(name)
                remaining.remove(name)
                break
        else:
            # Circular dependency or missing deps - add remaining in sorted order
            ordered.extend(sorted(remaining))
            break

    print(' '.join(ordered))
```

### 2.3 Moving Common Functionality to Scripts

Common justfile functionality will be extracted to `scripts/common.just`:

```just
# scripts/common.just - Shared recipes for monorepo

# Ensure pipx is available
[private]
_ensure-pipx:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v pipx >/dev/null 2>&1; then
      exit 0
    fi
    python3 -m pip install --user pipx
    python3 -m pipx ensurepath 2>/dev/null || pipx ensurepath || true

# Install a tool via pipx if not present
[private]
_install-pipx-tool name:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v {{ name }} >/dev/null 2>&1; then
      exit 0
    fi
    just _ensure-pipx
    pipx install {{ name }}

# Ensure prek is installed
[private]
_ensure-prek:
    just _install-pipx-tool prek

# Ensure poetry is installed
[private]
_ensure-poetry:
    just _install-pipx-tool poetry
```

### 2.4 Language-Agnostic Pre-commit Config

The root `.pre-commit-config.yaml` for an empty monorepo:

```yaml
---
fail_fast: false

repos:
  # General file checks
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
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

  # Secrets detection
  - repo: https://github.com/sirwart/ripsecrets
    rev: v0.1.11
    hooks:
      - id: ripsecrets

  # Shell formatting
  - repo: https://github.com/scop/pre-commit-shfmt
    rev: v3.12.0-2
    hooks:
      - id: shfmt

  # YAML formatting
  - repo: https://github.com/lyz-code/yamlfix
    rev: 1.17.0
    hooks:
      - id: yamlfix

  # TOML formatting
  - repo: https://github.com/ComPWA/taplo-pre-commit
    rev: v0.9.3
    hooks:
      - id: taplo-format
      - id: taplo-lint

  # Markdown linting
  - repo: https://github.com/igorshubovych/markdownlint-cli
    rev: v0.47.0
    hooks:
      - id: markdownlint

  # Spelling
  - repo: https://github.com/codespell-project/codespell
    rev: v2.4.1
    hooks:
      - id: codespell
        files: \.(md|rst|adoc|txt)$
        args: [-L, thirdparty]

  # Local hooks
  - repo: local
    hooks:
      # Justfile formatting
      - id: format-justfiles
        name: Format justfiles
        entry: bash -c 'just --justfile "$1" --dump > "$1.formatted" && mv "$1.formatted" "$1"' --
        files: ((^|/)justfile$)|(.*\.justfile$)|(.*\.just$)
        language: system
        pass_filenames: true
```

### 2.5 Basic Gitignore

```gitignore
# === IDE ===
.idea/
.vscode/
*.swp
*.swo
*~

# === OS ===
.DS_Store
Thumbs.db

# === Build artifacts ===
build/
dist/
*.egg-info/

# === Python ===
__pycache__/
*.py[cod]
.venv/
.pytest_cache/
.coverage
htmlcov/
.ruff_cache/
.mypy_cache/

# === Node.js ===
node_modules/

# === Spack ===
.spack-env/
spack.lock
.spack-activate.sh

# === Project-specific ===
.project-config
```

---

## 3. Project Discovery Mechanism

### 3.1 Discovery Strategy

Projects within a monorepo are discovered using multiple signals:

1. **Primary: `.monorepo.yaml` metadata** - The authoritative source
2. **Secondary: Justfile presence** - Directories with a `justfile` are potential projects
3. **Tertiary: Template markers** - Files like `pyproject.toml`, `CMakeLists.txt`, `package.json`

### 3.2 Discovery Algorithm

```python
# scripts/discover-projects.py
"""
Discover all subprojects within a monorepo.

This script provides a reliable mechanism to locate all existing subprojects,
used when adding new subprojects with inter-project dependencies.
"""

from pathlib import Path
from typing import Iterator
import yaml


def discover_from_metadata(monorepo_root: Path) -> dict[str, dict]:
    """Discover projects from .monorepo.yaml (authoritative source)."""
    metadata_path = monorepo_root / ".monorepo.yaml"
    if not metadata_path.exists():
        return {}

    with open(metadata_path) as f:
        data = yaml.safe_load(f)

    return data.get("projects", {})


def discover_from_filesystem(monorepo_root: Path) -> Iterator[Path]:
    """
    Discover potential projects by scanning the filesystem.

    A directory is considered a potential project if it contains:
    - A justfile (primary indicator)
    - A pyproject.toml, CMakeLists.txt, package.json, or Gemfile

    Excludes:
    - Hidden directories (starting with .)
    - Common non-project directories (node_modules, .venv, build, etc.)
    - The scripts/ directory at root level
    """
    excluded_dirs = {
        "node_modules", ".venv", "venv", "build", "dist",
        "__pycache__", ".git", ".spack-env", "vendor",
        "scripts"  # Root scripts folder is not a project
    }

    for item in monorepo_root.iterdir():
        if item.name.startswith("."):
            continue
        if item.name in excluded_dirs:
            continue
        if not item.is_dir():
            continue

        # Check for project indicators
        has_justfile = (item / "justfile").exists()
        has_pyproject = (item / "pyproject.toml").exists()
        has_cmake = (item / "CMakeLists.txt").exists()
        has_package_json = (item / "package.json").exists()
        has_gemfile = (item / "Gemfile").exists()

        if has_justfile or has_pyproject or has_cmake or has_package_json or has_gemfile:
            yield item


def discover_nested_projects(monorepo_root: Path, max_depth: int = 3) -> Iterator[Path]:
    """
    Discover projects in nested directories.

    Supports arbitrarily nested folder structures up to max_depth.
    """
    def scan_directory(directory: Path, current_depth: int) -> Iterator[Path]:
        if current_depth > max_depth:
            return

        excluded_dirs = {
            "node_modules", ".venv", "venv", "build", "dist",
            "__pycache__", ".git", ".spack-env", "vendor"
        }

        for item in directory.iterdir():
            if item.name.startswith("."):
                continue
            if item.name in excluded_dirs:
                continue
            if not item.is_dir():
                continue

            # Check if this is a project
            if (item / "justfile").exists():
                yield item
            else:
                # Recurse into subdirectory
                yield from scan_directory(item, current_depth + 1)

    yield from scan_directory(monorepo_root, 0)


def get_all_projects(monorepo_root: Path) -> dict[str, Path]:
    """
    Get all projects in the monorepo.

    Returns a dict mapping project name to project path.
    Prefers metadata-defined projects, supplements with filesystem discovery.
    """
    projects = {}

    # First, get projects from metadata (authoritative)
    metadata_projects = discover_from_metadata(monorepo_root)
    for name, info in metadata_projects.items():
        project_path = monorepo_root / info.get("path", name)
        if project_path.exists():
            projects[name] = project_path

    # Then, discover any projects not in metadata
    for project_path in discover_nested_projects(monorepo_root):
        rel_path = project_path.relative_to(monorepo_root)
        name = str(rel_path).replace("/", "-").replace("\\", "-")
        if name not in projects:
            projects[name] = project_path

    return projects


if __name__ == "__main__":
    import sys

    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    projects = get_all_projects(root)

    for name, path in sorted(projects.items()):
        print(f"{name}: {path}")
```

### 3.3 Integration with Justfile

The discovery mechanism is used by the root justfile's `_get-ordered-projects` recipe to:
1. Read project list from `.monorepo.yaml`
2. Perform topological sort based on dependencies
3. Return ordered list for iteration

---

## 4. Inter-Project Dependency API

### 4.1 Dependency Declaration in `.monorepo.yaml`

```yaml
# .monorepo.yaml
version: "1.0"
name: my-monorepo
created_with: cookiecutters-monorepo-builder
created_at: "2025-01-10T12:00:00Z"

# User info read from git config (git config user.name, git config user.email)
author:
  name: "John Doe"
  email: "john.doe@example.com"

projects:
  lib-core:
    template: simple-python-1
    path: lib-core
    dependencies: []

  lib-utils:
    template: simple-python-1
    path: lib-utils
    dependencies:
      - lib-core

  app-main:
    template: mcp-server-python
    path: app-main
    dependencies:
      - lib-core
      - lib-utils

# NOTE: No 'environment' section with python_version, use_spack, use_mise.
# These are inferred from template configuration and chosen at template
# instantiation time, not at monorepo creation time.
```

### 4.2 Template Dependency Configuration

Each template adapter must implement dependency configuration based on the template type:

#### Python (Poetry) Dependencies

For Python templates using Poetry, add path dependencies to `pyproject.toml`:

```toml
[tool.poetry.dependencies]
lib-core = { path = "../lib-core", develop = true }
lib-utils = { path = "../lib-utils", develop = true }
```

#### C++ (CMake) Dependencies

For C++ templates using CMake, we use a more robust approach based on Modern CMake best practices (sources: [Modern CMake Guide](https://cliutils.gitlab.io/modern-cmake/), [CMake Template Documentation](https://lecrisut-cmake-template.readthedocs.io/)).

**Build Directory Strategy:**

| Approach | Location | Pros | Cons |
|----------|----------|------|------|
| **Root-level build** | `monorepo/build/` | Single configure, shared artifacts, faster incremental builds | All projects must be built together |
| **Per-project build** | `project/build/` | Independent builds, easier debugging | Duplicate artifacts, slower full builds |

**Recommendation:** Use **root-level build directory** for C++ monorepos:

```
my-monorepo/
├── build/                    # Single build directory at root
│   ├── lib-core/             # Build artifacts for lib-core
│   ├── lib-utils/            # Build artifacts for lib-utils
│   └── app-main/             # Build artifacts for app-main
├── lib-core/
│   └── CMakeLists.txt
├── lib-utils/
│   └── CMakeLists.txt
└── CMakeLists.txt            # Root CMakeLists.txt that includes all projects
```

**Root CMakeLists.txt pattern:**

```cmake
# Root CMakeLists.txt for C++ monorepo
cmake_minimum_required(VERSION 3.24)
project(my-monorepo VERSION 1.0.0)

# Common settings
set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

# Include FetchContent for external dependencies
include(FetchContent)

# Add subprojects in dependency order
# Each subproject exports its targets for others to use
add_subdirectory(lib-core)
add_subdirectory(lib-utils)
add_subdirectory(app-main)
```

**Subproject CMakeLists.txt pattern (using FetchContent for flexibility):**

```cmake
# lib-utils/CMakeLists.txt
cmake_minimum_required(VERSION 3.24)
project(lib-utils VERSION 1.0.0)

# Check if we're being built as part of the monorepo or standalone
if(NOT TARGET lib-core)
    # Standalone mode: use FetchContent to get dependency
    include(FetchContent)
    FetchContent_Declare(
        lib-core
        SOURCE_DIR ${CMAKE_CURRENT_SOURCE_DIR}/../lib-core
    )
    FetchContent_MakeAvailable(lib-core)
endif()

# Define this project's library
add_library(lib-utils
    src/utils.cpp
)

target_include_directories(lib-utils PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:include>
)

# Link to dependency
target_link_libraries(lib-utils PUBLIC lib-core)
```

**Key CMake patterns for monorepo compatibility:**

1. **Use `if(NOT TARGET ...)` guards** - Allows projects to work both standalone and in monorepo
2. **Use `FetchContent` with `SOURCE_DIR`** - Points to local sibling directories
3. **Export targets properly** - Use `$<BUILD_INTERFACE:...>` and `$<INSTALL_INTERFACE:...>`
4. **Use `find_package` fallback** - For external dependencies that may be system-installed

**CMake Dependency Adapter implementation:**

```python
# monorepo_builder/dependencies/cmake.py
class CMakeDependencyAdapter(DependencyAdapter):
    """Dependency adapter for CMake-based C++ projects."""

    def add_dependency(
        self,
        subproject_path: Path,
        dependency_name: str,
        dependency_path: Path,
        config: "SubprojectConfig",
    ) -> None:
        """Add a CMake dependency using FetchContent with SOURCE_DIR."""
        cmake_path = subproject_path / "CMakeLists.txt"
        if not cmake_path.exists():
            raise FileNotFoundError(f"No CMakeLists.txt at {cmake_path}")

        content = cmake_path.read_text()

        # Calculate relative path
        rel_path = Path("..") / dependency_path.name

        # Generate the FetchContent block
        fetch_block = f'''
# Dependency: {dependency_name} (added by monorepo-builder)
if(NOT TARGET {dependency_name})
    include(FetchContent)
    FetchContent_Declare(
        {dependency_name}
        SOURCE_DIR ${{CMAKE_CURRENT_SOURCE_DIR}}/{rel_path}
    )
    FetchContent_MakeAvailable({dependency_name})
endif()
'''

        # Insert after cmake_minimum_required/project
        # Find the best insertion point
        lines = content.split('\n')
        insert_idx = 0
        for i, line in enumerate(lines):
            if line.strip().startswith('project('):
                insert_idx = i + 1
                break

        lines.insert(insert_idx, fetch_block)
        cmake_path.write_text('\n'.join(lines))

        # Also add target_link_libraries if not present
        self._ensure_link_library(cmake_path, dependency_name)

    def _ensure_link_library(self, cmake_path: Path, dependency_name: str) -> None:
        """Ensure the dependency is linked to the main target."""
        content = cmake_path.read_text()

        # Check if already linked
        if f'target_link_libraries' in content and dependency_name in content:
            return

        # Find the main target and add link
        # This is a simplified implementation - real one would parse CMake properly
        pass
```

#### Node.js (npm/pnpm) Dependencies

For Node.js templates, add to `package.json`:

```json
{
  "dependencies": {
    "lib-core": "file:../lib-core"
  }
}
```

### 4.3 Dependency Adapter Interface

```python
# monorepo_builder/dependencies/base.py
from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from monorepo_builder.core.models import SubprojectConfig


class DependencyAdapter(ABC):
    """Base class for adding inter-project dependencies."""

    @abstractmethod
    def add_dependency(
        self,
        subproject_path: Path,
        dependency_name: str,
        dependency_path: Path,
        config: "SubprojectConfig",
    ) -> None:
        """Add a dependency from one project to another.

        Args:
            subproject_path: Path to the subproject that needs the dependency.
            dependency_name: Name of the dependency project.
            dependency_path: Path to the dependency project.
            config: Configuration of the subproject.
        """
        pass

    @abstractmethod
    def remove_dependency(
        self,
        subproject_path: Path,
        dependency_name: str,
    ) -> None:
        """Remove a dependency from a project.

        Args:
            subproject_path: Path to the subproject.
            dependency_name: Name of the dependency to remove.
        """
        pass

    @abstractmethod
    def list_dependencies(
        self,
        subproject_path: Path,
    ) -> list[str]:
        """List all inter-project dependencies.

        Args:
            subproject_path: Path to the subproject.

        Returns:
            List of dependency project names.
        """
        pass


class PoetryDependencyAdapter(DependencyAdapter):
    """Dependency adapter for Poetry-based Python projects."""

    def add_dependency(
        self,
        subproject_path: Path,
        dependency_name: str,
        dependency_path: Path,
        config: "SubprojectConfig",
    ) -> None:
        from monorepo_builder.config.toml_processor import TOMLProcessor

        pyproject_path = subproject_path / "pyproject.toml"
        if not pyproject_path.exists():
            raise FileNotFoundError(f"No pyproject.toml at {pyproject_path}")

        processor = TOMLProcessor()

        # Calculate relative path
        rel_path = Path("..") / dependency_path.name

        # Convert to package name (replace hyphens with underscores)
        package_name = dependency_name.replace("-", "_")

        processor.add_path_dependency(
            pyproject_path,
            package_name,
            str(rel_path),
            develop=True,
        )

    def remove_dependency(
        self,
        subproject_path: Path,
        dependency_name: str,
    ) -> None:
        from monorepo_builder.config.toml_processor import TOMLProcessor

        pyproject_path = subproject_path / "pyproject.toml"
        if not pyproject_path.exists():
            return

        processor = TOMLProcessor()
        package_name = dependency_name.replace("-", "_")
        processor.remove_dependency(pyproject_path, package_name)

    def list_dependencies(
        self,
        subproject_path: Path,
    ) -> list[str]:
        from monorepo_builder.config.toml_processor import TOMLProcessor

        pyproject_path = subproject_path / "pyproject.toml"
        if not pyproject_path.exists():
            return []

        processor = TOMLProcessor()
        return processor.get_path_dependencies(pyproject_path)
```

---

## 5. Implementation of Actions

### 5.1 `create-monorepo` Action

The `create-monorepo` action creates an empty monorepo shell:

```python
# monorepo_builder/actions/create_monorepo.py
"""Create an empty monorepo shell."""

from pathlib import Path
import subprocess
from datetime import datetime

from monorepo_builder.core.models import MonorepoConfig
from monorepo_builder.output.root_files import RootFileGenerator


def get_git_config(key: str) -> str | None:
    """Get a value from git config."""
    try:
        result = subprocess.run(
            ["git", "config", "--get", key],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except Exception:
        pass
    return None


def get_default_location(cookiecutter_path: Path, monorepo_name: str) -> Path:
    """
    Get the default location for a new monorepo.

    Default: <Cookiecutter-root>/../<monorepo-name>
    Monorepos are created as siblings to the Cookiecutters repository.
    """
    return cookiecutter_path.parent / monorepo_name


def create_monorepo(
    name: str,
    cookiecutter_path: Path,
    location: Path | None = None,
) -> Path:
    """
    Create an empty monorepo at the specified location.

    Args:
        name: Name of the monorepo.
        cookiecutter_path: Path to Cookiecutter templates repository.
        location: Optional path where the monorepo will be created.
                  Defaults to <Cookiecutter-root>/../<name>

    Returns:
        Path to the created monorepo.
    """
    # Use default location if not specified
    if location is None:
        location = get_default_location(cookiecutter_path, name)

    # Ensure location doesn't exist or is empty
    if location.exists():
        if any(location.iterdir()):
            raise ValueError(f"Directory {location} is not empty")
    else:
        location.mkdir(parents=True)

    # Read author info from git config (sane defaults)
    author_name = get_git_config("user.name") or "Unknown"
    author_email = get_git_config("user.email") or "unknown@example.com"

    # Create empty config (no subprojects, no environment section)
    # NOTE: No python_version, use_spack, use_mise - these are inferred from templates
    config = MonorepoConfig(
        name=name,
        path=location,
        subprojects=[],
        author_name=author_name,
        author_email=author_email,
    )

    # Generate root files
    generator = RootFileGenerator()
    generator.generate_all(config, location)

    # Create scripts directory
    scripts_dir = location / "scripts"
    scripts_dir.mkdir(exist_ok=True)

    # Copy add-project.py and discover-projects.py
    _copy_helper_scripts(scripts_dir)

    # Store cookiecutter path
    cookiecutter_path_file = location / ".cookiecutter-path"
    cookiecutter_path_file.write_text(str(cookiecutter_path.resolve()))

    # Initialize git repository (only at monorepo root)
    subprocess.run(["git", "init"], cwd=location, check=True, capture_output=True)

    return location


def _copy_helper_scripts(scripts_dir: Path) -> None:
    """Copy helper scripts to the scripts directory."""
    # These scripts are bundled with monorepo-builder
    from importlib.resources import files

    # Copy add-project.py
    add_project_content = files("monorepo_builder.scripts").joinpath("add-project.py").read_text()
    (scripts_dir / "add-project.py").write_text(add_project_content)

    # Copy discover-projects.py
    discover_content = files("monorepo_builder.scripts").joinpath("discover-projects.py").read_text()
    (scripts_dir / "discover-projects.py").write_text(discover_content)

    # Copy common.just
    common_just_content = files("monorepo_builder.scripts").joinpath("common.just").read_text()
    (scripts_dir / "common.just").write_text(common_just_content)
```

### 5.2 `add-project` Action

The `add-project` action adds a new subproject to an existing monorepo:

```python
# monorepo_builder/actions/add_project.py
"""Add a new subproject to an existing monorepo."""

from pathlib import Path
from typing import Optional

import questionary
from rich.console import Console

from monorepo_builder.core.models import SubprojectConfig
from monorepo_builder.metadata.reader import MetadataReader
from monorepo_builder.templates.discovery import TemplateDiscovery
from monorepo_builder.templates.generator import TemplateGenerator
from monorepo_builder.templates.adapters import AdapterRegistry


def add_project(
    monorepo_path: Path,
    console: Console | None = None,
) -> SubprojectConfig:
    """
    Add a new subproject to an existing monorepo.

    Interactive workflow:
    1. Locate Cookiecutter templates (from .cookiecutter-path or prompt)
    2. Prompt for subproject location within monorepo
    3. Prompt for template selection
    4. Prompt for inter-project dependencies
    5. Prompt for template-specific variables
    6. Generate and adapt the subproject

    Args:
        monorepo_path: Path to the monorepo root.
        console: Optional Rich console for output.

    Returns:
        Configuration of the added subproject.
    """
    console = console or Console()

    # Step 1: Locate Cookiecutter templates
    cookiecutter_path = _get_cookiecutter_path(monorepo_path, console)

    # Step 2: Prompt for subproject location
    subproject_path = _prompt_subproject_path(monorepo_path, console)

    # Step 3: Discover and select template
    discovery = TemplateDiscovery(cookiecutter_path)
    templates = discovery.discover_templates()

    # Filter out monorepo templates (like complex-python-1)
    templates = [t for t in templates if not t.excluded]

    template = _prompt_template_selection(templates, console)

    # Step 4: Prompt for dependencies (with cycle detection)
    existing_projects = _get_existing_projects(monorepo_path)
    current_dependencies = _get_current_dependencies(monorepo_path)
    dependencies = _prompt_dependencies(existing_projects, current_dependencies, console)

    # Step 5: Prompt for template variables (reads git config for author info)
    template_context = _prompt_template_variables(
        template, subproject_path, monorepo_path, console
    )

    # Step 6: Create subproject config
    subproject_name = subproject_path.name
    config = SubprojectConfig(
        name=subproject_name,
        template=template.name,
        path=subproject_path,
        dependencies=dependencies,
        template_context=template_context,
    )

    # Step 7: Generate the subproject
    generator = TemplateGenerator(discovery)
    result = generator.generate_subproject(
        config=config,
        monorepo_path=monorepo_path,
        overwrite=False,
        accept_hooks=True,
    )

    if not result.success:
        raise RuntimeError(f"Failed to generate subproject: {result.error}")

    # Step 8: Adapt for monorepo context
    adapter_registry = AdapterRegistry()
    adapter_registry.adapt_subproject(
        subproject_path=monorepo_path / subproject_path,
        config=config,
        monorepo_path=monorepo_path,
    )

    # Step 9: Update root files
    _update_root_files(monorepo_path, config)

    return config


def _get_cookiecutter_path(monorepo_path: Path, console: Console) -> Path:
    """Get the path to Cookiecutter templates."""
    cookiecutter_path_file = monorepo_path / ".cookiecutter-path"

    if cookiecutter_path_file.exists():
        stored_path = Path(cookiecutter_path_file.read_text().strip())
        if stored_path.exists() and (stored_path / "templates").exists():
            console.print(f"Using Cookiecutter templates from: {stored_path}")
            return stored_path
        else:
            console.print(f"[yellow]Stored Cookiecutter path not found: {stored_path}[/yellow]")

    # Prompt for path
    path_str = questionary.path(
        "Enter path to Cookiecutter templates repository:",
        only_directories=True,
    ).ask()

    if not path_str:
        raise KeyboardInterrupt("User cancelled")

    path = Path(path_str).resolve()
    if not (path / "templates").exists():
        raise ValueError(f"No 'templates' directory found in {path}")

    # Store for future use
    cookiecutter_path_file.write_text(str(path))

    return path


def _prompt_subproject_path(monorepo_path: Path, console: Console) -> Path:
    """Prompt for the subproject path within the monorepo."""
    while True:
        path_str = questionary.text(
            "Enter relative path for the new subproject (e.g., 'lib-core' or 'packages/utils'):",
        ).ask()

        if not path_str:
            raise KeyboardInterrupt("User cancelled")

        path = Path(path_str)

        # Validate path
        if path.is_absolute():
            console.print("[red]Path must be relative[/red]")
            continue

        full_path = monorepo_path / path
        if full_path.exists():
            console.print(f"[red]Path already exists: {full_path}[/red]")
            continue

        # Check parent exists or can be created
        if not full_path.parent.exists():
            create_parent = questionary.confirm(
                f"Parent directory '{full_path.parent}' doesn't exist. Create it?",
                default=True,
            ).ask()
            if not create_parent:
                continue

        return path


def _prompt_template_selection(templates: list, console: Console):
    """Prompt user to select a template."""
    choices = [
        questionary.Choice(
            title=f"{t.name} - {t.description}",
            value=t,
        )
        for t in templates
    ]

    template = questionary.select(
        "Select a template for the new subproject:",
        choices=choices,
    ).ask()

    if not template:
        raise KeyboardInterrupt("User cancelled")

    return template


def _get_existing_projects(monorepo_path: Path) -> list[str]:
    """Get list of existing project names."""
    from monorepo_builder.metadata.reader import MetadataReader

    reader = MetadataReader()
    try:
        metadata = reader.read(monorepo_path)
        return list(metadata.projects.keys())
    except Exception:
        return []


def _get_current_dependencies(monorepo_path: Path) -> dict[str, list[str]]:
    """
    Get current dependency graph from .monorepo.yaml.

    Returns a dict mapping project name -> list of its dependencies.
    Used for cycle detection when adding new dependencies.
    """
    from monorepo_builder.metadata.reader import MetadataReader

    reader = MetadataReader()
    try:
        metadata = reader.read(monorepo_path)
        return {
            name: list(info.dependencies)
            for name, info in metadata.projects.items()
        }
    except Exception:
        return {}


def _prompt_dependencies(
    existing_projects: list[str],
    current_dependencies: dict[str, list[str]],
    console: Console,
) -> list[str]:
    """
    Prompt for inter-project dependencies.

    Implements cycle detection: only offers projects that would NOT create
    a dependency cycle if added as a dependency.

    Args:
        existing_projects: List of existing project names.
        current_dependencies: Dict mapping project name -> list of its dependencies.
        console: Rich console for output.

    Returns:
        List of selected dependency names.
    """
    if not existing_projects:
        return []

    # Filter out projects that would create cycles
    # A project X can be a dependency if adding it wouldn't create a cycle
    # i.e., the new project is not in X's transitive dependencies
    available_deps = _filter_cycle_inducing_deps(existing_projects, current_dependencies)

    if not available_deps:
        console.print("[dim]No available dependencies (all would create cycles).[/dim]")
        return []

    wants_deps = questionary.confirm(
        "Does this project depend on any existing subprojects?",
        default=False,
    ).ask()

    if not wants_deps:
        return []

    selected = questionary.checkbox(
        "Select dependencies:",
        choices=sorted(available_deps),
    ).ask()

    return selected or []


def _filter_cycle_inducing_deps(
    candidates: list[str],
    current_dependencies: dict[str, list[str]],
) -> list[str]:
    """
    Filter out dependency candidates that would introduce cycles.

    Uses transitive dependency analysis to determine which projects
    can safely be added as dependencies.

    Args:
        candidates: List of potential dependency project names.
        current_dependencies: Dict mapping project name -> list of its dependencies.

    Returns:
        List of projects that can be safely added as dependencies.
    """
    def get_transitive_deps(project: str, visited: set[str] | None = None) -> set[str]:
        """Get all transitive dependencies of a project."""
        if visited is None:
            visited = set()

        if project in visited:
            return set()  # Cycle detected, stop recursion

        visited.add(project)
        deps = set(current_dependencies.get(project, []))

        for dep in list(deps):
            deps.update(get_transitive_deps(dep, visited.copy()))

        return deps

    # A candidate is safe if it doesn't transitively depend on any project
    # that would create a cycle back to the new project
    # Since the new project doesn't exist yet, all candidates are safe
    # unless they would create a cycle with each other when selected together
    # For simplicity, we just filter out projects that have cycles in their own deps
    safe_candidates = []
    for candidate in candidates:
        # Check if candidate's transitive deps include any other candidate
        # that would create a mutual dependency
        trans_deps = get_transitive_deps(candidate)
        # For now, all existing projects are safe to depend on
        # The cycle check happens when validating the final selection
        safe_candidates.append(candidate)

    return safe_candidates


def _prompt_template_variables(
    template,
    subproject_path: Path,
    monorepo_path: Path,
    console: Console,
) -> dict:
    """
    Prompt for template-specific variables.

    Follows design principles:
    - Reads author info from git config (sane defaults)
    - Does NOT ask about mise/Spack (inferred from template)
    - Does NOT ask about Python version (tool is Python >= 3.12 compatible)

    Args:
        template: Template info object.
        subproject_path: Path for the new subproject.
        monorepo_path: Path to the monorepo root.
        console: Rich console for output.

    Returns:
        Dict of template variable values.
    """
    import subprocess

    context = {}

    # Read author info from git config (sane defaults)
    def get_git_config(key: str) -> str | None:
        try:
            result = subprocess.run(
                ["git", "config", "--get", key],
                capture_output=True,
                text=True,
                check=False,
                cwd=monorepo_path,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception:
            pass
        return None

    author_name = get_git_config("user.name") or "Unknown"
    author_email = get_git_config("user.email") or "unknown@example.com"

    # Variables to skip (inferred, not asked)
    # These are either inferred from template or not applicable
    skip_variables = {
        # Tool configuration - inferred from template
        "use_mise",
        "use_spack",
        "python_version",
        # Author info - read from git config
        "author",
        "author_name",
        "author_email",
        "email",
        # Project naming - derived from subproject path
        "project_name",
        "project_slug",
        "package_name",
        "repo_name",
    }

    # Get variables from template's cookiecutter.json
    variables = template.variables

    for var_name, default_value in variables.items():
        # Skip private variables
        if var_name.startswith("_"):
            continue

        # Skip variables that are inferred or have sane defaults
        if var_name in skip_variables:
            # Set sane defaults for known variables
            if var_name in ("project_name", "project_slug", "repo_name"):
                context[var_name] = subproject_path.name
            elif var_name == "package_name":
                context[var_name] = subproject_path.name.replace("-", "_")
            elif var_name in ("author", "author_name"):
                context[var_name] = author_name
            elif var_name in ("author_email", "email"):
                context[var_name] = author_email
            # For use_mise, use_spack, python_version - don't set, let template decide
            continue

        # Prompt for other variables
        if isinstance(default_value, list):
            value = questionary.select(
                f"{var_name}:",
                choices=default_value,
                default=default_value[0],
            ).ask()
        else:
            value = questionary.text(
                f"{var_name}:",
                default=str(default_value),
            ).ask()

        if value is not None:
            context[var_name] = value

    return context


def _update_root_files(monorepo_path: Path, config: SubprojectConfig) -> None:
    """Update root justfile and metadata after adding a project."""
    from monorepo_builder.config.justfile_processor import JustfileProcessor
    from monorepo_builder.metadata.reader import MetadataReader
    from monorepo_builder.metadata.writer import MetadataWriter

    # Add module to justfile
    justfile_path = monorepo_path / "justfile"
    if justfile_path.exists():
        processor = JustfileProcessor()
        processor.add_module(justfile_path, config.name, str(config.path))

    # Update .monorepo.yaml
    reader = MetadataReader()
    writer = MetadataWriter()

    metadata = reader.read(monorepo_path)

    # Add new project to metadata
    from monorepo_builder.core.models import ProjectMetadata
    metadata.projects[config.name] = ProjectMetadata(
        template=config.template,
        path=str(config.path),
        dependencies=config.dependencies,
    )

    writer.write(monorepo_path, metadata)
```

---

## 6. Monorepo-Builder Tool Modifications

### 6.1 New CLI Commands

Update `cli.py` to add new commands:

```python
@app.command(name="create-monorepo")
def create_monorepo_cmd(
    location: Annotated[
        Path,
        typer.Argument(
            help="Path where the monorepo will be created.",
        ),
    ],
    cookiecutter_path: Annotated[
        Optional[Path],
        typer.Option(
            "--cookiecutter-path",
            "-c",
            help="Path to Cookiecutter templates repository.",
        ),
    ] = None,
) -> None:
    """Create an empty monorepo shell.

    This command creates a new monorepo with:
    - Empty git repository
    - Basic justfile with standard actions
    - Language-agnostic pre-commit configuration
    - Basic .gitignore
    - README.md
    - Scripts folder with helper utilities

    No subprojects are added at this stage. Use 'add-project' to add subprojects.
    """
    from monorepo_builder.actions.create_monorepo import create_monorepo

    console.print("[bold blue]Creating Monorepo[/bold blue]")
    console.print()

    try:
        result_path = create_monorepo(location, cookiecutter_path)

        console.print()
        console.print("[bold green]✓ Monorepo created successfully![/bold green]")
        console.print()
        console.print(f"Location: [bold]{result_path}[/bold]")
        console.print()
        console.print("[dim]Next steps:[/dim]")
        console.print(f"  cd {result_path}")
        console.print("  just add-project  # Add your first subproject")

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1) from e


@app.command(name="add-project")
def add_project_cmd(
    monorepo_dir: Annotated[
        Optional[Path],
        typer.Argument(
            help="Path to the monorepo (defaults to current directory).",
        ),
    ] = None,
) -> None:
    """Add a new subproject to an existing monorepo.

    This command guides you through:
    1. Locating the Cookiecutter templates
    2. Selecting a template
    3. Configuring the subproject path
    4. Specifying inter-project dependencies
    5. Setting template-specific variables
    """
    from monorepo_builder.actions.add_project import add_project

    monorepo_path = (monorepo_dir or Path.cwd()).resolve()

    console.print("[bold blue]Add Project to Monorepo[/bold blue]")
    console.print()

    # Verify it's a monorepo
    if not (monorepo_path / ".monorepo.yaml").exists():
        console.print(f"[red]Error:[/red] '{monorepo_path}' is not a monorepo.")
        console.print("[dim]Use 'monorepo-builder create-monorepo' to create one.[/dim]")
        raise typer.Exit(1)

    try:
        config = add_project(monorepo_path, console)

        console.print()
        console.print(f"[bold green]✓ Project '{config.name}' added successfully![/bold green]")
        console.print()
        console.print(f"Location: [bold]{monorepo_path / config.path}[/bold]")
        console.print()
        console.print("[dim]Next steps:[/dim]")
        console.print(f"  just {config.name}::setup")

    except KeyboardInterrupt:
        console.print()
        console.print("[yellow]Operation cancelled.[/yellow]")
        raise typer.Exit(130) from None
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1) from e
```

### 6.2 New Module Structure

Add new modules to the monorepo-builder:

```
scripts/monorepo-builder/
├── monorepo_builder/
│   ├── actions/                    # NEW: Action implementations
│   │   ├── __init__.py
│   │   ├── create_monorepo.py
│   │   └── add_project.py
│   │
│   ├── dependencies/               # NEW: Dependency management
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── poetry.py
│   │   ├── cmake.py
│   │   └── npm.py
│   │
│   ├── discovery/                  # NEW: Project discovery
│   │   ├── __init__.py
│   │   └── projects.py
│   │
│   ├── scripts/                    # NEW: Bundled scripts for monorepos
│   │   ├── __init__.py
│   │   ├── add-project.py
│   │   ├── discover-projects.py
│   │   └── common.just
│   │
│   └── ... (existing modules)
```

### 6.3 Template Metadata Support

Update `templates/discovery.py` to read the simplified `template-meta.toml`:

```python
from dataclasses import dataclass


@dataclass
class TemplateMetadata:
    """Metadata from template-meta.toml (minimal, only essential fields)."""
    is_monorepo_template: bool = False
    dependency_format: str = "none"  # poetry, cmake, npm, cargo, none


def _read_template_metadata(self, template_path: Path) -> TemplateMetadata:
    """Read template-meta.toml if it exists.

    Only reads the two essential fields:
    - is_monorepo_template: Used to filter templates in add-project
    - dependency_format: Used to select the right dependency adapter

    Returns default values if file doesn't exist.
    """
    meta_path = template_path / "template-meta.toml"

    if not meta_path.exists():
        # Return defaults - template is usable but won't support dependencies
        return TemplateMetadata()

    import tomllib
    with open(meta_path, "rb") as f:
        data = tomllib.load(f)

    template_section = data.get("template", {})
    return TemplateMetadata(
        is_monorepo_template=template_section.get("is_monorepo_template", False),
        dependency_format=template_section.get("dependency_format", "none"),
    )


def get_dependency_adapter(self, template_name: str) -> "DependencyAdapter":
    """Get the appropriate dependency adapter for a template.

    Uses template-meta.toml's dependency_format field to select the adapter.
    """
    from monorepo_builder.dependencies import (
        PoetryDependencyAdapter,
        CMakeDependencyAdapter,
        NpmDependencyAdapter,
        NoDependencyAdapter,
    )

    template_info = self.get_template_info(template_name)
    metadata = self._read_template_metadata(template_info.path)

    adapters = {
        "poetry": PoetryDependencyAdapter,
        "cmake": CMakeDependencyAdapter,
        "npm": NpmDependencyAdapter,
        "none": NoDependencyAdapter,
    }

    adapter_class = adapters.get(metadata.dependency_format, NoDependencyAdapter)
    return adapter_class()
```

---

## 7. Implementation Milestones

### Milestone 1: Template Compatibility Standard (Week 1)

**Goal:** Define and document the template compatibility standard, create minimal `template-meta.toml` for all templates.

**Deliverables:**
1. Minimal `template-meta.toml` specification (only 2 fields: `is_monorepo_template`, `dependency_format`)
2. `template-meta.toml` files for all 8 templates
3. Validation script to check template compliance (required justfile actions)
4. Unit tests for template metadata parsing

**Acceptance Criteria:**
- All templates have valid `template-meta.toml` files with the 2 required fields
- All templates have required justfile actions (`setup`, `test`, `format`, `validate`, `upgrade-dependencies`, `clean`)
- Validation script passes for all templates

**Tests:**
- `test_template_metadata_parsing.py` - Parse all template-meta.toml files
- `test_template_justfile_actions.py` - Verify all templates have required actions

---

### Milestone 2: Project Discovery Mechanism (Week 1-2)

**Goal:** Implement reliable project discovery for monorepos.

**Deliverables:**
1. `monorepo_builder/discovery/projects.py` module
2. `scripts/discover-projects.py` standalone script
3. Unit tests for discovery
4. Integration tests with sample monorepo structures

**Acceptance Criteria:**
- Discovery finds all projects from `.monorepo.yaml`
- Discovery handles nested project structures
- Discovery excludes non-project directories correctly

**Tests:**
- `test_discovery_from_metadata.py` - Discover from .monorepo.yaml
- `test_discovery_from_filesystem.py` - Discover from filesystem
- `test_discovery_nested.py` - Discover nested projects
- `test_discovery_integration.py` - E2E with sample structures

---

### Milestone 3: `create-monorepo` Action (Week 2)

**Goal:** Implement the `create-monorepo` action that creates an empty monorepo shell.

**Deliverables:**
1. `monorepo_builder/actions/create_monorepo.py` module
2. CLI command `monorepo-builder create-monorepo`
3. Bundled scripts (`common.just`, `add-project.py`, `discover-projects.py`)
4. Unit and integration tests

**Acceptance Criteria:**
- Creates empty git repository
- Creates justfile with all standard actions
- Creates language-agnostic pre-commit config
- Creates basic .gitignore and README.md
- Creates scripts folder with helper scripts
- Stores cookiecutter path in `.cookiecutter-path`

**Tests:**
- `test_create_monorepo_basic.py` - Basic creation
- `test_create_monorepo_with_cookiecutter_path.py` - With cookiecutter path
- `test_create_monorepo_existing_dir.py` - Error handling for existing dirs
- `test_create_monorepo_e2e.py` - Full E2E test

---

### Milestone 4: Inter-Project Dependency API (Week 2-3)

**Goal:** Implement the dependency management API for different project types.

**Deliverables:**
1. `monorepo_builder/dependencies/` module with adapters
2. Poetry dependency adapter (Python projects)
3. CMake dependency adapter (C++ projects)
4. npm dependency adapter (Node.js projects)
5. Unit tests for each adapter

**Acceptance Criteria:**
- Can add path dependencies to pyproject.toml
- Can add subdirectory dependencies to CMakeLists.txt
- Can add file dependencies to package.json
- Dependency removal works correctly
- Dependency listing works correctly

**Tests:**
- `test_poetry_dependency_adapter.py`
- `test_cmake_dependency_adapter.py`
- `test_npm_dependency_adapter.py`
- `test_dependency_integration.py`

---

### Milestone 5: `add-project` Action (Week 3-4)

**Goal:** Implement the `add-project` action for adding subprojects to monorepos.

**Deliverables:**
1. `monorepo_builder/actions/add_project.py` module
2. CLI command `monorepo-builder add-project`
3. Interactive prompts for all configuration
4. Integration with template generation and adaptation
5. Unit and integration tests

**Acceptance Criteria:**
- Locates Cookiecutter from `.cookiecutter-path` or prompts
- Validates subproject path doesn't conflict
- Excludes `complex-python-1` from template list
- Prompts for inter-project dependencies
- Generates and adapts subproject correctly
- Updates root justfile and `.monorepo.yaml`

**Tests:**
- `test_add_project_basic.py` - Basic addition
- `test_add_project_with_dependencies.py` - With dependencies
- `test_add_project_nested_path.py` - Nested paths
- `test_add_project_conflict.py` - Path conflict handling
- `test_add_project_e2e.py` - Full E2E test

---

### Milestone 6: Root Justfile Integration (Week 4)

**Goal:** Ensure root justfile correctly manages all subprojects.

**Deliverables:**
1. Updated `scripts/common.just` with shared recipes
2. Dynamic module declaration in root justfile
3. Dependency-ordered execution for all actions
4. Integration tests

**Acceptance Criteria:**
- `just setup` runs setup in dependency order
- `just test` runs tests in dependency order
- `just validate` runs prek on all files
- `just add-project` works correctly
- Module declarations are added/removed correctly

**Tests:**
- `test_justfile_module_management.py`
- `test_justfile_dependency_order.py`
- `test_justfile_actions_e2e.py`

---

### Milestone 7: Template Updates (Week 4-5)

**Goal:** Update all templates to meet the compatibility standard.

**Deliverables:**
1. Updated justfiles for all templates with consistent actions
2. `template-meta.toml` for all templates
3. Ensure all templates work as justfile modules
4. Integration tests

**Acceptance Criteria:**
- All templates have required justfile actions
- All templates have `template-meta.toml`
- All templates work correctly in monorepo context
- All templates pass `just validate`

**Tests:**
- `test_template_as_module.py` - Each template works as module
- `test_template_standard_actions.py` - All actions present
- `test_template_monorepo_integration.py` - Full integration

---

### Milestone 8: Documentation and Polish (Week 5-6)

**Goal:** Complete documentation and polish the implementation.

**Deliverables:**
1. Updated README.md for monorepo-builder
2. User guide for `create-monorepo` and `add-project`
3. Template author guide for compatibility standard
4. Migration guide from existing monorepo-builder
5. All tests passing

**Acceptance Criteria:**
- Documentation is complete and accurate
- All tests pass
- Code coverage > 80%
- `just validate` passes in monorepo-builder

**Tests:**
- Full test suite passes
- E2E tests cover all major workflows

---

## 8. End-to-End Test Scenarios

This section provides detailed E2E test scenarios to validate the complete monorepo workflow.

### 8.1 E2E Test 1: Python-Only Monorepo

**Scenario:** Create a monorepo with two Python libraries and one Python application, with inter-project dependencies.

**Test Steps:**

```bash
# Step 1: Create empty monorepo
monorepo-builder create-monorepo /tmp/test-python-monorepo \
    --cookiecutter-path /path/to/Cookiecutters

# Step 2: Verify initial structure
cd /tmp/test-python-monorepo
test -f .monorepo.yaml
test -f justfile
test -f .pre-commit-config.yaml
test -f .gitignore
test -d scripts/
test -d .git/

# Step 3: Add first library (no dependencies)
# Interactive: select simple-python-1, path: lib-core, no dependencies
monorepo-builder add-project

# Step 4: Verify lib-core was added
test -d lib-core/
test -f lib-core/justfile
test -f lib-core/pyproject.toml
grep -q "lib-core" .monorepo.yaml
grep -q "mod lib-core" justfile

# Step 5: Add second library (depends on lib-core)
# Interactive: select simple-python-1, path: lib-utils, depends on lib-core
monorepo-builder add-project

# Step 6: Verify lib-utils has dependency on lib-core
grep -q 'lib_core.*path.*lib-core' lib-utils/pyproject.toml

# Step 7: Add application (depends on both libraries)
# Interactive: select mcp-server-python, path: app-main, depends on lib-core, lib-utils
monorepo-builder add-project

# Step 8: Verify dependency order in .monorepo.yaml
python3 -c "
import yaml
with open('.monorepo.yaml') as f:
    data = yaml.safe_load(f)
projects = data['projects']
assert 'lib-core' in projects
assert 'lib-utils' in projects
assert 'app-main' in projects
assert projects['lib-utils']['dependencies'] == ['lib-core']
assert set(projects['app-main']['dependencies']) == {'lib-core', 'lib-utils'}
"

# Step 9: Run setup for all projects
just setup

# Step 10: Run tests for all projects
just test

# Step 11: Run validation
just validate

# Step 12: Verify module access works
just lib-core::test
just lib-utils::test
just app-main::test
```

**Expected Results:**
- All projects created with correct structure
- Dependencies correctly added to `pyproject.toml` files
- `just setup` installs all dependencies in correct order
- `just test` runs tests in dependency order (lib-core → lib-utils → app-main)
- `just validate` passes all prek hooks
- Module syntax (`just project::action`) works correctly

**Cleanup:**
```bash
rm -rf /tmp/test-python-monorepo
```

---

### 8.2 E2E Test 2: Mixed Language Monorepo (Python + C++)

**Scenario:** Create a monorepo with a C++ library and a Python application that uses it via nanobind bindings.

**Test Steps:**

```bash
# Step 1: Create empty monorepo
monorepo-builder create-monorepo /tmp/test-mixed-monorepo \
    --cookiecutter-path /path/to/Cookiecutters

cd /tmp/test-mixed-monorepo

# Step 2: Add C++ library
# Interactive: select simple-cpp23, path: cpp-lib, no dependencies
monorepo-builder add-project

# Step 3: Verify C++ project structure
test -f cpp-lib/CMakeLists.txt
test -d cpp-lib/include/
test -d cpp-lib/src/

# Step 4: Add Python bindings project (depends on cpp-lib)
# Interactive: select nanobind-cpp23-poetry, path: python-bindings, depends on cpp-lib
monorepo-builder add-project

# Step 5: Verify CMake dependency was added
grep -q 'cpp-lib' python-bindings/CMakeLists.txt

# Step 6: Add Python application (depends on python-bindings)
# Interactive: select simple-python-1, path: app, depends on python-bindings
monorepo-builder add-project

# Step 7: Verify Poetry dependency was added
grep -q 'python_bindings.*path' app/pyproject.toml

# Step 8: Test build directory structure (C++ uses root-level build)
mkdir -p build
cd build
cmake ..
cmake --build .
cd ..

# Step 9: Verify build artifacts are in root build directory
test -d build/cpp-lib/
test -d build/python-bindings/

# Step 10: Run all tests
just test

# Step 11: Validate all files
just validate
```

**Expected Results:**
- C++ project uses root-level `build/` directory
- CMake dependencies correctly configured with `FetchContent` and `SOURCE_DIR`
- Python bindings can import C++ library
- All tests pass
- Validation passes

**Cleanup:**
```bash
rm -rf /tmp/test-mixed-monorepo
```

---

### 8.3 E2E Test 3: Nested Project Structure

**Scenario:** Create a monorepo with projects in nested directories (e.g., `packages/core`, `apps/web`).

**Test Steps:**

```bash
# Step 1: Create empty monorepo
monorepo-builder create-monorepo /tmp/test-nested-monorepo \
    --cookiecutter-path /path/to/Cookiecutters

cd /tmp/test-nested-monorepo

# Step 2: Add project in nested path
# Interactive: select simple-python-1, path: packages/core, no dependencies
monorepo-builder add-project

# Step 3: Verify nested structure was created
test -d packages/core/
test -f packages/core/justfile
test -f packages/core/pyproject.toml

# Step 4: Verify module declaration uses correct path
grep -q "mod packages-core 'packages/core'" justfile

# Step 5: Add another nested project with dependency
# Interactive: select simple-python-1, path: packages/utils, depends on packages-core
monorepo-builder add-project

# Step 6: Verify relative path in dependency
grep -q 'packages_core.*path.*../core' packages/utils/pyproject.toml

# Step 7: Add app in different nested path
# Interactive: select mcp-server-python, path: apps/api, depends on packages-core, packages-utils
monorepo-builder add-project

# Step 8: Verify relative paths are correct for deeper nesting
grep -q 'packages_core.*path.*../../packages/core' apps/api/pyproject.toml

# Step 9: Test project discovery finds all nested projects
python3 scripts/discover-projects.py | grep -q 'packages-core'
python3 scripts/discover-projects.py | grep -q 'packages-utils'
python3 scripts/discover-projects.py | grep -q 'apps-api'

# Step 10: Run setup and tests
just setup
just test

# Step 11: Test module access with nested names
just packages-core::test
just packages-utils::test
just apps-api::test

# Step 12: Validate
just validate
```

**Expected Results:**
- Nested directories created correctly
- Module names use hyphen-separated path components
- Relative paths in dependencies are correct for different nesting levels
- Project discovery finds all nested projects
- All justfile commands work correctly

**Cleanup:**
```bash
rm -rf /tmp/test-nested-monorepo
```

---

### 8.4 E2E Test Implementation

These E2E tests should be implemented as pytest fixtures and tests:

```python
# tests/e2e/test_monorepo_workflows.py
"""End-to-end tests for monorepo creation and management."""

import subprocess
import tempfile
from pathlib import Path

import pytest
import yaml


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def cookiecutters_path():
    """Get path to Cookiecutters repository."""
    # Assumes tests are run from within the Cookiecutters repo
    return Path(__file__).parent.parent.parent.parent


class TestPythonOnlyMonorepo:
    """E2E Test 1: Python-only monorepo."""

    def test_create_empty_monorepo(self, temp_dir, cookiecutters_path):
        """Test creating an empty monorepo."""
        monorepo_path = temp_dir / "python-monorepo"

        result = subprocess.run(
            [
                "monorepo-builder", "create-monorepo",
                str(monorepo_path),
                "--cookiecutter-path", str(cookiecutters_path),
            ],
            capture_output=True,
            text=True,
        )

        assert result.returncode == 0
        assert (monorepo_path / ".monorepo.yaml").exists()
        assert (monorepo_path / "justfile").exists()
        assert (monorepo_path / ".git").is_dir()

    def test_add_python_library(self, temp_dir, cookiecutters_path):
        """Test adding a Python library to the monorepo."""
        monorepo_path = temp_dir / "python-monorepo"

        # Create monorepo first
        subprocess.run(
            [
                "monorepo-builder", "create-monorepo",
                str(monorepo_path),
                "--cookiecutter-path", str(cookiecutters_path),
            ],
            check=True,
        )

        # Add project non-interactively (using config file)
        config = {
            "template": "simple-python-1",
            "path": "lib-core",
            "dependencies": [],
            "context": {
                "project_name": "lib-core",
                "package_name": "lib_core",
                "description": "Core library",
                "author": "Test Author",
            },
        }

        config_path = temp_dir / "add-project-config.yaml"
        with open(config_path, "w") as f:
            yaml.dump(config, f)

        result = subprocess.run(
            [
                "monorepo-builder", "add-project",
                str(monorepo_path),
                "--config", str(config_path),
            ],
            capture_output=True,
            text=True,
        )

        assert result.returncode == 0
        assert (monorepo_path / "lib-core" / "justfile").exists()
        assert (monorepo_path / "lib-core" / "pyproject.toml").exists()

    def test_dependency_order(self, temp_dir, cookiecutters_path):
        """Test that projects are processed in dependency order."""
        # ... implementation
        pass

    def test_just_commands_work(self, temp_dir, cookiecutters_path):
        """Test that just commands work correctly."""
        # ... implementation
        pass


class TestMixedLanguageMonorepo:
    """E2E Test 2: Mixed language monorepo."""

    def test_cpp_build_directory(self, temp_dir, cookiecutters_path):
        """Test that C++ projects use root-level build directory."""
        # ... implementation
        pass

    def test_cmake_dependencies(self, temp_dir, cookiecutters_path):
        """Test that CMake dependencies are correctly configured."""
        # ... implementation
        pass


class TestNestedProjectStructure:
    """E2E Test 3: Nested project structure."""

    def test_nested_paths(self, temp_dir, cookiecutters_path):
        """Test that nested paths are handled correctly."""
        # ... implementation
        pass

    def test_relative_dependencies(self, temp_dir, cookiecutters_path):
        """Test that relative paths in dependencies are correct."""
        # ... implementation
        pass
```

---

## Appendix A: File Templates

### A.1 Root README.md Template

```markdown
# {{ monorepo_name }}

A monorepo created with [cookiecutters-monorepo-builder](https://github.com/your-org/Cookiecutters).

## Quick Start

```bash
# Setup all projects
just setup

# Run tests
just test

# Validate all files
just validate
```

## Projects

| Project | Template | Description |
|---------|----------|-------------|
| {% for project in projects %} | | |
| {{ project.name }} | {{ project.template }} | {{ project.description }} |
| {% endfor %} | | |

## Adding a New Project

```bash
just add-project
```

## Available Commands

Run `just --list` to see all available commands.

### Monorepo-wide Commands

- `just setup` - Setup all projects in dependency order
- `just test` - Run tests in all projects
- `just format` - Format all files
- `just validate` - Run all validation hooks
- `just clean` - Clean all build artifacts
- `just add-project` - Add a new subproject

### Project-specific Commands

Access project commands using the module syntax:

```bash
just <project>::<action>

# Examples:
just lib-core::setup
just lib-core::test
just app-main::build
```
```

### A.2 .monorepo.yaml Template

```yaml
# Monorepo configuration
# Generated by cookiecutters-monorepo-builder
version: "1.0"
name: {{ monorepo_name }}
created_with: cookiecutters-monorepo-builder
created_at: "{{ timestamp }}"

projects: {}

environment:
  python_version: "3.12"
  use_spack: false
  use_mise: true
```

---

## Appendix B: Migration from Existing Monorepo-Builder

The existing `create` command will be deprecated in favor of `create-monorepo` + `add-project`. A migration path:

1. **Existing `create` command** - Keep for backward compatibility, add deprecation warning
2. **New `create-monorepo` command** - Creates empty monorepo
3. **New `add-project` command** - Adds subprojects interactively

Users can migrate by:
1. Creating a new empty monorepo with `create-monorepo`
2. Adding each subproject with `add-project`
3. Or using the existing `create` command (deprecated)
