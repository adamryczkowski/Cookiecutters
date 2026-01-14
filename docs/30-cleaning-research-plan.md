# Template Cleaning and Refactoring Plan

**Date:** 2025-01-12
**Status:** Draft

## Executive Summary

This document outlines a comprehensive plan to unify, refactor, and improve the cookiecutter templates in this repository. The goals are:

1. **Unify code patterns** across all templates
2. **Extract reusable components** to reduce duplication
3. **Isolate environment manager logic** (Spack, mise, mamba) into pluggable modules
4. **Support minimalistic templates** with optional features

---

## 1. Current State Analysis

### 1.1 Templates Inventory

| Template | Language/Stack | Env Tools | Dependency Format |
|----------|---------------|-----------|-------------------|
| `simple-python-1` | Python/Poetry | Spack | poetry |
| `simple-cpp23` | C++23/CMake/Conan | Spack | cmake |
| `simple-rust` | Rust/Cargo | Spack, mise | cargo |
| `bash` | Bash/BATS | none | none |
| `mcp-server-python` | Python/Poetry/FastMCP | Spack | poetry |
| `complex-python-1` | Python/Poetry (monorepo) | Spack | poetry |
| `flutter-cpp-ffi` | Flutter/Dart + C++ | Spack, mise | cmake |
| `nanobind-cpp23-poetry` | C++23 + Python bindings | Spack | cmake/poetry |
| `asciidoc-framework` | AsciiDoc/Ruby | Spack | none |
| `slidev-presentation` | Node.js/Slidev | Spack or mise | npm |

### 1.2 Identified Patterns and Differences

#### 1.2.1 Post-Generation Hooks (`hooks/post_gen_project.py`)

**Common patterns across all templates:**
- `is_monorepo_context()` function checking `MONOREPO_BUILDER=1`
- `run(cmd)` helper for subprocess execution
- Git initialization logic (skip in monorepo context)
- Logging to `.cookiecutter_postgen.log`
- "Next steps" reminder message

**Differences:**
- `ensure_trailing_newlines()` - present in some templates, not all
- `ensure_executable_scripts()` - different implementations
- Optional feature removal (e.g., `simple-rust` removes Spack files if `_use_spack=false`)
- Some templates run `poetry install` or `pre-commit install` automatically

#### 1.2.2 Justfile Patterns

**Common recipes across templates:**
- `setup` - install dependencies and hooks
- `test` - run tests
- `format` - run formatting hooks
- `validate` - run all pre-commit hooks
- `clean` - remove build artifacts
- `upgrade-prek-dependencies` / `update-prek` - update pre-commit hooks
- `upgrade-spack-dependencies` - update Spack environment
- `upgrade-dependencies` - aggregate upgrade recipe

**Differences:**
- Python templates use `poetry run` prefix
- C++ templates have complex build matrix logic (gcc/llvm × debug/release)
- Rust templates use `cargo` commands
- Some templates have `install-pipx` / `install-pipx-dependency` helpers

#### 1.2.3 Spack Integration (`scripts/spack-ensure.sh`)

**Common patterns:**
- `find_spack()` - locate existing Spack installation
- `install_spack()` - clone Spack to `~/.local/share/spack`
- `setup_spack_env()` - source Spack setup script
- `ensure_project_env()` - concretize and install
- `generate_activation_script()` - create `.spack-activate.sh`
- `is_environment_ready()` - fast path check

**Differences:**
- C++ template has additional compiler validation and `ensure_compilers()`
- Python template only checks for Python in view
- Rust template has separate `rust-ensure.sh` with mise fallback

#### 1.2.4 Pre-commit Configuration

**Common hooks across templates:**
- `pre-commit-hooks` (end-of-file-fixer, trailing-whitespace, etc.)
- `ripsecrets` for secret detection
- `shfmt` for shell formatting
- `markdownlint` for Markdown
- `yamlfix` + `yamllint` for YAML
- Local `shellcheck` hook
- Local `format-justfiles` hook

**Language-specific hooks:**
- Python: `ruff`, `ruff-format`, `poetry-check`, `pyright`
- C++: `cmake-format`, `cmake-lint`, `clang-format`, `cppcheck`, `clang-tidy`
- Rust: (uses cargo fmt/clippy directly in justfile)

---

## 2. Refactoring Goals

### 2.1 Goal 1: Unified Hook Library

Create a shared Python library for post-generation hooks that all templates can use.

**Location:** `scripts/cookiecutter-hooks/` (Python package)

