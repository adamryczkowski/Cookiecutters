# Rust Monorepo Template Recommendations

This document provides recommendations for improving the Cookiecutter Rust
monorepo template based on a real-world comparison with the waybar-tool project.

## Context

The waybar-tool project was compared against a freshly generated monorepo from
this template (waybar-tool2). The comparison revealed several areas where the
template could be improved to better support real-world Rust workspace projects.

---

## Executive Summary

| Issue | Current Behavior | Recommendation |
|-------|-----------------|----------------|
| **Config Duplication** | Duplicates configs per crate | Provide unified workspace option |
| **Pre-commit Coverage** | Minimal root config | Comprehensive root config |
| **Workspace Support** | Standalone crates | Native Cargo workspace support |
| **Dependency Management** | Per-crate Cargo.toml | Workspace dependencies |
| **Testing Infrastructure** | Basic | Add proptest, tokio-test |

---

## High Priority Recommendations

### 1. Add Unified Workspace Template Option

**Problem:** The current template duplicates configuration files in each crate:

- `.pre-commit-config.yaml` (192 lines × N crates)
- `clippy.toml`, `rustfmt.toml`, `deny.toml` (per crate)
- `justfile` (267 lines × N crates)
- `mise.toml`, `spack.yaml` (per crate)

This creates significant maintenance burden when updating configurations.

**Recommendation:** Add a template option for "unified workspace" mode:

```yaml
# cookiecutter.json
{
  "project_name": "my-project",
  "workspace_mode": ["unified", "independent"],
  ...
}
```

When `workspace_mode == "unified"`:

- Place all config files at workspace root only
- Use `[workspace.dependencies]` in root `Cargo.toml`
- Use `[lints] workspace = true` in crate `Cargo.toml`
- Single justfile at root with modular imports

**Example unified structure:**

```text
my-project/
├── .config/nextest.toml          # Single config
├── .pre-commit-config.yaml       # Single config
├── Cargo.toml                    # Workspace with [workspace.dependencies]
├── clippy.toml                   # Single config
├── deny.toml                     # Single config
├── justfile                      # Single justfile
├── mise.toml                     # Single config
├── rustfmt.toml                  # Single config
└── crates/
    ├── my-crate-a/
    │   ├── Cargo.toml            # Uses workspace = true
    │   └── src/
    └── my-crate-b/
        ├── Cargo.toml
        └── src/
```

### 2. Improve Root Pre-commit Configuration

**Problem:** The root `.pre-commit-config.yaml` is minimal (42 lines) and
missing many important hooks that are present in the per-crate configs.

**Current root config:**

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    # Basic hooks only
  - repo: https://github.com/astral-sh/ruff-pre-commit
    # Python-focused
  - repo: https://github.com/pre-commit/mirrors-prettier
  - repo: https://github.com/scop/pre-commit-shfmt
  - repo: https://github.com/ComPWA/mirrors-taplo
