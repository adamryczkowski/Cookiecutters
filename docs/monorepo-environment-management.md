# Monorepo Environment Management

This document describes how environment management tools (Spack and mise) are integrated into monorepos created by the monorepo-builder.

## Overview

The monorepo-builder supports two environment management tools:

| Tool | Purpose | Use Case |
|------|---------|----------|
| **Spack** | System-level packages, compilers, scientific software | C++ toolchains, Python environments, HPC software |
| **mise** | Development tool versions | Node.js, pnpm, Flutter, Java, pre-commit |

Both tools use a **hierarchical configuration** approach where:
- Subprojects maintain their own configuration files (`spack.yaml`, `mise.toml`)
- Native tool support handles inheritance and merging
- No custom aggregation is needed

## Justfile Recipes

The generated root justfile includes environment setup recipes that are conditionally included based on configuration.

### `setup-env`

The main environment setup recipe that orchestrates all environment tool setup:

```just
# Setup all environment tools (Spack, mise)
setup-env:
    just _setup-spack
    just _setup-mise
```

This recipe is automatically called as a dependency of the `setup` recipe:

```just
# Setup all projects in dependency order
setup: setup-env
    # ... setup each subproject
```

### `_setup-spack` (Private)

Sets up the Spack environment if `spack.yaml` exists at the root:

```just
[private]
_setup-spack:
    #!/usr/bin/env bash
    set -euo pipefail
    if [[ -f spack.yaml ]]; then
        echo "==> Setting up Spack environment"
        spack env activate -d .
        spack concretize --fresh
        spack install
        echo "==> Spack environment ready"
    else
        echo "[INFO] No spack.yaml found, skipping Spack setup"
    fi
```

### `_setup-mise` (Private)

Sets up the mise environment if `mise.toml` or `.mise.toml` exists:

```just
[private]
_setup-mise:
    #!/usr/bin/env bash
    set -euo pipefail
    if [[ -f mise.toml ]] || [[ -f .mise.toml ]]; then
        echo "==> Setting up mise environment"
        mise trust --all
        mise install
        echo "==> mise environment ready"
    else
        echo "[INFO] No mise.toml found, skipping mise setup"
    fi
```

## Shared Recipes (scripts/common.just)

The `scripts/common.just` file includes environment checking recipes:

### `check-env`

Checks all configured environment tools:

```just
[private]
check-env:
    #!/usr/bin/env bash
    echo "==> Checking environment tools"
    just check-spack || true
    just check-spack-env || true
    just check-mise || true
    just check-mise-activated || true
    just check-python || true
    echo "==> Environment check complete"
```

### `check-spack`

Verifies Spack is installed:

```just
[private]
check-spack:
    #!/usr/bin/env bash
    if ! command -v spack >/dev/null 2>&1; then
        echo "[ERROR] Spack is not installed" >&2
        echo "[INFO] Install from: https://spack.readthedocs.io/en/latest/getting_started.html" >&2
        exit 1
    fi
    echo "[OK] Spack is available: $(spack --version)"
```

### `check-spack-env`

Verifies Spack environment is active:

```just
[private]
check-spack-env:
    #!/usr/bin/env bash
    if [[ -z "${SPACK_ENV:-}" ]]; then
        echo "[WARN] Spack environment is not active" >&2
        echo "[INFO] Run: spack env activate -d ." >&2
    else
        echo "[OK] Spack environment active: $SPACK_ENV"
    fi
```

### `check-mise`

Verifies mise is installed:

```just
[private]
check-mise:
    #!/usr/bin/env bash
    if ! command -v mise >/dev/null 2>&1; then
        echo "[ERROR] mise is not installed" >&2
        echo "[INFO] Install from: https://mise.jdx.dev/getting-started.html" >&2
        exit 1
    fi
    echo "[OK] mise is available: $(mise --version)"
```

### `check-mise-activated`

Verifies mise is activated in the current shell:

```just
[private]
check-mise-activated:
    #!/usr/bin/env bash
    if [[ -z "${MISE_SHELL:-}" ]]; then
        echo "[WARN] mise is not activated in this shell" >&2
        echo "[INFO] Run: eval \"$(mise activate bash)\"" >&2
    else
        echo "[OK] mise is activated"
    fi
```