**Benefits:**
- Single source of truth for common logic
- Easier testing and maintenance
- Consistent behavior across templates

### 2.2 Goal 2: Environment Manager Abstraction

Create a pluggable system for environment managers (Spack, mise, mamba).

**Benefits:**
- Easy to add new environment managers
- Templates can support multiple managers
- User chooses their preferred tool at generation time

### 2.3 Goal 3: Optional Features System

Implement a clean system for optional features that:
- Defaults to minimal output
- Allows users to opt-in to advanced features
- Removes unused files cleanly

### 2.4 Goal 4: Reusable Justfile Modules

Extract common justfile recipes into includable modules.

**Benefits:**
- Consistent recipe names and behavior
- Reduced duplication
- Easier updates

---

## 3. Proposed Architecture

### 3.1 Shared Hook Library

```
scripts/
└── cookiecutter-hooks/
    ├── pyproject.toml
    └── cookiecutter_hooks/
        ├── __init__.py
        ├── core.py              # run(), is_monorepo_context(), ensure_trailing_newlines()
        ├── git.py               # git_init(), ensure_executable_scripts()
        ├── logging.py           # PostGenLogger class
        ├── env_managers/
        │   ├── __init__.py
        │   ├── base.py          # AbstractEnvManager
        │   ├── spack.py         # SpackManager
        │   ├── mise.py          # MiseManager
        │   └── mamba.py         # MambaManager
        └── features.py          # OptionalFeature, remove_feature_files()
```

#### 3.1.1 Core Module API

```python
# cookiecutter_hooks/core.py

def is_monorepo_context() -> bool:
    """Check if running in monorepo-builder context."""

def run(cmd: list[str], env: dict[str, str] | None = None) -> tuple[int, str]:
    """Run a command and return (returncode, output)."""

def ensure_trailing_newlines(root: Path, files: list[str]) -> list[str]:
    """Ensure files have exactly one trailing newline. Returns list of modified files."""
```

#### 3.1.2 Environment Manager Abstraction

```python
# cookiecutter_hooks/env_managers/base.py

from abc import ABC, abstractmethod
from pathlib import Path

class EnvManager(ABC):
    """Abstract base class for environment managers."""

    name: str  # "spack", "mise", "mamba"

    @abstractmethod
    def is_available(self) -> bool:
        """Check if this manager is installed on the system."""

    @abstractmethod
    def is_environment_ready(self, project_dir: Path) -> bool:
        """Check if the project environment is fully set up."""

    @abstractmethod
    def setup_environment(self, project_dir: Path) -> bool:
        """Set up the project environment. Returns True on success."""

    @abstractmethod
    def generate_activation_script(self, project_dir: Path) -> Path:
        """Generate a shell script to activate the environment."""

    @abstractmethod
    def get_config_files(self) -> list[str]:
        """Return list of config files used by this manager (e.g., spack.yaml)."""

    @abstractmethod
    def get_ensure_script_template(self) -> str:
        """Return the bash script template for runtime environment setup."""
```

### 3.2 Optional Features System

#### 3.2.1 Feature Definition in `cookiecutter.json`

```json
{
  "project_name": "my-project",
  "_features": {
    "spack": {"default": false, "description": "Use Spack for environment management"},
    "mise": {"default": false, "description": "Use mise for tool version management"},
    "mamba": {"default": false, "description": "Use mamba for Python environment"},
    "pre_commit": {"default": true, "description": "Include pre-commit hooks"},
    "coverage": {"default": true, "description": "Include test coverage support"}
  },
  "use_spack": ["n", "y"],
  "use_mise": ["n", "y"],
  "use_mamba": ["n", "y"]
}
```

#### 3.2.2 Feature Removal in Post-Gen Hook

```python
# In post_gen_project.py
from cookiecutter_hooks.features import FeatureManager

features = FeatureManager(root=Path.cwd())

# Remove Spack files if not using Spack
if not features.is_enabled("spack"):
    features.remove_files([
        "spack.yaml",
        "scripts/spack-ensure.sh",
    ])

# Remove mise files if not using mise
if not features.is_enabled("mise"):
    features.remove_files([
        "mise.toml",
        ".mise.toml",
    ])
```

### 3.3 Justfile Module System

#### 3.3.1 Shared Justfile Modules

Create includable justfile modules that templates can import:

```
scripts/
└── justfile-modules/
    ├── python-poetry.just      # Poetry-based Python recipes
    ├── cpp-cmake.just          # CMake/Conan C++ recipes
    ├── rust-cargo.just         # Cargo Rust recipes
    ├── prek-hooks.just         # Pre-commit/prek recipes
    ├── spack-env.just          # Spack environment recipes
    ├── mise-env.just           # mise environment recipes
    └── common.just             # Shared utilities
```

