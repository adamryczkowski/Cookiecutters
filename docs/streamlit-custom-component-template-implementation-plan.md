# Streamlit Custom Component Template Implementation Plan

**Date:** 15th January 2026
**Author:** Implementation Team
**Status:** Draft
**Specification:** `/home/adam/tmp/streamlit/docs/custom-streamlit-component-template-specs.md`

---

## Executive Summary

This document outlines the implementation plan for a new cookiecutter template for custom Streamlit **V2** components. The template will integrate with the existing Cookiecutters framework, supporting Spack, mise, mamba, and the monorepo-builder.

> **Important:** This template uses the **Streamlit Component V2 API**, which provides bidirectional communication, is not sandboxed (can interact with the main document), and uses a simpler registration pattern than V1.

### Key Goals

1. Create a production-ready template for Streamlit **V2** custom components
2. Integrate seamlessly with existing toolchain (Spack, mise, mamba, Poetry)
3. Support monorepo integration via monorepo-builder
4. Minimize code duplication using symlinks (converted to copies on generation)
5. Enforce best practices for code quality, testing, and maintainability
6. Add template validation to main repository pre-commit checks

---

## 1. Version Corrections from Web Research

> **Important:** The specification document contains outdated version information. The following corrections are based on web research conducted on January 15, 2026.

| Item | Spec Version | Current Version (Jan 2026) | Notes |
|------|--------------|---------------------------|-------|
| Streamlit | `>=1.40.0` | `>=1.53.0` | Latest: 1.53.0 (Jan 14, 2026) |
| Component Library | `streamlit-component-lib` (V1) | `@streamlit/component-v2-lib` | **V2 API** - different package |
| Vite | `^6.0.0` | `^6.4.1` | Minor update |
| TypeScript | `^5.7.0` | `^5.8.3` | Minor update |
| React | `^18.3.1` | `^18.3.1` | Correct |
| Python | `>=3.11` | `>=3.11,<3.14` | Streamlit supports 3.9-3.13 |
| @vitejs/plugin-react | `^5.1.0` | `@vitejs/plugin-react-swc: ^3.9.0` | Official uses SWC variant |

### Sources Used

1. https://docs.streamlit.io/develop/api-reference/custom-components/st.components.v2.component
2. https://docs.streamlit.io/develop/api-reference/custom-components/component-v2-lib
3. https://github.com/streamlit/component-template (templates/v2/template)
4. https://docs.streamlit.io/develop/quick-reference/release-notes

---

## 1.1 V2 Component API Overview

The V2 Component API differs significantly from V1:

### Key Differences from V1

| Feature | V1 API | V2 API |
|---------|--------|--------|
| Registration | `st.components.v1.declare_component()` | `st.components.v2.component()` |
| Sandboxing | Sandboxed in iframe | **Not sandboxed** - can interact with main document |
| Data passing | `args` dict | `data` dict |
| Return value | Single value via `Streamlit.setComponentValue()` | Multiple values via `on_<field>_change` callbacks |
| Frontend lib | `streamlit-component-lib` | `@streamlit/component-v2-lib` |
| Asset loading | URL-based | File path/glob patterns (`js=`, `html=`, `css=`) |

### V2 Python API Pattern

```python
import streamlit as st

# Register the component
_component = st.components.v2.component(
    "my-component",
    js="index-*.js",  # Glob pattern for built JS
    html='<div class="react-root"></div>',  # React mount point
)

# Wrapper function for user-friendly API
def my_component(name: str, key: str | None = None) -> int:
    """Create a new instance of my_component."""
    result = _component(
        name=name,
        key=key,
        default={"num_clicks": 0},
        data={"name": name},
        on_num_clicks_change=lambda x: x,  # Callback for state changes
    )
    return result.num_clicks
```

### V2 Frontend API Pattern

```typescript
import { Streamlit } from "@streamlit/component-v2-lib";

export default function(component: Streamlit.BidiComponent) {
  const { setTriggerValue, data } = component;

  // Access data passed from Python
  const name = data.name;

  // Send value back to Python
  setTriggerValue("num_clicks", clickCount);
}
```

---

## 2. Template Structure

### 2.1 Directory Layout