```

**Missing from root but present in crate configs:**

- `ripsecrets` (secret detection)
- `codespell` + `typos` (spelling)
- `markdownlint` (markdown linting)
- `yamllint` (YAML linting)
- Rust hooks (`fmt`, `clippy`, `cargo-check`)
- `shellcheck` (shell linting)
- `cargo-nextest`, `cargo-audit`, `cargo-deny` (pre-push)

**Recommendation:** Make the root config comprehensive for Rust monorepos:

```yaml
repos:
  # General
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: check-added-large-files
      - id: check-case-conflict
      - id: check-executables-have-shebangs
      - id: check-merge-conflict
      - id: check-shebang-scripts-are-executable
      - id: check-symlinks
      - id: check-toml
      - id: check-yaml
      - id: destroyed-symlinks
      - id: detect-private-key
      - id: end-of-file-fixer
      - id: fix-byte-order-marker
      - id: mixed-line-ending
      - id: trailing-whitespace

  # Secrets
  - repo: https://github.com/sirwart/ripsecrets
    rev: v0.1.11
    hooks:
      - id: ripsecrets

  # Spelling
  - repo: https://github.com/codespell-project/codespell
    rev: v2.4.1
    hooks:
      - id: codespell
        files: \.(md|rst|adoc)$
        args: [-L, thirdparty, --write-changes, --ignore-words=codespell_exceptions.txt]

  - repo: https://github.com/crate-ci/typos
    rev: v1.42.0
    hooks:
      - id: typos
        args: [--write-changes]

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
    rev: 1.19.1
    hooks:
      - id: yamlfix

  - repo: https://github.com/adrienverge/yamllint
    rev: v1.38.0
    hooks:
      - id: yamllint
        args: [-d, '{extends: default, rules: {line-length: {max: 120}, truthy: disable}}']

  # Rust
  - repo: https://github.com/doublify/pre-commit-rust
    rev: v1.0
    hooks:
      - id: fmt
        args: [--, --check]
      - id: clippy
        args: [--, -D, warnings]
      - id: cargo-check

  # Local hooks
  - repo: local
    hooks:
      - id: shellcheck
        name: ShellCheck
        entry: shellcheck
        language: system
        types: [shell]

      - id: cargo-nextest
        name: cargo nextest run
        entry: bash -lc 'cargo nextest run'
        language: system
        pass_filenames: false
        stages: [pre-push]

      - id: cargo-audit
        name: cargo audit
        entry: bash -lc 'cargo audit'
        language: system
        pass_filenames: false
        stages: [pre-push]

      - id: cargo-deny
        name: cargo deny check
        entry: bash -lc 'cargo deny check'
        language: system
        pass_filenames: false
        stages: [pre-push]
```

### 3. Add Workspace Dependencies Support

**Problem:** Each crate has its own dependencies without workspace sharing.

**Current per-crate Cargo.toml:**

```toml
[package]
name = "waybartool"
version = "0.1.0"
edition = "2024"

[dependencies]
# Each crate specifies its own versions
```

**Recommendation:** For unified workspace mode, generate:

**Root Cargo.toml:**

```toml
[workspace]
resolver = "2"
members = ["crates/*"]

[workspace.package]
version = "0.1.0"
edition = "2024"
rust-version = "1.85.0"
license = "MIT"
authors = ["{{ cookiecutter.author_name }} <{{ cookiecutter.author_email }}>"]

[workspace.dependencies]
# Common dependencies with versions
tokio = { version = "1.49", default-features = false }
serde = { version = "1.0", features = ["derive"] }
thiserror = "2.0"
tracing = "0.1"

# Internal crates
{{ cookiecutter.project_slug }}-core = { path = "crates/{{ cookiecutter.project_slug }}-core" }

[workspace.lints.rust]
unsafe_code = "forbid"

[workspace.lints.clippy]
all = "warn"
pedantic = "warn"
nursery = "warn"

[profile.release]
lto = true
codegen-units = 1
```

**Per-crate Cargo.toml:**

```toml
[package]
name = "{{ cookiecutter.crate_name }}"
version.workspace = true
edition.workspace = true
rust-version.workspace = true
license.workspace = true
authors.workspace = true

[dependencies]
tokio.workspace = true
serde.workspace = true

[lints]
workspace = true
```

### 4. Enhance Testing Infrastructure

**Problem:** Template lacks advanced testing dependencies.

**Recommendation:** Add to workspace dependencies:

```toml
[workspace.dependencies]
# Testing
proptest = "1.5"           # Property-based testing
tokio-test = "0.4"         # Async test utilities
test-case = "3.3"          # Parameterized tests
criterion = "0.5"          # Benchmarking
```

Add to `.config/nextest.toml`:

```toml
[profile.default]
retries = 0
test-threads = "num-cpus"
fail-fast = true
slow-timeout = { period = "60s", terminate-after = 2 }

[profile.ci]
retries = 2
fail-fast = false
slow-timeout = { period = "120s", terminate-after = 3 }
```

---

## Medium Priority Recommendations

### 5. Simplify Root Justfile

**Problem:** Root justfile has Python dependency for `_get-ordered-projects`.

**Recommendation:** Make Python optional with shell fallback:

```just
# Get projects in dependency order
[private]
_get-ordered-projects:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v python3 >/dev/null 2>&1 && [[ -f ".monorepo.yaml" ]]; then
        python3 -c "