#### 3.3.2 Module Inclusion Strategy

Since generated projects must be self-contained, the post-gen hook will:
1. Copy relevant justfile modules into the generated project
2. Or inline the module content into the main justfile

##### Option A: Copy modules (recommended for maintainability)

```
generated-project/
├── justfile
└── .justfile-modules/
    ├── prek-hooks.just
    └── spack-env.just
```

Main justfile:
```just
import '.justfile-modules/prek-hooks.just'
import '.justfile-modules/spack-env.just'

# Project-specific recipes...
```

##### Option B: Inline during generation

The post-gen hook reads module files and inlines them into the main justfile.

### 3.4 Runtime Ensure Scripts

For generated projects to be self-contained, they need runtime scripts for environment setup. These will be generated from templates:

```
scripts/
└── ensure-templates/
    ├── spack-ensure.sh.j2      # Jinja2 template for Spack ensure script
    ├── mise-ensure.sh.j2       # Jinja2 template for mise ensure script
    └── mamba-ensure.sh.j2      # Jinja2 template for mamba ensure script
```

The post-gen hook renders the appropriate template based on selected features.

---

## 4. Implementation Milestones

### Milestone 1: Shared Hook Library Foundation

**Objective:** Create the core hook library with basic utilities.

**Steps:**
1. Create `scripts/cookiecutter-hooks/` package structure
2. Implement `core.py` with `run()`, `is_monorepo_context()`, `ensure_trailing_newlines()`
3. Implement `git.py` with `git_init()`, `ensure_executable_scripts()`
4. Implement `logging.py` with `PostGenLogger`
5. Add unit tests for all functions
6. Update one template (`simple-python-1`) to use the library

**Tests:**
- Unit tests for each function in the library
- E2E test: Generate `simple-python-1` project and verify `.cookiecutter_postgen.log`

**Outcome:** Working hook library used by at least one template.

---

### Milestone 2: Environment Manager Abstraction

**Objective:** Create pluggable environment manager system.

**Steps:**
1. Implement `EnvManager` abstract base class
2. Implement `SpackManager` with full Spack support
3. Implement `MiseManager` with full mise support
4. Implement `MambaManager` with basic mamba support
5. Create ensure script templates (`spack-ensure.sh.j2`, etc.)
6. Add unit tests for each manager
7. Update `simple-rust` template to use the abstraction (it already supports both Spack and mise)

**Tests:**
- Unit tests for each manager class
- Integration test: Generate project with Spack, verify `spack.yaml` and `spack-ensure.sh`
- Integration test: Generate project with mise, verify `mise.toml`
- E2E test: Generate `simple-rust` with `use_spack=true`, run `just setup`
- E2E test: Generate `simple-rust` with `use_mise=true`, run `just setup`

**Outcome:** Environment managers are pluggable and testable.

---

### Milestone 3: Optional Features System

**Objective:** Implement clean optional feature support.

**Steps:**
1. Implement `FeatureManager` class in `features.py`
2. Define feature schema in `cookiecutter.json` for each template
3. Update post-gen hooks to use `FeatureManager`
4. Ensure minimal defaults (no Spack/mise by default for most templates)
5. Add tests for feature removal logic

**Tests:**
- Unit tests for `FeatureManager`
- E2E test: Generate `simple-python-1` with `use_spack=n`, verify no `spack.yaml`
- E2E test: Generate `simple-python-1` with `use_spack=y`, verify `spack.yaml` present
- E2E test: Generate `slidev-presentation` with `_use_spack=false`, verify only `mise.toml`

**Outcome:** Users can generate minimal projects without unwanted tooling.

---

### Milestone 4: Justfile Module System

**Objective:** Extract common justfile recipes into reusable modules.

**Steps:**
1. Create `scripts/justfile-modules/` directory
2. Extract common recipes into modules:
   - `common.just` - help, install-pipx, install-pipx-dependency
   - `prek-hooks.just` - install-hooks, format, validate, upgrade-prek-dependencies
   - `spack-env.just` - ensure-spack, upgrade-spack-dependencies
   - `mise-env.just` - ensure-mise
   - `python-poetry.just` - install-poetry, install-deps, test, package
   - `cpp-cmake.just` - cmake-configure, build, test-one, coverage-report
   - `rust-cargo.just` - build, test, lint, coverage