### `check-python`

Verifies Python version matches expected:

```just
[private]
check-python:
    #!/usr/bin/env bash
    expected="3.12"
    actual=$(python3 --version 2>&1 | grep -oP "\d+\.\d+")
    if [[ "$actual" != "$expected" ]]; then
        echo "[WARN] Expected Python $expected, got $actual" >&2
    else
        echo "[OK] Python $actual"
    fi
```

## Configuration

Environment tools are configured in the `EnvironmentConfig` model:

```python
class EnvironmentConfig(BaseModel):
    python_version: str = "3.12"
    use_spack: bool = False
    use_mise: bool = True
```

### Enabling Spack

To enable Spack for a monorepo:

1. Set `use_spack=True` in the environment configuration
2. Create a `spack.yaml` file at the monorepo root (or let subprojects provide their own)

### Enabling mise

To enable mise for a monorepo (enabled by default):

1. Set `use_mise=True` in the environment configuration
2. Create a `mise.toml` file at the monorepo root (or let subprojects provide their own)

## Native Monorepo Support

Both tools have native monorepo support that is leveraged:

### mise Monorepo Support

mise supports hierarchical configuration with `experimental_monorepo_root`:

```toml
# Root mise.toml
experimental_monorepo_root = true

[settings]
experimental = true

[tools]
node = "22"
```

Key features:
- Tasks in subdirectories are available with namespaced paths
- Subdirectory tasks inherit tools from parent configs
- All descendant config files are implicitly trusted when the root is trusted

### Spack Included Concrete Environments

Spack supports combining environments via `include_concrete`:

```yaml
# Root spack.yaml
spack:
  specs: []
  concretizer:
    unify: true
  include_concrete:
    - subproject1/spack.yaml
    - subproject2/spack.yaml
```

Key features:
- Gathers information from existing environment's `spack.lock` files
- Creates a combined environment from multiple sources
- Re-concretization updates the combined environment

## Template Environment Requirements

Each template declares its environment requirements in `template-meta.toml`:

```toml
[template]
is_monorepo_template = false
dependency_format = "poetry"

[environment]
tools = ["spack"]

[environment.spack]
categories = ["python"]
```

The monorepo-builder detects these requirements and configures the root justfile accordingly.

## Workflow

### Initial Setup

```bash
# Clone the monorepo
git clone <monorepo-url>
cd my-monorepo

# Setup environment and all projects
just setup
```

### Checking Environment

```bash
# Check all environment tools
just check-env
```

### Manual Environment Setup

```bash
# Setup only environment tools (skip project setup)
just setup-env

# Or setup tools individually
just _setup-spack
just _setup-mise
```

## Troubleshooting

### Spack Not Found

```
[ERROR] Spack is not installed
[INFO] Install from: https://spack.readthedocs.io/en/latest/getting_started.html
```

Install Spack following the official documentation.

### Spack Environment Not Active

```
[WARN] Spack environment is not active
[INFO] Run: spack env activate -d .
```

Activate the Spack environment:

```bash
spack env activate -d .
```

### mise Not Found

```
[ERROR] mise is not installed
[INFO] Install from: https://mise.jdx.dev/getting-started.html
```

Install mise following the official documentation.

### mise Not Activated

```
[WARN] mise is not activated in this shell
[INFO] Run: eval "$(mise activate bash)"
```

Add mise activation to your shell profile:

```bash
# For bash
echo 'eval "$(mise activate bash)"' >> ~/.bashrc

# For zsh
echo 'eval "$(mise activate zsh)"' >> ~/.zshrc
```

### Python Version Mismatch

```
[WARN] Expected Python 3.12, got 3.11
```

Ensure the correct Python version is installed and active. If using Spack:

```bash
spack install python@3.12
spack env activate -d .
```

If using mise:

```bash
mise install python@3.12
```

## Related Documentation

- [Mise and Spack Integration Planning](mise-spack-in-monorepo-planning.md)
- [Monorepo Builder Plan](monorepo-builder-plan.md)
- [mise Documentation](https://mise.jdx.dev/)
- [Spack Documentation](https://spack.readthedocs.io/)