```
templates/streamlit-component/
├── cookiecutter.json                    # Cookiecutter variables
├── template-meta.toml                   # Monorepo compatibility metadata
├── hooks/
│   ├── pre_gen_project.py              # Pre-generation validation
│   └── post_gen_project.py             # Post-generation setup
└── {{cookiecutter.project_slug}}/
    ├── .github/
    │   └── workflows/
    │       ├── ci.yml                   # CI pipeline
    │       └── release.yml              # Release automation
    ├── .pre-commit-config.yaml          # Pre-commit hooks (symlink → copy)
    ├── .gitignore
    ├── justfile                         # Development commands
    ├── README.md
    ├── pyproject.toml                   # Root project config (Poetry)
    ├── spack.yaml                       # Spack environment (optional)
    ├── environment.yml                  # mamba environment (optional)
    ├── mise.toml                        # mise config for Node.js (optional)
    │
    ├── {{cookiecutter.package_name}}/   # Python package
    │   ├── __init__.py
    │   ├── py.typed
    │   ├── component.py
    │   └── frontend/                    # Built frontend (generated)
    │       └── .gitkeep
    │
    ├── frontend/                        # Frontend source
    │   ├── package.json
    │   ├── tsconfig.json
    │   ├── vite.config.ts
    │   ├── vitest.config.ts
    │   ├── eslint.config.js             # ESLint flat config (v9+)
    │   ├── .prettierrc
    │   ├── index.html
    │   └── src/
    │       ├── index.tsx
    │       ├── CounterButton.tsx
    │       ├── CounterButton.test.tsx
    │       ├── styled-components.ts
    │       ├── types.ts
    │       ├── animations.ts
    │       ├── animations.test.ts
    │       └── test/
    │           ├── setup.ts
    │           └── test-utils.tsx
    │
    ├── tests/                           # Python tests
    │   ├── __init__.py
    │   ├── conftest.py
    │   ├── unit/
    │   │   └── test_component.py
    │   └── integration/
    │       └── test_integration.py
    │
    ├── e2e_playwright/                  # E2E tests
    │   ├── conftest.py
    │   ├── test_counter_button.py
    │   └── shared/
    │       └── component_utils.py
    │
    ├── visual_tests/                    # Visual testing (optional)
    │   ├── conftest.py
    │   ├── test_visual.py
    │   ├── baselines/
    │   │   └── .gitkeep
    │   └── screenshots/
    │       └── .gitkeep
    │
    ├── animation_tests/                 # Animation testing (optional)
    │   ├── conftest.py
    │   ├── test_animation.py
    │   ├── frames/
    │   │   └── .gitkeep
    │   └── reports/
    │       └── .gitkeep
    │
    ├── scripts/
    │   ├── spack-ensure.sh              # Spack bootstrap (symlink → copy)
    │   ├── mamba-ensure.sh              # mamba bootstrap (symlink → copy)
    │   ├── mise-ensure.sh               # mise bootstrap (symlink → copy)
    │   ├── capture_animation_frames.py
    │   ├── compare_screenshots.py
    │   └── dev_server.py
    │
    ├── .justfile-modules/               # Justfile modules (symlinks → copies)
    │   ├── common.just
    │   ├── prek-hooks.just
    │   ├── python-poetry.just
    │   ├── spack-env.just               # Optional
    │   ├── mamba-env.just               # Optional
    │   └── mise-env.just                # Optional
    │
    └── example_app/
        └── app.py
```

### 2.2 Symlink Strategy

Following the pattern established by other templates, the following files will be symlinks in the template that are converted to regular files during generation:

| Symlink Target | Source Location |
|----------------|-----------------|
| `scripts/spack-ensure.sh` | `scripts/shared/spack-ensure.sh` |
| `scripts/mamba-ensure.sh` | `scripts/shared/mamba-ensure.sh` |
| `scripts/mise-ensure.sh` | `scripts/shared/mise-ensure.sh` |
| `.justfile-modules/*.just` | `scripts/justfile-modules/*.just` |

The `post_gen_project.py` hook will:
1. Detect if running in monorepo context (`MONOREPO_BUILDER=1`)
2. If standalone: convert symlinks to copies
3. If monorepo: retain symlinks pointing to shared location

