# Monorepo Builder Research

## Overview

This document outlines the research findings for implementing a monorepo builder in the Cookiecutters repository. The monorepo builder will allow users to combine multiple project templates into a single, coherent monorepo with shared instrumentation while maintaining significant independence between projects.

**Research Date:** January 8, 2025

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Requirements Analysis](#requirements-analysis)
3. [Existing Monorepo Tools](#existing-monorepo-tools)
4. [Prek Workspace Mode](#prek-workspace-mode)
5. [Justfile Import and Module System](#justfile-import-and-module-system)
6. [Cookie Composer](#cookie-composer)
7. [Existing Template Patterns](#existing-template-patterns)
8. [Proposed Architecture](#proposed-architecture)
9. [Implementation Plan](#implementation-plan)
10. [Dependency Enforcement Strategy](#dependency-enforcement-strategy)
11. [Open Questions](#open-questions)
12. [Sources](#sources)

---

## Executive Summary

The monorepo builder will leverage several key technologies:

1. **Prek Workspace Mode**: Native monorepo support with automatic discovery of `.pre-commit-config.yaml` files in subdirectories, project isolation via `orphan: true`, and execution order from deepest to shallowest.

2. **Justfile Imports and Modules**: Just supports both `import` statements for including shared recipes and `mod` statements for creating submodules, enabling hierarchical command organization.

3. **Cookie Composer**: A Python tool that builds on cookiecutter to generate projects from multiple templates, allowing layered composition.

4. **Custom Python Script**: A new script in the Cookiecutters repository that orchestrates the monorepo creation process interactively.

---

## Requirements Analysis

### Core Features

| Feature | Description | Priority |
|---------|-------------|----------|
| Interactive monorepo creation | Just action to create monorepo with prompts for location, name, etc. | High |
| Template selection | Select from available templates (excluding complex-python-1) | High |
| Subproject configuration | Specify relative paths, names, slugs for each subproject | High |
| Configuration adjustment | Adjust pyproject.toml, justfile, pre-commit config for monorepo | High |
| Shared instrumentation | Root-level just commands, prek hooks | High |
| Dependency specification | Define dependencies between subprojects | High |
| Environment manager setup | Configure poetry, Spack, mise-en-place at root level | Medium |
| Shared justfile recipes | Move common functionality to root scripts folder | Medium |
| Hierarchical .gitignore | Set up .gitignore at appropriate levels | Medium |
| Add to existing monorepo | Add new templates to existing monorepo (stretch goal) | Low |

### Available Templates

Templates that can be included in a monorepo:

- `simple-python-1` - Simple Python project with poetry
- `mcp-server-python` - MCP server Python project
- `simple-cpp23` - C++23 project with CMake
- `nanobind-cpp23-poetry` - C++23 with Python bindings
- `flutter-cpp-ffi` - Flutter with C++ FFI
- `bash` - Bash script project
- `asciidoc-framework` - AsciiDoc documentation project
- `slidev-presentation` - Slidev presentation project

**Excluded:** `complex-python-1` (already a monorepo template)

---

## Existing Monorepo Tools

### Overview of Major Tools

| Tool | Language Focus | Key Features | Relevance |
|------|---------------|--------------|-----------|
| **Nx** | JavaScript/TypeScript | Advanced task orchestration, distributed execution, intelligent caching | Low - JS-focused |
| **Turborepo** | JavaScript/TypeScript | Fast builds, remote caching, Vercel integration | Low - JS-focused |
| **Bazel** | Multi-language | Reproducible builds, incremental builds, scalable | Medium - complex setup |
| **Pants** | Python, Go, Java | Fine-grained dependency management, Python-first | Medium - good Python support |
| **Lerna** | JavaScript | Multi-package management, versioning | Low - JS-focused |
| **Rush** | JavaScript | Scalable build orchestration | Low - JS-focused |

### Recommendation

For our use case (primarily Python, C++, and mixed projects), we should **not adopt a heavy monorepo tool** like Nx or Bazel. Instead, we should leverage:

1. **Prek's native workspace mode** for pre-commit hooks
2. **Just's import/module system** for task orchestration
3. **Custom Python scripts** for monorepo-specific operations

This approach:
- Keeps the toolchain lightweight
- Maintains compatibility with existing templates
- Avoids introducing new complex dependencies

---

## Prek Workspace Mode

Prek (the pre-commit replacement we're migrating to) has built-in workspace mode that is ideal for monorepos.

### Key Features

1. **Automatic Discovery**: Prek automatically discovers all `.pre-commit-config.yaml` files in subdirectories when run from the workspace root.

2. **Project Isolation**: Each directory with a `.pre-commit-config.yaml` is treated as a separate project.

3. **Execution Order**: Projects are executed from deepest to shallowest, ensuring specific configurations take precedence.

4. **File Visibility Constraints**: Each project can only see and process files within its own directory tree.

5. **Orphan Mode**: Setting `orphan: true` in a project's config prevents parent projects from processing its files.

### Workspace Structure Example

```
my-monorepo/
├── .pre-commit-config.yaml    # Workspace root config
├── .git/
├── lib-core/
│   └── .pre-commit-config.yaml  # Nested project
├── app-frontend/
│   └── .pre-commit-config.yaml  # Nested project
└── app-backend/
    └── .pre-commit-config.yaml  # Nested project
```

### Dependency Enforcement in Prek

**Important Finding**: Prek does not have built-in dependency ordering between subprojects. However, we can implement dependency-aware execution through:

1. **Custom justfile recipes** that run prek in dependency order
2. **GitHub Actions `paths` triggers** that include dependency paths (as shown in Tweag's Python monorepo example)
3. **Orphan mode** to prevent parent configs from processing subproject files

### Selector Syntax for Targeting Projects

```bash
# Run all hooks from a specific project
prek run frontend/

# Run specific hook from specific project
prek run frontend:lint

# Skip specific projects
prek run --skip tests/

# Run hooks in dependency order (custom script needed)
just validate-with-deps
```

### Configuration Example

Root `.pre-commit-config.yaml`:
```yaml
fail_fast: false
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: end-of-file-fixer
      - id: trailing-whitespace
      - id: check-yaml
```

Subproject `.pre-commit-config.yaml` (with orphan mode):
```yaml
orphan: true  # Files in this project won't be processed by parent
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.14.10
    hooks:
      - id: ruff
      - id: ruff-format
```

---

## Justfile Import and Module System

Just provides two mechanisms for organizing recipes across files:

### Imports

The `import` statement includes the contents of another justfile:

```just
import 'scripts/common.just'

# Local recipe that uses imported recipes
build: common-setup
    @echo "Building..."
```

Key characteristics:
- Imported recipes are merged into the current namespace
- Paths are relative to the importing justfile
- Supports optional imports with `import?`
- Multiple files can import the same shared file

### Modules

The `mod` statement creates namespaced submodules:

```just
mod frontend
mod backend

# Call submodule recipes
all: (frontend::build) (backend::build)
```

Key characteristics:
- Recipes run in the submodule's directory by default
- Recipes are namespaced (e.g., `frontend::build`)
- Can specify custom paths: `mod frontend 'apps/frontend'`
- Supports optional modules with `mod?`

### Recommended Pattern for Monorepo

```
monorepo/
├── justfile                    # Root justfile with imports and modules
├── scripts/
│   └── common.just             # Shared recipes (imported)
├── lib-core/
│   └── justfile                # Subproject justfile (module)
└── app-main/
    └── justfile                # Subproject justfile (module)
```

Root justfile:
```just
# Import shared recipes
import 'scripts/common.just'

# Declare subproject modules
mod lib-core
mod app-main

# Monorepo-wide commands
setup: lib-core::setup app-main::setup
    @echo "All projects set up"

validate:
    prek run --all-files

# Run tests in dependency order
test: lib-core::test app-main::test
```

---

## Cookie Composer

Cookie Composer is a Python tool that extends cookiecutter to support composing projects from multiple templates.

### Key Features

1. **Layered Composition**: Build projects from multiple cookiecutter templates
2. **Context Overrides**: Override template defaults in composition file
3. **Template Updates**: Apply template updates to generated projects

### Installation

```bash
pipx install cookie-composer
```

### Composition File Format

```yaml
# composition.yaml
template: base-project
context:
  project_name: my-monorepo
---
template: python-lib
context:
  package_name: core_lib
---
template: python-app
context:
  package_name: main_app
  depends_on: core_lib
```

### Relevance to Monorepo Builder

Cookie Composer could be used as an alternative approach, but for our use case, a **custom Python script** is more appropriate because:

1. We need interactive prompts with complex logic
2. We need to modify generated files post-creation
3. We need to handle dependencies between subprojects
4. We need to merge/adjust configuration files

However, we can study Cookie Composer's approach for inspiration.

---

## Existing Template Patterns

### Common Justfile Patterns

All templates share these common patterns:

1. **Shell configuration**: `set shell := ["bash", "-euo", "pipefail", "-c"]`
2. **Private helper recipes**: `[private]` attribute for internal recipes
3. **Tool installation**: `install-pipx`, `install-poetry`, `install-pipx-dependency`
4. **Dependency installation**: `install-deps` recipe
5. **Hook installation**: `install-hooks` recipe
6. **Setup recipe**: `setup: install-deps install-hooks`
7. **Format recipe**: Runs formatting hooks via prek
8. **Validate recipe**: Runs all prek hooks
9. **Upgrade recipes**: `upgrade-prek-dependencies`, `upgrade-pip-dependencies`

### Common Pre-commit Hooks

All templates use similar pre-commit hooks:

- `pre-commit-hooks` (end-of-file-fixer, trailing-whitespace, etc.)
- `ruff-pre-commit` (Python linting/formatting)
- `shfmt` (Shell formatting)
- `markdownlint-cli` (Markdown linting)
- `taplo-pre-commit` (TOML formatting)
- `yamlfix` (YAML formatting)
- `codespell` / `typos` (Spell checking)

### Complex-Python-1 Monorepo Pattern

The existing `complex-python-1` template demonstrates a monorepo pattern:

1. **Root justfile** with loops over subprojects
2. **Shared justfile** (`justfile-common-subproject.just`) symlinked to subprojects
3. **Single `.pre-commit-config.yaml`** at root with project-specific hooks
4. **Subproject-specific pyright hooks** with `files` patterns

---

## Proposed Architecture

### Directory Structure

```
generated-monorepo/
├── .git/
├── .gitignore                      # Root gitignore
├── .pre-commit-config.yaml         # Root prek config
├── .prekignore                     # Exclude patterns for prek discovery
├── justfile                        # Root justfile
├── README.md
├── scripts/
│   └── common.just                 # Shared justfile recipes
├── .monorepo.yaml                  # Monorepo metadata (dependencies, etc.)
├── lib-core/                       # Example subproject
│   ├── .gitignore
│   ├── .pre-commit-config.yaml     # Subproject prek config (orphan: true)
│   ├── justfile                    # Subproject justfile
│   ├── pyproject.toml
│   └── ...
└── app-main/                       # Example subproject
    ├── .gitignore
    ├── .pre-commit-config.yaml
    ├── justfile
    ├── pyproject.toml
    └── ...
```

### Monorepo Metadata File

A new `.monorepo.yaml` file to track monorepo configuration:

```yaml
# .monorepo.yaml
version: "1.0"
name: my-monorepo
created_with: cookiecutters-monorepo-builder

projects:
  lib-core:
    template: simple-python-1
    path: lib-core
    dependencies: []

  app-main:
    template: simple-python-1
    path: app-main
    dependencies:
      - lib-core

environment:
  python_version: "3.12"
  use_spack: false
  use_mise: true
```

### Root Justfile Design

```just
set shell := ["bash", "-euo", "pipefail", "-c"]

# Import shared recipes
import 'scripts/common.just'

# Declare subproject modules
mod lib-core
mod app-main

# === Monorepo-wide commands ===

# Show help
[private]
help:
    just --list

# Setup all projects in dependency order
setup:
    #!/usr/bin/env bash
    set -euo pipefail
    # Read dependency order from .monorepo.yaml
    for project in $(just _get-ordered-projects); do
      echo "==> Setting up $project"
      just "${project}::setup"
    done

# Run tests in dependency order
test:
    #!/usr/bin/env bash
    set -euo pipefail
    for project in $(just _get-ordered-projects); do
      echo "==> Testing $project"
      just "${project}::test"
    done

# Run formatting on all files
format:
    prek run --all-files end-of-file-fixer trailing-whitespace ruff ruff-format

# Validate all projects
validate: format
    prek run --all-files

# Get projects in dependency order (topological sort)
[private]
_get-ordered-projects:
    #!/usr/bin/env python3
    import yaml
    with open('.monorepo.yaml') as f:
        config = yaml.safe_load(f)
    # Simple topological sort
    projects = config['projects']
    ordered = []
    remaining = set(projects.keys())
    while remaining:
        for name in list(remaining):
            deps = set(projects[name].get('dependencies', []))
            if deps.issubset(set(ordered)):
                ordered.append(name)
                remaining.remove(name)
                break
    print(' '.join(ordered))
```

---

## Implementation Plan

### Phase 1: Core Infrastructure

1. **Create monorepo template skeleton**
   - Root justfile with import/module support
   - Root `.pre-commit-config.yaml` with common hooks
   - `scripts/common.just` with shared recipes
   - `.monorepo.yaml` schema and parser

2. **Create monorepo builder script**
   - Interactive prompts for monorepo location and name
   - Template selection interface
   - Subproject configuration (path, name, slug)
   - Dependency specification

### Phase 2: Template Integration

3. **Modify template generation**
   - Generate templates into subproject directories
   - Adjust `pyproject.toml` for monorepo context
   - Adjust justfiles to work as modules
   - Set up `.pre-commit-config.yaml` with `orphan: true`

4. **Shared instrumentation**
   - Extract common justfile recipes to `scripts/common.just`
   - Create root-level setup, test, validate commands
   - Configure prek workspace mode

### Phase 3: Dependency Management

5. **Implement dependency ordering**
   - Topological sort for project ordering
   - Dependency-aware test execution
   - Dependency-aware prek execution (via custom script)

6. **Environment manager setup**
   - Root-level poetry configuration
   - Optional Spack environment at root
   - mise-en-place configuration

### Phase 4: Polish and Stretch Goals

7. **Hierarchical configuration**
   - Set up `.gitignore` at appropriate levels
   - IDE configuration files (`.vscode/`, etc.)
   - EditorConfig at root

8. **Add-to-existing feature** (stretch goal)
   - Detect existing monorepo structure
   - Add new subproject with proper configuration
   - Update `.monorepo.yaml` and root justfile

---

## Dependency Enforcement Strategy

### For Tests

Use justfile to run tests in dependency order:

```just
test:
    #!/usr/bin/env bash
    set -euo pipefail
    # lib-core has no dependencies, run first
    just lib-core::test
    # app-main depends on lib-core, run after
    just app-main::test
```

### For Pre-commit/Prek Hooks

Prek doesn't have native dependency ordering, but we can:

1. **Use orphan mode** to isolate projects
2. **Run prek per-project** in dependency order via justfile
3. **Use GitHub Actions paths triggers** to include dependency paths

Example CI workflow (following Tweag pattern):

```yaml
name: CI app-main
on:
  pull_request:
    paths:
      - "lib-core/**"      # Dependency
      - "app-main/**"      # This project
      - ".pre-commit-config.yaml"
jobs:
  test:
    runs-on: ubuntu-22.04
    steps:
      - uses: actions/checkout@v4
      - name: Run tests
        run: |
          just lib-core::setup
          just app-main::setup
          just app-main::test
```

### For Build Order

Similar to tests, use justfile with dependency ordering:

```just
build:
    #!/usr/bin/env bash
    set -euo pipefail
    for project in $(just _get-ordered-projects); do
      echo "==> Building $project"
      just "${project}::build"
    done
```

---

## Open Questions

1. **Poetry workspace support**: Should we use Poetry's upcoming workspace feature (if available) or keep separate `pyproject.toml` files?

2. **Shared dependencies**: How to handle shared Python dependencies across subprojects? Options:
   - Separate virtualenvs per subproject (current approach)
   - Single shared virtualenv at root
   - Poetry workspaces

3. **Cross-project imports**: How to handle Python imports between subprojects?
   - Editable installs (`pip install -e ../lib-core`)
   - Path manipulation
   - Proper packaging

4. **Template versioning**: How to track which template version was used for each subproject?

5. **Partial updates**: How to update a single subproject's template without affecting others?

---

## Sources

### Prek Documentation

1. **Prek Official Documentation**: https://prek.j178.dev/
2. **Prek Workspace Mode**: https://prek.j178.dev/workspace/
3. **Prek GitHub Repository**: https://github.com/j178/prek

### Just Documentation

4. **Just Programmer's Manual - Imports**: https://just.systems/man/en/imports.html
5. **Just Programmer's Manual - Modules**: https://just.systems/man/en/modules1190.html
6. **Just GitHub Repository**: https://github.com/casey/just

### Monorepo Tools

7. **Graphite - Monorepo Tools Comparison**: https://graphite.com/guides/monorepo-tools-a-comprehensive-comparison
8. **Tweag - Python Monorepo Example Part 2**: https://tweag.io/blog/2023-07-13-python-monorepo-2/
9. **Tweag Python Monorepo GitHub Template**: https://github.com/tweag/python-monorepo-example

### Cookie Composer

10. **Cookie Composer GitHub**: https://github.com/callowayproject/cookie-composer
11. **Cookie Composer Documentation**: https://callowayproject.github.io/cookie-composer/

### Additional Resources

12. **Medium - About pre-commit when working with monorepos**: https://medium.com/@david.danier/about-pre-commit-when-working-with-monorepos-8d9aaa23ab08
13. **DEV Community - Turborepo vs Lerna vs Nx**: https://dev.to/werliton/monorepo-demystified-turborepo-vs-lerna-vs-nx-which-one-should-you-choose-3aeh
14. **Aviator - Top 5 Monorepo Tools for 2025**: https://www.aviator.co/blog/monorepo-tools/

---

## Appendix: Template Compatibility Matrix

| Template | Python | C++ | Node.js | Poetry | Spack | Mise | Pre-commit |
|----------|--------|-----|---------|--------|-------|------|------------|
| simple-python-1 | ✓ | | | ✓ | ✓ | | ✓ |
| mcp-server-python | ✓ | | | ✓ | | | ✓ |
| simple-cpp23 | | ✓ | | | ✓ | | ✓ |
| nanobind-cpp23-poetry | ✓ | ✓ | | ✓ | ✓ | | ✓ |
| flutter-cpp-ffi | | ✓ | | | | ✓ | ✓ |
| bash | | | | | | | ✓ |
| asciidoc-framework | | | | | ✓ | | ✓ |
| slidev-presentation | | | ✓ | | ✓ | ✓ | ✓ |

This matrix helps determine which environment managers need to be configured at the monorepo root level based on the selected templates.