import yaml
from pathlib import Path
# ... topological sort ...
"
    else
        # Fallback: list crates alphabetically
        ls -d crates/*/ 2>/dev/null | xargs -n1 basename | tr '\n' ' '
    fi
```

### 6. Add Comprehensive Justfile Actions

**Problem:** Root justfile delegates most actions but lacks some useful ones.

**Recommendation:** Add these recipes to root justfile:

```just
# Build all crates
build:
    cargo build --workspace

# Build in release mode
build-release:
    cargo build --workspace --release

# Lint all crates
lint:
    cargo clippy --workspace --all-targets --all-features -- -D warnings

# Run security audit
audit:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "==> Running cargo audit..."
    cargo audit
    echo "==> Running cargo deny check..."
    cargo deny check

# Generate documentation
docs:
    cargo doc --workspace --open

# Generate coverage report
coverage-report:
    cargo llvm-cov --workspace --html
    @echo "Coverage report: target/llvm-cov/html/index.html"
```

### 7. Remove Orphan Pre-commit Configs

**Problem:** Per-crate `.pre-commit-config.yaml` files have `orphan: true` which
is confusing and non-standard.

**Recommendation:** In unified workspace mode, don't generate per-crate
pre-commit configs at all. In independent mode, remove the `orphan` flag and
document that each crate should be treated as a separate git repository.

---

## Low Priority Recommendations

### 8. Add EditorConfig Consistency

**Problem:** `.editorconfig` is duplicated per crate.

**Recommendation:** In unified mode, only generate at root. Ensure it covers
all file types:

```ini
root = true

[*]
indent_style = space
indent_size = 4
end_of_line = lf
charset = utf-8
trim_trailing_whitespace = true
insert_final_newline = true

[*.{yml,yaml}]
indent_size = 2

[*.md]
trim_trailing_whitespace = false

[Makefile]
indent_style = tab

[*.just]
indent_size = 4
```

### 9. Add GitHub Actions / GitLab CI Templates

**Recommendation:** Include optional CI configuration:

```yaml
# .github/workflows/ci.yml (if github_actions == true)
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: dtolnay/rust-toolchain@stable
      - uses: taiki-e/install-action@nextest
      - run: cargo nextest run --workspace
      - run: cargo clippy --workspace -- -D warnings
```

### 10. Document Template Options

**Recommendation:** Add comprehensive documentation for template options:

```markdown
# Template Options

## workspace_mode

- `unified`: Single configuration at root, shared dependencies
- `independent`: Each crate is self-contained (current behavior)

## use_mise

- `true`: Generate mise.toml for Rust toolchain management
- `false`: Rely on system Rust installation

## use_spack

- `true`: Generate spack.yaml for HPC environments
- `false`: No Spack support

## include_ci

- `github`: Generate GitHub Actions workflow
- `gitlab`: Generate GitLab CI configuration
- `none`: No CI configuration
```

---

## Implementation Priority

| Priority | Recommendation | Effort |
|----------|---------------|--------|
| High | Add unified workspace mode | Large |
| High | Improve root pre-commit config | Small |
| High | Add workspace dependencies support | Medium |
| High | Enhance testing infrastructure | Small |
| Medium | Simplify root justfile | Small |
| Medium | Add comprehensive justfile actions | Small |
| Medium | Remove orphan pre-commit configs | Small |
| Low | Add EditorConfig consistency | Small |
| Low | Add CI templates | Medium |
| Low | Document template options | Small |

---

## Summary

The main improvement needed is adding a "unified workspace" mode that:

1. Places all configuration at the workspace root
2. Uses Cargo workspace features (`[workspace.dependencies]`, `[lints] workspace = true`)
3. Generates a single comprehensive pre-commit config
4. Reduces maintenance burden for multi-crate projects

This would make the template more suitable for real-world Rust projects that
benefit from the DRY principle while still supporting independent crate mode
for projects that need it.