---

## 3. Cookiecutter Variables

### 3.1 cookiecutter.json

```json
{
  "project_name": "My Streamlit Component",
  "_project_slug": "{{ cookiecutter.project_name | lower | replace(' ', '-') | replace('_', '-') }}",
  "package_name": "{{ cookiecutter._project_slug | replace('-', '_') }}",
  "project_description": "A custom Streamlit component",
  "author_name": "Your Name",
  "author_email": "your.email@example.com",
  "github_username": "yourusername",
  "_python_version": "3.12",
  "_node_version": "22",
  "_use_spack": ["n", "y"],
  "_use_mamba": ["n", "y"],
  "_use_mise": ["y", "n"],
  "include_visual_tests": ["y", "n"],
  "include_animation_tests": ["y", "n"]
}
```

> **Note on Streamlit version:** The template does not pin a specific Streamlit version. Instead, the `post_gen_project.py` hook queries PyPI at generation time to determine the latest stable version and uses `>=LATEST_VERSION` as the dependency constraint. This ensures generated projects always start with the most recent stable release.
>
> **Note on Emotion:** Emotion (`@emotion/react`, `@emotion/styled`) is always included as the CSS-in-JS solution. It provides type-safe, performant styling that integrates well with React and TypeScript.

### 3.2 Variable Descriptions

| Variable | Type | Description |
|----------|------|-------------|
| `project_name` | User input | Human-readable project name |
| `_project_slug` | Derived | URL/directory-safe name |
| `package_name` | Derived | Python package name (underscores) |
| `_python_version` | Private | Python version (set by version-discovery) |
| `_node_version` | Private | Node.js version for mise |
| `_use_spack` | Private | Enable Spack environment management |
| `_use_mamba` | Private | Enable mamba environment management |
| `_use_mise` | Private | Enable mise for Node.js management |
| `include_visual_tests` | Feature | Include visual regression testing (default: yes) |
| `include_animation_tests` | Feature | Include animation testing (default: yes) |

---

## 4. Environment Manager Integration

### 4.1 Spack Configuration

When `_use_spack=y`, include `spack.yaml`:

```yaml
spack:
  specs:
    - python@{{ cookiecutter._python_version }}
    - node-js@{{ cookiecutter._node_version }}
  view: true
  concretizer:
    unify: true
    reuse: true
```

### 4.2 mise Configuration

When `_use_mise=y` (default), include `mise.toml`:

```toml
[tools]
node = "{{ cookiecutter._node_version }}"

[env]
NODE_ENV = "development"
```

### 4.3 mamba Configuration

When `_use_mamba=y`, include `environment.yml`:

```yaml
name: {{ cookiecutter._project_slug }}
channels:
  - conda-forge
dependencies:
  - python={{ cookiecutter._python_version }}
  - pip
  - pip:
      - poetry
```

### 4.4 Environment Manager Selection Logic

The template should guide users to select appropriate environment managers:

| Scenario | Recommended |
|----------|-------------|
| Python-only development | mamba or system Python |
| Need specific Node.js version | mise (default) |
| HPC/complex dependencies | Spack |
| Monorepo with mixed projects | Spack (unified environment) |

---

## 5. Monorepo Compatibility

### 5.1 template-meta.toml

```toml
[template]
is_monorepo_template = false
dependency_format = "poetry"

[environment]
tools = ["spack", "mise"]

[environment.spack]
categories = ["python", "nodejs"]

[environment.mise]
categories = ["node"]

[tools.python]
version_constraint = ">=3.11,<3.14"

[tools.node]
version_constraint = ">=20"
```

### 5.2 Monorepo Integration Points

1. **Template Discovery**: Add to `_TEMPLATE_METADATA` in `scripts/monorepo-builder/monorepo_builder/templates/discovery.py`
2. **Category**: `TemplateCategory.MIXED` (Python + JavaScript/TypeScript)
3. **Dependency Format**: `poetry` for inter-project Python dependencies

### 5.3 Post-Generation Hook Monorepo Awareness