3. Update post-gen hooks to copy/inline modules
4. Update all templates to use modules
5. Add validation tests

**Tests:**
- Syntax validation for all justfile modules
- E2E test: Generate each template, run `just --list` to verify recipes
- E2E test: Generate `simple-python-1`, run `just setup && just test`

**Outcome:** Justfile recipes are consistent and maintainable.

---

### Milestone 5: Pre-commit Configuration Unification

**Objective:** Standardize pre-commit configurations.

**Steps:**
1. Create base pre-commit config fragments:
   - `precommit-base.yaml` - common hooks (pre-commit-hooks, ripsecrets)
   - `precommit-python.yaml` - Python hooks (ruff, pyright, poetry-check)
   - `precommit-cpp.yaml` - C++ hooks (cmake-format, clang-format, cppcheck)
   - `precommit-shell.yaml` - Shell hooks (shfmt, shellcheck)
   - `precommit-docs.yaml` - Documentation hooks (markdownlint, codespell)
2. Create script to merge fragments based on template type
3. Update templates to use merged configs
4. Ensure hook versions are consistent

**Tests:**
- Validate all pre-commit configs with `pre-commit validate-config`
- E2E test: Generate project, run `just validate`

**Outcome:** Consistent pre-commit configurations across all templates.

---

### Milestone 6: Mamba Support

**Objective:** Add mamba as an alternative to Spack for Python environments.

**Steps:**
1. Research mamba/micromamba best practices (web search required)
2. Implement `MambaManager` class
3. Create `mamba-ensure.sh.j2` template
4. Add `use_mamba` option to Python templates
5. Update justfile modules for mamba support
6. Add tests

**Tests:**
- Unit tests for `MambaManager`
- E2E test: Generate `simple-python-1` with `use_mamba=y`, run `just setup`

**Outcome:** Users can choose mamba for Python environment management.

---

### Milestone 7: Template Migration

**Objective:** Migrate all templates to use the new architecture.

**Steps:**
1. Update each template's `hooks/post_gen_project.py` to use shared library
2. Update each template's justfile to use modules
3. Update each template's `cookiecutter.json` with feature options
4. Update each template's pre-commit config
5. Run full E2E tests for each template

**Templates to migrate (in order):**
1. `simple-python-1` (simplest Python template)
2. `mcp-server-python` (similar to simple-python-1)
3. `simple-rust` (already has Spack/mise support)
4. `bash` (no environment managers)
5. `simple-cpp23` (complex Spack integration)
6. `slidev-presentation` (Spack/mise choice)
7. `asciidoc-framework` (Spack for Ruby)
8. `flutter-cpp-ffi` (Spack + mise hybrid)
9. `nanobind-cpp23-poetry` (complex hybrid)
10. `complex-python-1` (monorepo structure)

**Tests:**
- E2E test for each template: generate, setup, test, validate
- Regression tests comparing output with pre-refactor templates

**Outcome:** All templates use the unified architecture.

---

### Milestone 8: Documentation and Cleanup

**Objective:** Document the new architecture and clean up legacy code.

**Steps:**
1. Write developer documentation for the hook library
2. Write user documentation for feature options
3. Update template READMEs
4. Remove deprecated code
5. Add CI/CD tests for template generation

**Deliverables:**
- `docs/hook-library.md` - Developer guide for hook library
- `docs/environment-managers.md` - Guide for environment manager support
- `docs/optional-features.md` - User guide for feature options
- Updated `README.md` for each template

**Outcome:** Complete documentation and clean codebase.

---

## 5. Technical Decisions

### 5.1 Hook Library Distribution

**Decision:** The hook library will be vendored into generated projects.

**Rationale:**
- Generated projects must be self-contained
- No external dependencies for post-generation
- Simpler deployment

**Implementation:**
- Post-gen hook copies minimal required modules into generated project
- Or: Hook library is a dev dependency only, not shipped with generated projects

### 5.2 Justfile Module Strategy

**Decision:** Use justfile `import` with copied module files.

**Rationale:**
- Just 1.0+ supports `import` statement
- Modules are visible and editable by users
- Clear separation of concerns

**Alternative considered:** Inline modules during generation
- Rejected: Harder to maintain, larger justfiles

### 5.3 Default Environment Manager

**Decision:** No environment manager by default for most templates.

**Rationale:**
- Users prefer minimal templates
- Spack/mise/mamba are advanced features
- System Python/tools are sufficient for many use cases