```python
def is_monorepo_context() -> bool:
    """Check if running in monorepo-builder context."""
    return os.environ.get("MONOREPO_BUILDER") == "1"

def handle_symlinks(root: Path) -> list[str]:
    """Convert symlinks to copies in standalone mode."""
    if is_monorepo_context():
        return ["Symlinks retained (monorepo context)"]

    messages = []
    for symlink in root.rglob("*"):
        if symlink.is_symlink():
            target = symlink.resolve()
            symlink.unlink()
            shutil.copy2(target, symlink)
            messages.append(f"Converted symlink: {symlink.name}")
    return messages
```

---

## 6. Justfile Integration

### 6.1 Required Modules

| Module | Purpose | Required |
|--------|---------|----------|
| `common.just` | Base utilities | Yes |
| `prek-hooks.just` | Pre-commit management | Yes |
| `python-poetry.just` | Poetry recipes | Yes |
| `spack-env.just` | Spack recipes | If `_use_spack=y` |
| `mamba-env.just` | mamba recipes | If `_use_mamba=y` |
| `mise-env.just` | mise recipes | If `_use_mise=y` |

### 6.2 New Module: `streamlit-component.just`

Create a new justfile module for Streamlit component-specific recipes:

```just
# =============================================================================
# Streamlit Component Development
# =============================================================================

# Start frontend development server
dev-frontend:
    cd frontend && npm run dev

# Start example Streamlit app
dev-app:
    poetry run streamlit run example_app/app.py

# Build frontend for production
build-frontend:
    cd frontend && npm run build

# Run frontend unit tests
test-frontend:
    cd frontend && npm run test:run

# Run frontend tests with coverage
test-frontend-coverage:
    cd frontend && npm run test:coverage

# Run E2E tests with Playwright
test-e2e: build-frontend
    poetry run pytest e2e_playwright/ -v

# Run visual regression tests
test-visual: build-frontend
    poetry run pytest visual_tests/ -v

# Update visual baselines
update-visual-baselines: build-frontend
    poetry run pytest visual_tests/ -v --update-baselines

# Run animation tests
test-animation: build-frontend
    poetry run pytest animation_tests/ -v

# Install Playwright browsers
install-playwright:
    poetry run playwright install chromium

# Full test suite
test-all: test-python test-frontend test-e2e test-visual test-animation
```

### 6.3 Main Justfile Structure

```just
set shell := ["bash", "-euo", "pipefail", "-c"]

# Import shared modules
import '.justfile-modules/common.just'
import '.justfile-modules/prek-hooks.just'
import '.justfile-modules/python-poetry.just'
import? '.justfile-modules/spack-env.just'
import? '.justfile-modules/mamba-env.just'
import? '.justfile-modules/mise-env.just'
import '.justfile-modules/streamlit-component.just'

[private]
help:
    just --list

# =============================================================================
# Setup
# =============================================================================

# Full development setup - handles everything from scratch on a vanilla Ubuntu machine
[doc("Complete setup: env managers → Python → Node.js → venv → deps → prek")]
setup:
    #!/usr/bin/env bash
    set -euo pipefail

    echo "=== Streamlit Component Development Setup ==="
    echo ""

    # Step 1: Ensure environment managers are available
    echo "Step 1/7: Checking environment managers..."
    {% if cookiecutter._use_spack == 'y' %}
    if ! command -v spack &> /dev/null; then
        echo "  Installing Spack..."
        ./scripts/spack-ensure.sh
    else
        echo "  ✓ Spack already installed"
    fi
    {% endif %}

    {% if cookiecutter._use_mise == 'y' %}
    if ! command -v mise &> /dev/null; then
        echo "  Installing mise..."
        ./scripts/mise-ensure.sh
    else
        echo "  ✓ mise already installed"
    fi
    {% endif %}

    {% if cookiecutter._use_mamba == 'y' %}
    if ! command -v mamba &> /dev/null && ! command -v micromamba &> /dev/null; then
        echo "  Installing mamba..."
        ./scripts/mamba-ensure.sh
    else
        echo "  ✓ mamba already installed"
    fi
    {% endif %}

    # Step 2: Verify required system tools
    echo "Step 2/7: Verifying system tools..."
    missing_tools=()

    if ! command -v python3 &> /dev/null; then
        missing_tools+=("python3")
    fi

    if ! command -v poetry &> /dev/null; then
        echo "  Installing Poetry via pipx..."
        if command -v pipx &> /dev/null; then
            pipx install poetry
        else
            echo "  ERROR: pipx not found. Install with: sudo apt install pipx"
            exit 1
        fi
    else
        echo "  ✓ Poetry available"
    fi

    if ! command -v node &> /dev/null; then
        {% if cookiecutter._use_mise == 'y' %}
        echo "  Installing Node.js via mise..."
        mise install node@{{ cookiecutter._node_version }}
        mise use node@{{ cookiecutter._node_version }}
        {% else %}
        missing_tools+=("node")
        {% endif %}
    else
        echo "  ✓ Node.js available"
    fi

    if ! command -v npm &> /dev/null; then
        missing_tools+=("npm")
    fi

    if [ ${#missing_tools[@]} -ne 0 ]; then
        echo "  ERROR: Missing required tools: ${missing_tools[*]}"
        echo "  Please install them and run 'just setup' again."
        exit 1
    fi

    # Step 3: Create Python virtual environment
    echo "Step 3/7: Setting up Python virtual environment..."
    if [ ! -d ".venv" ]; then
        python3 -m venv .venv
        echo "  ✓ Created .venv"
    else
        echo "  ✓ .venv already exists"
    fi

    # Step 4: Install Python dependencies
    echo "Step 4/7: Installing Python dependencies..."
    poetry install --with dev,e2e
    echo "  ✓ Python dependencies installed"

    # Step 5: Install frontend dependencies
    echo "Step 5/7: Installing frontend dependencies..."
    cd frontend && npm ci
    cd ..
    echo "  ✓ Frontend dependencies installed"

    # Step 6: Install Playwright browsers
    echo "Step 6/7: Installing Playwright browsers..."
    poetry run playwright install chromium
    echo "  ✓ Playwright browsers installed"

    # Step 7: Install and configure prek (pre-commit)
    echo "Step 7/7: Setting up prek (pre-commit hooks)..."
    if ! command -v prek &> /dev/null; then
        if command -v pipx &> /dev/null; then
            pipx install prek
        else
            poetry run pip install prek
        fi
    fi
    poetry run prek install
    echo "  ✓ Pre-commit hooks installed"

    echo ""
    echo "=== Setup Complete! ==="
    echo ""
    echo "Next steps:"
    echo "  1. Start frontend dev server:  just dev-frontend"
    echo "  2. Start Streamlit app:        just dev-app"
    echo "  3. Run all tests:              just test-all"
    echo "  4. Run pre-commit checks:      just validate"

# Install all dependencies (assumes env managers are already set up)
install: install-python install-frontend

# Install Python dependencies
install-python:
    poetry install --with dev,e2e

# Install frontend dependencies
install-frontend:
    cd frontend && npm ci

# =============================================================================
# Development
# =============================================================================

# Start development (instructions)
dev:
    @echo "Run in separate terminals:"
    @echo "  just dev-frontend  # Start Vite dev server"
    @echo "  just dev-app       # Start Streamlit app"

# =============================================================================
# Build
# =============================================================================

# Build everything
build: build-frontend
    poetry build

# Clean all artifacts
clean:
    rm -rf dist/ build/ .pytest_cache/ .coverage* htmlcov/ .ruff_cache/
    rm -rf frontend/dist/ frontend/coverage/ frontend/node_modules/
    rm -rf {{ cookiecutter.package_name }}/frontend/
    find . -name "__pycache__" -type d -prune -exec rm -rf {} +
    find . -name "*.egg-info" -type d -prune -exec rm -rf {} +

# =============================================================================
# Testing
# =============================================================================

# Run all tests
test: test-python test-frontend

# Run Python tests with coverage
test-python:
    poetry run pytest tests/ -v --cov={{ cookiecutter.package_name }} --cov-report=term-missing

# =============================================================================
# Code Quality
# =============================================================================

# Type check Python
typecheck:
    poetry run pyright

# Type check frontend
typecheck-frontend:
    cd frontend && npm run typecheck

# Type check all
typecheck-all: typecheck typecheck-frontend

# Format all code
format: format-python format-frontend

# Format Python
format-python:
    poetry run ruff format .
    poetry run ruff check --fix .

# Format frontend
format-frontend:
    cd frontend && npm run format

# Lint all code
lint: lint-python lint-frontend

# Lint Python
lint-python:
    poetry run ruff check .

# Lint frontend
lint-frontend:
    cd frontend && npm run lint

# Run all pre-commit hooks
validate: format-hooks
    poetry run prek run --all-files

# =============================================================================
# CI
# =============================================================================

# CI checks
ci: validate test-all
    @echo "CI checks passed!"
```