**Exceptions:**
- `simple-cpp23`: Spack required for C++23 compiler support
- `flutter-cpp-ffi`: mise required for Flutter SDK management

### 5.4 Mamba vs Conda

**Decision:** Support mamba (micromamba) only, not conda.

**Rationale:**
- Mamba is faster and more reliable
- Micromamba is a single binary, easier to bootstrap
- Conda has licensing concerns for commercial use

---

## 6. Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Breaking existing templates | High | Comprehensive E2E tests, gradual migration |
| Hook library complexity | Medium | Keep API simple, good documentation |
| Justfile import compatibility | Low | Require just 1.0+, document requirement |
| Mamba integration issues | Medium | Research thoroughly, test on multiple platforms |

---

## 7. Success Criteria

1. **All templates pass E2E tests** - Generate, setup, test, validate
2. **Code duplication reduced by 50%+** - Measured by lines of code in hooks
3. **Consistent recipe names** - All templates have same core recipes
4. **Optional features work** - Users can generate minimal projects
5. **Mamba support functional** - Alternative to Spack for Python
6. **Documentation complete** - All new features documented

---

## 8. Timeline Estimate

| Milestone | Estimated Duration |
|-----------|-------------------|
| M1: Hook Library Foundation | 2-3 days |
| M2: Environment Manager Abstraction | 3-4 days |
| M3: Optional Features System | 2-3 days |
| M4: Justfile Module System | 3-4 days |
| M5: Pre-commit Unification | 2-3 days |
| M6: Mamba Support | 2-3 days |
| M7: Template Migration | 5-7 days |
| M8: Documentation | 2-3 days |
| **Total** | **21-30 days** |

---

## Appendix A: Code Duplication Analysis

### A.1 Duplicated Functions Across Hooks

| Function | Templates Using It |
|----------|-------------------|
| `is_monorepo_context()` | All 10 templates |
| `run(cmd)` | 9 templates |
| `ensure_trailing_newlines()` | 5 templates |
| `generate_activation_script()` | 4 templates |
| Git init logic | All 10 templates |
| Script chmod logic | 7 templates |

### A.2 Duplicated Justfile Recipes

| Recipe | Templates Using It |
|--------|-------------------|
| `install-pipx` | 4 templates |
| `install-pipx-dependency` | 4 templates |
| `format` (prek-based) | 8 templates |
| `validate` | All 10 templates |
| `upgrade-prek-dependencies` | All 10 templates |
| `upgrade-spack-dependencies` | 7 templates |

### A.3 Duplicated Shell Script Logic

| Logic | Scripts Using It |
|-------|-----------------|
| Spack find/install | 6 scripts |
| Activation script generation | 5 scripts |
| Color output helpers | 6 scripts |
| Version compatibility checks | 3 scripts |

---

## Appendix B: Environment Manager Comparison

| Feature | Spack | mise | mamba |
|---------|-------|------|-------|
| Python versions | ✓ | ✓ | ✓ |
| C++ compilers | ✓ | ✗ | ✗ |
| Rust toolchain | ✓ | ✓ | ✗ |
| Node.js | ✓ | ✓ | ✓ |
| Ruby | ✓ | ✓ | ✓ |
| Binary packages | ✓ (buildcache) | ✓ | ✓ |
| Source builds | ✓ | ✗ | ✗ |
| HPC support | ✓ | ✗ | ✗ |
| Speed | Slow (first run) | Fast | Fast |
| Disk usage | High | Low | Medium |

**Recommendation by template type:**
- Python-only: mise or mamba
- C++: Spack (required for modern compilers)
- Rust: mise (simpler) or Spack (if HPC)
- Node.js: mise
- Mixed C++/Python: Spack

---

## Appendix C: Feature Matrix by Template

| Template | Spack | mise | mamba | pre-commit | coverage |
|----------|-------|------|-------|------------|----------|
| simple-python-1 | opt | - | opt | ✓ | ✓ |
| simple-cpp23 | req | - | - | ✓ | ✓ |
| simple-rust | opt | opt | - | ✓ | ✓ |
| bash | - | - | - | ✓ | - |
| mcp-server-python | opt | - | opt | ✓ | ✓ |
| complex-python-1 | opt | - | opt | ✓ | ✓ |
| flutter-cpp-ffi | req | req | - | ✓ | - |
| nanobind-cpp23-poetry | req | - | - | ✓ | ✓ |
| asciidoc-framework | opt | - | - | ✓ | - |
| slidev-presentation | opt | opt | - | ✓ | - |

Legend: req = required, opt = optional, - = not applicable