---

## 7. Pre-commit Configuration

### 7.1 Template Pre-commit Config

The template's `.pre-commit-config.yaml` should include:

```yaml
---
fail_fast: false
default_install_hook_types:
  - pre-commit
  - commit-msg

repos:
  # General file hygiene
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: end-of-file-fixer
      - id: trailing-whitespace
      - id: mixed-line-ending
        args: [--fix=lf]
      - id: check-yaml
        args: [--unsafe]
      - id: check-toml
      - id: check-json
      - id: check-added-large-files
        args: [--maxkb=500]
      - id: check-merge-conflict
      - id: detect-private-key
      - id: debug-statements

  # Secret scanning
  - repo: https://github.com/sirwart/ripsecrets
    rev: v0.1.11
    hooks:
      - id: ripsecrets

  # Python (Ruff)
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.14.10
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]
      - id: ruff-format

  # Shell
  - repo: https://github.com/scop/pre-commit-shfmt
    rev: v3.12.0-2
    hooks:
      - id: shfmt

  # Markdown
  - repo: https://github.com/igorshubovych/markdownlint-cli
    rev: v0.47.0
    hooks:
      - id: markdownlint

  # TOML
  - repo: https://github.com/ComPWA/taplo-pre-commit
    rev: v0.9.3
    hooks:
      - id: taplo-format
      - id: taplo-lint

  # YAML
  - repo: https://github.com/lyz-code/yamlfix
    rev: 1.17.0
    hooks:
      - id: yamlfix
        exclude: ^\.pre-commit-config\.yaml$

  - repo: https://github.com/adrienverge/yamllint
    rev: v1.37.1
    hooks:
      - id: yamllint
        args: [-d, '{extends: default, rules: {line-length: {max: 120}, truthy: disable}}']

  # Spelling
  - repo: https://github.com/codespell-project/codespell
    rev: v2.4.1
    hooks:
      - id: codespell
        files: \.(md|rst|txt|py|ts|tsx)$

  - repo: https://github.com/crate-ci/typos
    rev: v1.28.0
    hooks:
      - id: typos
        args: [--force-exclude]

  # Commit messages
  - repo: https://github.com/commitizen-tools/commitizen
    rev: v4.1.0
    hooks:
      - id: commitizen
        stages: [commit-msg]

  # Local hooks
  - repo: local
    hooks:
      - id: shellcheck
        name: ShellCheck
        entry: shellcheck
        language: system
        types: [shell]
        args: [--severity=warning]

      - id: format-justfile
        name: Format justfile
        entry: bash -c 'just --justfile "$1" --dump > "$1.formatted" && mv "$1.formatted" "$1"' --
        files: ((^|/)justfile$)|(.*\.justfile$)
        language: system
        pass_filenames: true

      - id: pyright
        name: Pyright type checker
        entry: bash -c 'PYRIGHT_PYTHON_FORCE_VERSION=latest poetry run pyright --venvpath . --venv .venv'
        language: system
        types: [python]
        pass_filenames: false

      - id: frontend-typecheck
        name: Frontend TypeScript check
        entry: bash -c 'cd frontend && npm run typecheck'
        language: system
        files: ^frontend/.*\.(ts|tsx)$
        pass_filenames: false

      - id: frontend-lint
        name: Frontend ESLint
        entry: bash -c 'cd frontend && npm run lint'
        language: system
        files: ^frontend/.*\.(ts|tsx)$
        pass_filenames: false
```

### 7.2 Main Repository Pre-commit Addition

Add to `.pre-commit-config.yaml` in the main Cookiecutters repository:

```yaml
      - id: test-template-streamlit-component
        name: 'Test cookiecutter template: streamlit-component'
        language: system
        entry: bash -lc 'env -u GIT_INDEX_FILE just test-the-template streamlit-component'
        pass_filenames: false
        files: ^templates/streamlit-component/
```

---

## 8. Testing Strategy

### 8.1 Test Categories

| Category | Framework | Location | Purpose |
|----------|-----------|----------|---------|
| Python Unit | pytest | `tests/unit/` | Test Python component logic |
| Python Integration | pytest | `tests/integration/` | Test Python-Streamlit integration |
| Frontend Unit | Vitest + RTL | `frontend/src/**/*.test.tsx` | Test React components |
| Frontend Animation | Vitest | `frontend/src/**/*.test.ts` | Test animation utilities |
| E2E | Playwright | `e2e_playwright/` | Full component in browser |
| Visual | Playwright + PIL | `visual_tests/` | Screenshot comparison |
| Animation | Playwright | `animation_tests/` | Animation smoothness |

### 8.2 Coverage Requirements

| Test Type | Minimum Coverage |
|-----------|-----------------|
| Python | 80% |
| Frontend | 80% |
| E2E | All user flows |

---

## 9. Implementation Phases

### Phase 1: Core Template Structure (Week 1)

- [ ] Create template directory structure
- [ ] Implement `cookiecutter.json` with all variables
- [ ] Create `template-meta.toml` for monorepo compatibility
- [ ] Implement basic `post_gen_project.py` hook
- [ ] Create Python package structure with CounterButton example

### Phase 2: Frontend Setup (Week 1-2)

- [ ] Configure Vite with React and TypeScript
- [ ] Set up ESLint (flat config) and Prettier
- [ ] Implement CounterButton component
- [ ] Set up Vitest with React Testing Library
- [ ] Create frontend unit tests

### Phase 3: Python Backend (Week 2)

- [ ] Implement component.py with Streamlit integration
- [ ] Configure pyproject.toml with Poetry
- [ ] Set up Ruff and Pyright
- [ ] Create Python unit tests
- [ ] Create example_app/app.py

### Phase 4: E2E and Visual Testing (Week 2-3)

- [ ] Set up Playwright configuration
- [ ] Implement E2E tests
- [ ] Implement visual regression tests (optional feature)
- [ ] Implement animation tests (optional feature)
- [ ] Create test utilities and fixtures

### Phase 5: Environment Integration (Week 3)

- [ ] Integrate Spack support
- [ ] Integrate mise support
- [ ] Integrate mamba support
- [ ] Create ensure scripts (symlinks)
- [ ] Test all environment combinations

### Phase 6: Justfile and Pre-commit (Week 3)

- [ ] Create streamlit-component.just module
- [ ] Configure main justfile with imports
- [ ] Set up pre-commit configuration
- [ ] Test all just recipes

### Phase 7: Monorepo Integration (Week 4)

- [ ] Update monorepo-builder discovery.py
- [ ] Test monorepo generation
- [ ] Test add-subproject functionality
- [ ] Verify symlink handling

### Phase 8: Documentation and Testing (Week 4)

- [ ] Write README.md template
- [ ] Add template to main repository README
- [ ] Add pre-commit hook for template testing
- [ ] Run full validation suite
- [ ] Create example generated project

---

## 10. Quality Assurance Checklist

### 10.1 Template Validation

- [ ] All required just actions present: `setup`, `test`, `validate`
- [ ] All optional actions work: `package`, `test-package`, `format`, `clean`
- [ ] Pre-commit hooks pass on generated project
- [ ] All tests pass on generated project
- [ ] Frontend builds successfully
- [ ] E2E tests pass with Playwright

### 10.2 Environment Manager Validation

- [ ] Works without any environment manager
- [ ] Works with Spack only
- [ ] Works with mise only
- [ ] Works with mamba only
- [ ] Works with Spack + mise combination

### 10.3 Monorepo Validation

- [ ] Template appears in `list-monorepo-templates`
- [ ] Can be added to existing monorepo
- [ ] Symlinks handled correctly in monorepo context
- [ ] Inter-project dependencies work (Poetry path deps)

### 10.4 Code Quality Validation

- [ ] Pyright passes with strict mode
- [ ] ESLint passes with no warnings
- [ ] Ruff passes with all configured rules
- [ ] Coverage meets minimum thresholds

---

## 11. Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Streamlit API changes | High | Pin minimum version, document compatibility |
| Node.js version conflicts | Medium | Use mise for consistent Node.js version |
| Playwright browser issues | Medium | Document browser installation, provide fallback |
| Complex E2E test setup | Medium | Provide clear documentation, example tests |
| Symlink handling on Windows | Low | Test on Windows, provide workaround |

---

## 12. Dependencies

### 12.1 Python Dependencies

```toml
[project]
# Note: The streamlit version constraint is dynamically set by post_gen_project.py
# to use the latest stable version at project creation time
dependencies = [
    "streamlit>={{ _streamlit_version }}",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3.0",
    "pytest-cov>=6.0.0",
    "pytest-asyncio>=0.25.0",
    "pyright>=1.1.390",
    "ruff>=0.8.0",
]
e2e = [
    "playwright>=1.49.0",
    "pytest-playwright>=0.6.0",
    "pillow>=11.0.0",
]

[tool.pyright]
pythonVersion = "3.12"
venvPath = "."
venv = ".venv"
typeCheckingMode = "strict"
include = ["{{ cookiecutter.package_name }}", "tests", "e2e_playwright"]
exclude = ["**/node_modules", "**/__pycache__", ".venv"]
```

### 12.2 Frontend Dependencies

```json
{
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "@streamlit/component-v2-lib": "latest",
    "@emotion/react": "^11.14.0",
    "@emotion/styled": "^11.14.0"
  },
  "devDependencies": {
    "@testing-library/jest-dom": "^6.6.0",
    "@testing-library/react": "^16.1.0",
    "@testing-library/user-event": "^14.5.0",
    "@types/node": "^22.14.1",
    "@types/react": "^18.3.20",
    "@types/react-dom": "^18.3.6",
    "@vitejs/plugin-react-swc": "^3.9.0",
    "@vitest/coverage-v8": "^3.0.0",
    "@vitest/ui": "^3.0.0",
    "eslint": "^9.17.0",
    "prettier": "^3.6.2",
    "typescript": "^5.8.3",
    "vite": "^6.4.1",
    "vitest": "^3.0.0"
  }
}
```

> **Note:** The `@streamlit/component-v2-lib` package provides TypeScript type definitions and utilities for building V2 components. It is installed from npm and provides the `Streamlit.BidiComponent` interface used in the frontend code.

---

## 13. Appendix: File Templates

### 13.1 Key Files to Create

1. `cookiecutter.json` - Variable definitions
2. `template-meta.toml` - Monorepo metadata
3. `hooks/post_gen_project.py` - Post-generation hook
4. `pyproject.toml` - Python project configuration
5. `frontend/package.json` - Frontend dependencies
6. `frontend/vite.config.ts` - Vite configuration
7. `frontend/vitest.config.ts` - Vitest configuration
8. `frontend/eslint.config.js` - ESLint flat config
9. `justfile` - Development commands
10. `.pre-commit-config.yaml` - Pre-commit hooks

---

## 14. Conclusion

This implementation plan provides a comprehensive roadmap for creating a production-ready Streamlit **V2** custom component template. The template will:

1. **Use the modern V2 Component API** with bidirectional communication and no sandboxing
2. **Integrate seamlessly** with the existing Cookiecutters framework
3. **Support multiple environment managers** (Spack, mise, mamba)
4. **Enable monorepo workflows** via monorepo-builder
5. **Enforce best practices** through comprehensive testing and linting
6. **Minimize duplication** through symlinks and shared modules

### V2 API Benefits

- **Simpler registration**: `st.components.v2.component()` with file path patterns
- **Bidirectional communication**: Multiple `on_<field>_change` callbacks instead of single return value
- **No sandboxing**: Components can interact with the main Streamlit document
- **TypeScript support**: `@streamlit/component-v2-lib` provides full type definitions
- **Modern patterns**: Uses `data` dict for passing props, `default` for initial state

The estimated implementation time is **4 weeks**, with the template ready for production use after Phase 8 completion.
