# Rust Project Template Implementation Plan

**Date:** January 9, 2025
**Based on:** [Rust Research Report](rust-research-report.md)
**Purpose:** Detailed implementation plan for a Rust Cookiecutter template that integrates with the existing templates ecosystem.

---

## Executive Summary

This plan describes the implementation of a `simple-rust` Cookiecutter template that follows the patterns established by existing templates (particularly `simple-cpp23` and `simple-python-1`) while leveraging Rust's integrated tooling ecosystem. The template will support:

- **Cargo** for build and dependency management
- **rustfmt** and **clippy** for formatting and linting
- **cargo-nextest** for fast test execution
- **cargo-llvm-cov** for code coverage
- **cargo-audit** and **cargo-deny** for security auditing
- **prek** for pre-commit hooks
- **just** for workflow orchestration
- **Spack** or **mise-en-place** for Rust toolchain provisioning

---

## Table of Contents

1. [Design Principles](#1-design-principles)
2. [Template Structure](#2-template-structure)
3. [Implementation Milestones](#3-implementation-milestones)
   - [Milestone 1: Core Template Structure](#milestone-1-core-template-structure)
   - [Milestone 2: Build System and Dependencies](#milestone-2-build-system-and-dependencies)
   - [Milestone 3: Testing and Coverage](#milestone-3-testing-and-coverage)
   - [Milestone 4: Pre-commit and Quality Gates](#milestone-4-pre-commit-and-quality-gates)
   - [Milestone 5: Toolchain Provisioning](#milestone-5-toolchain-provisioning)
   - [Milestone 6: Documentation and Polish](#milestone-6-documentation-and-polish)
   - [Milestone 7: Monorepo Integration](#milestone-7-monorepo-integration)
4. [File Specifications](#4-file-specifications)
5. [Validation Strategy](#5-validation-strategy)
6. [Dependencies and Prerequisites](#6-dependencies-and-prerequisites)

---

## 1. Design Principles

### 1.1 Consistency with Existing Templates

The Rust template MUST follow the patterns established in existing templates:

| Pattern | Source Template | Application to Rust |
|---------|-----------------|---------------------|
| Justfile structure | `simple-cpp23`, `simple-python-1` | Same recipe names: `setup`, `build`, `test`, `format`, `validate`, `clean` |
| Pre-commit config | All templates | Same hook categories, Rust-specific hooks added |
| Spack provisioning | `simple-cpp23` | `spack.yaml` + `scripts/spack-ensure.sh` |
| mise-en-place | `flutter-cpp-ffi` | `mise.toml` as alternative to Spack |
| Template metadata | All templates | `template-meta.toml` with `dependency_format = "cargo"` |
| Post-gen hooks | All templates | `hooks/post_gen_project.py` for git init and chmod |

### 1.2 Rust-Specific Considerations

- **Cargo is central:** Unlike C++ (CMake + Conan) or Python (Poetry), Rust uses Cargo for everything
- **Integrated tooling:** rustfmt and clippy are rustup components, not separate packages
- **No external package manager:** Dependencies are declared in `Cargo.toml`, no equivalent to Conan or Poetry
- **Workspace support:** Template should be workspace-ready for monorepo integration

### 1.3 Separation of Concerns

Each module/file should have a single, well-defined purpose:

| File | Purpose |
|------|---------|
| `Cargo.toml` | Project metadata and dependencies |
| `rustfmt.toml` | Formatting configuration |
| `clippy.toml` | Linting configuration |
| `.config/nextest.toml` | Test runner configuration |
| `deny.toml` | Dependency auditing rules |
| `justfile` | Workflow orchestration |
| `.pre-commit-config.yaml` | Git hooks configuration |
| `spack.yaml` | Spack environment (Rust toolchain) |
| `mise.toml` | mise-en-place configuration (alternative) |
| `scripts/rust-ensure.sh` | Toolchain provisioning script |
| `scripts/install-cargo-tools.sh` | Cargo tools installation |

---

## 2. Template Structure

```
templates/simple-rust/
├── cookiecutter.json              # Cookiecutter variables
├── template-meta.toml             # Monorepo compatibility metadata
├── TEMPLATE_FEATURES.md           # Feature documentation
├── hooks/
│   └── post_gen_project.py        # Post-generation script
└── {{cookiecutter.project_slug}}/
    ├── Cargo.toml                 # Project manifest
    ├── rustfmt.toml               # Formatter config
    ├── clippy.toml                # Linter config
    ├── deny.toml                  # Dependency audit config
    ├── .config/
    │   └── nextest.toml           # Test runner config
    ├── justfile                   # Task runner
    ├── .pre-commit-config.yaml    # Pre-commit hooks
    ├── .gitignore                 # Git ignore patterns
    ├── .markdownlint.yaml         # Markdown linting
    ├── .editorconfig              # Editor configuration
    ├── codespell_exceptions.txt   # Spelling exceptions
    ├── typos.toml                 # Typos configuration
    ├── README.md                  # Project documentation
    ├── spack.yaml                 # Spack environment
    ├── mise.toml                  # mise-en-place config
    ├── scripts/
    │   ├── rust-ensure.sh         # Rust toolchain provisioning
    │   ├── install-cargo-tools.sh # Cargo tools installation
    │   └── test-package.sh        # Package verification
    ├── src/
    │   ├── lib.rs                 # Library root
    │   └── main.rs                # CLI entrypoint
    └── tests/
        └── integration_test.rs    # Integration tests
```

---

## 3. Implementation Milestones

### Milestone 1: Core Template Structure

**Goal:** Create the basic template skeleton with cookiecutter configuration.

**Files to Create:**

1. `templates/simple-rust/cookiecutter.json`
2. `templates/simple-rust/template-meta.toml`
3. `templates/simple-rust/hooks/post_gen_project.py`
4. `templates/simple-rust/{{cookiecutter.project_slug}}/Cargo.toml`
5. `templates/simple-rust/{{cookiecutter.project_slug}}/src/lib.rs`
6. `templates/simple-rust/{{cookiecutter.project_slug}}/src/main.rs`
7. `templates/simple-rust/{{cookiecutter.project_slug}}/tests/integration_test.rs`
8. `templates/simple-rust/{{cookiecutter.project_slug}}/.gitignore`
9. `templates/simple-rust/{{cookiecutter.project_slug}}/README.md`

**cookiecutter.json Specification:**

```json
{
  "project_name": "Rust Project",
  "project_slug": "{{ cookiecutter.project_name|lower|replace(' ', '-')|replace('_', '-') }}",
  "project_description": "A modern Rust project scaffold (Cargo + rustfmt + clippy + nextest + just + pre-commit).",
  "author_name": "Your Name",
  "author_email": "you@example.com",
  "_rust_version": "1.85.0",
  "_rust_edition": "2024"
}
```

**template-meta.toml Specification:**

```toml
[template]
is_monorepo_template = false
dependency_format = "cargo"

[environment]
tools = ["spack", "mise"]

[environment.spack]
categories = ["rust-toolchain"]

[environment.mise]
categories = ["rust"]
```

**Expected Outcome:**
- Template can be instantiated with `cookiecutter templates/simple-rust`
- Generated project has valid `Cargo.toml`
- `cargo build` succeeds
- `cargo test` succeeds (with placeholder tests)

**Validation:**
```bash
# Automated test script
cd /tmp
cookiecutter --no-input /path/to/Cookiecutters/templates/simple-rust
cd rust-project
cargo build
cargo test
echo "Milestone 1: PASSED"
```

---

### Milestone 2: Build System and Dependencies

**Goal:** Configure Cargo for optimal development experience with proper dependency management.

**Files to Create/Modify:**

1. `templates/simple-rust/{{cookiecutter.project_slug}}/Cargo.toml` (enhance)
2. `templates/simple-rust/{{cookiecutter.project_slug}}/rustfmt.toml`
3. `templates/simple-rust/{{cookiecutter.project_slug}}/clippy.toml`
4. `templates/simple-rust/{{cookiecutter.project_slug}}/deny.toml`

**Cargo.toml Specification:**

```toml
[package]
name = "{{ cookiecutter.project_slug }}"
version = "0.1.0"
edition = "{{ cookiecutter._rust_edition }}"
authors = ["{{ cookiecutter.author_name }} <{{ cookiecutter.author_email }}>"]
description = "{{ cookiecutter.project_description }}"
license = "MIT"
readme = "README.md"

[lib]
name = "{{ cookiecutter.project_slug | replace('-', '_') }}"
path = "src/lib.rs"

[[bin]]
name = "{{ cookiecutter.project_slug }}"
path = "src/main.rs"

[dependencies]
# Add common dependencies here

[dev-dependencies]
# Test dependencies

[profile.dev]
# Development profile optimizations

[profile.release]
# Release profile optimizations
lto = true
codegen-units = 1

[lints.rust]
unsafe_code = "forbid"

[lints.clippy]
all = "warn"
pedantic = "warn"
nursery = "warn"
```

**rustfmt.toml Specification:**

```toml
edition = "2024"
max_width = 100
tab_spaces = 4
use_small_heuristics = "Default"
```

**clippy.toml Specification:**

```toml
# Clippy configuration
# See: https://doc.rust-lang.org/clippy/configuration.html
msrv = "1.85.0"
```

**deny.toml Specification:**

```toml
[advisories]
vulnerability = "deny"
unmaintained = "warn"
yanked = "warn"
notice = "warn"

[licenses]
allow = ["MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Zlib", "MPL-2.0"]
copyleft = "warn"

[bans]
multiple-versions = "warn"
wildcards = "deny"

[sources]
unknown-registry = "deny"
unknown-git = "warn"
```

**Expected Outcome:**
- `cargo fmt -- --check` works
- `cargo clippy -- -D warnings` works
- `cargo deny check` works (after installing cargo-deny)

**Validation:**
```bash
cd /tmp/rust-project
cargo fmt -- --check
cargo clippy -- -D warnings
cargo install cargo-deny
cargo deny check
echo "Milestone 2: PASSED"
```

---

### Milestone 3: Testing and Coverage

**Goal:** Configure cargo-nextest for fast testing and cargo-llvm-cov for coverage.

**Files to Create:**

1. `templates/simple-rust/{{cookiecutter.project_slug}}/.config/nextest.toml`
2. Enhance `src/lib.rs` with testable code
3. Enhance `tests/integration_test.rs` with real tests

**.config/nextest.toml Specification:**

```toml
[profile.default]
retries = 0
test-threads = "num-cpus"
fail-fast = true
slow-timeout = { period = "60s", terminate-after = 2 }

[profile.ci]
retries = 2
fail-fast = false
```

**src/lib.rs Specification:**

```rust
//! {{ cookiecutter.project_description }}
//!
//! # Examples
//!
//! ```
//! use {{ cookiecutter.project_slug | replace('-', '_') }}::add;
//! assert_eq!(add(2, 3), 5);
//! ```

/// Adds two numbers together.
///
/// # Examples
///
/// ```
/// use {{ cookiecutter.project_slug | replace('-', '_') }}::add;
/// assert_eq!(add(2, 2), 4);
/// ```
#[must_use]
pub fn add(left: u64, right: u64) -> u64 {
    left + right
}

/// A greeter that holds a name.
#[derive(Debug, Clone)]
pub struct Greeter {
    name: String,
}

impl Greeter {
    /// Creates a new greeter with the given name.
    #[must_use]
    pub fn new(name: impl Into<String>) -> Self {
        Self { name: name.into() }
    }

    /// Returns a greeting message.
    #[must_use]
    pub fn greet(&self) -> String {
        format!("Hello, {}!", self.name)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_add() {
        assert_eq!(add(2, 2), 4);
    }

    #[test]
    fn test_add_zero() {
        assert_eq!(add(0, 5), 5);
        assert_eq!(add(5, 0), 5);
    }

    #[test]
    fn test_greeter_new() {
        let greeter = Greeter::new("World");
        assert_eq!(greeter.name, "World");
    }

    #[test]
    fn test_greeter_greet() {
        let greeter = Greeter::new("Rust");
        assert_eq!(greeter.greet(), "Hello, Rust!");
    }
}
```

**Expected Outcome:**
- `cargo nextest run` executes tests
- `cargo llvm-cov --html` generates coverage report
- Doc tests pass with `cargo test --doc`

**Validation:**
```bash
cd /tmp/rust-project
cargo install cargo-nextest cargo-llvm-cov
cargo nextest run
cargo llvm-cov --html
test -f target/llvm-cov/html/index.html
cargo test --doc
echo "Milestone 3: PASSED"
```

---

### Milestone 4: Pre-commit and Quality Gates

**Goal:** Configure prek with Rust-specific hooks and quality gates.

**Files to Create:**

1. `templates/simple-rust/{{cookiecutter.project_slug}}/.pre-commit-config.yaml`
2. `templates/simple-rust/{{cookiecutter.project_slug}}/.markdownlint.yaml`
3. `templates/simple-rust/{{cookiecutter.project_slug}}/.editorconfig`
4. `templates/simple-rust/{{cookiecutter.project_slug}}/codespell_exceptions.txt`
5. `templates/simple-rust/{{cookiecutter.project_slug}}/typos.toml`

**.pre-commit-config.yaml Specification:**

```yaml
---
fail_fast: false

repos:
  # =============================================================================
  # General Hooks
  # =============================================================================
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

  - repo: https://github.com/syntaqx/git-hooks
    rev: v0.0.18
    hooks:
      - id: forbid-binary

  - repo: https://github.com/pre-commit/pygrep-hooks
    rev: v1.10.0
    hooks:
      - id: text-unicode-replacement-char

  # =============================================================================
  # Secrets
  # =============================================================================
  - repo: https://github.com/sirwart/ripsecrets
    rev: v0.1.11
    hooks:
      - id: ripsecrets

  # =============================================================================
  # Spelling
  # =============================================================================
  - repo: https://github.com/codespell-project/codespell
    rev: v2.4.1
    hooks:
      - id: codespell
        files: \.(md|rst|adoc)$
        args:
          - -L
          - thirdparty
          - --write-changes
          - --ignore-words=codespell_exceptions.txt

  - repo: https://github.com/crate-ci/typos
    rev: v1.40.0
    hooks:
      - id: typos
        name: typos verbose
        verbose: true
        files: \.(md|rst|adoc)$
        args: [--verbose]
      - id: typos
        name: typos write changes
        verbose: true
        files: \.(md|rst|adoc)$
        args: [--write-changes]

  # =============================================================================
  # Shell/Bash
  # =============================================================================
  - repo: https://github.com/scop/pre-commit-shfmt
    rev: v3.12.0-2
    hooks:
      - id: shfmt

  # =============================================================================
  # Markdown
  # =============================================================================
  - repo: https://github.com/igorshubovych/markdownlint-cli
    rev: v0.47.0
    hooks:
      - id: markdownlint

  # =============================================================================
  # TOML
  # =============================================================================
  - repo: https://github.com/ComPWA/taplo-pre-commit
    rev: v0.9.3
    hooks:
      - id: taplo-format
      - id: taplo-lint

  # =============================================================================
  # YAML
  # =============================================================================
  - repo: https://github.com/lyz-code/yamlfix
    rev: 1.17.0
    hooks:
      - id: yamlfix
        exclude: ^\.gitlab-ci\.yml$

  - repo: https://github.com/adrienverge/yamllint
    rev: v1.37.1
    hooks:
      - id: yamllint
        exclude: ^\.gitlab-ci\.yml$
        args:
          - -d
          - '{extends: default, rules: {line-length: {max: 120}, truthy: disable}}'

  # =============================================================================
  # Rust (via doublify/pre-commit-rust)
  # =============================================================================
  - repo: https://github.com/doublify/pre-commit-rust
    rev: v1.0
    hooks:
      - id: fmt
        name: cargo fmt
        args: ["--", "--check"]
      - id: clippy
        name: cargo clippy
        args: ["--", "-D", "warnings"]
      - id: cargo-check
        name: cargo check

  # =============================================================================
  # .gitignore tidying
  # =============================================================================
  - repo: https://github.com/lorenzwalthert/gitignore-tidy
    rev: 0.1.2
    hooks:
      - id: tidy-gitignore
        args: [--allow-leading-whitespace]
        exclude: ^\.gitignore$

  # =============================================================================
  # Local Hooks
  # =============================================================================
  - repo: local
    hooks:
      # ShellCheck (local installation, no Docker)
      - id: shellcheck
        name: ShellCheck (local)
        entry: shellcheck
        language: system
        types: [shell]

      # Justfile formatting
      - id: format-justfiles
        name: Format justfiles
        entry: bash -c 'just --justfile "$1" --dump > "$1.formatted" && mv "$1.formatted" "$1"' --
        files: ((^|/)justfile$)|(.*\.justfile$)
        language: system
        pass_filenames: true

      # Cargo tests via nextest
      - id: cargo-nextest
        name: cargo nextest run
        entry: bash -lc 'cargo nextest run'
        language: system
        pass_filenames: false
        stages: [pre-push]

      # Security audit
      - id: cargo-audit
        name: cargo audit
        entry: bash -lc 'cargo audit'
        language: system
        pass_filenames: false
        stages: [pre-push]

      # Dependency check
      - id: cargo-deny
        name: cargo deny check
        entry: bash -lc 'cargo deny check'
        language: system
        pass_filenames: false
        stages: [pre-push]

      # Coverage threshold (manual)
      - id: coverage-threshold
        name: coverage threshold (just coverage-check)
        entry: bash -lc 'just coverage-check 80'
        language: system
        pass_filenames: false
        stages: [manual]
```

**Expected Outcome:**
- `prek run --all-files` passes
- All hooks execute without errors
- Rust-specific hooks (fmt, clippy, cargo-check) work

**Validation:**
```bash
cd /tmp/rust-project
git init
pipx install prek
prek install --install-hooks
prek run --all-files
echo "Milestone 4: PASSED"
```

---

### Milestone 5: Toolchain Provisioning

**Goal:** Implement Rust toolchain provisioning via Spack and mise-en-place.

**Files to Create:**

1. `templates/simple-rust/{{cookiecutter.project_slug}}/spack.yaml`
2. `templates/simple-rust/{{cookiecutter.project_slug}}/mise.toml`
3. `templates/simple-rust/{{cookiecutter.project_slug}}/scripts/rust-ensure.sh`
4. `templates/simple-rust/{{cookiecutter.project_slug}}/scripts/install-cargo-tools.sh`

**spack.yaml Specification:**

```yaml
---
# Spack environment for {{ cookiecutter.project_name }}
# This file defines system-level dependencies managed by Spack.
# See: https://spack.readthedocs.io/en/latest/environments.html
spack:
  specs:
    # Rust toolchain with development tools
    # Using +dev variant to include rustfmt, clippy, and rust-analyzer
    - "rust@{{ cookiecutter._rust_version }}+dev+src"

  # Create a unified view with symlinks for easy PATH integration
  view:
    default:
      root: .spack-env/view
      link: roots

  concretizer:
    unify: when_possible
```

**mise.toml Specification:**

```toml
# mise-en-place configuration for {{ cookiecutter.project_name }}
# This file configures project-local tool versions managed by mise.
# See: https://mise.jdx.dev/lang/rust.html

[tools]
# Rust toolchain with specific version
rust = "{{ cookiecutter._rust_version }}"

[tools.rust]
# Components to install
components = ["rustfmt", "clippy", "rust-analyzer", "rust-src"]
# Profile: minimal, default, or complete
profile = "default"

[env]
# Per-folder isolation for rustup and cargo
MISE_RUSTUP_HOME = "{% raw %}{{config_root}}{% endraw %}/.mise/rustup"
MISE_CARGO_HOME = "{% raw %}{{config_root}}{% endraw %}/.mise/cargo"

# Add cargo bin to PATH
_.path = ["{% raw %}{{config_root}}{% endraw %}/.mise/cargo/bin"]
```

**scripts/rust-ensure.sh Specification:**

```bash
#!/usr/bin/env bash
# rust-ensure.sh - Ensure Rust toolchain is available
# This script checks for existing Rust installation and provisions if needed.

set -euo pipefail

REQUIRED_RUST_VERSION="{{ cookiecutter._rust_version }}"
REQUIRED_MAJOR_MINOR="${REQUIRED_RUST_VERSION%.*}"

# Colors for output
if [[ -t 1 ]]; then
    GREEN='\033[0;32m'
    YELLOW='\033[0;33m'
    RED='\033[0;31m'
    NC='\033[0m'
else
    GREEN='' YELLOW='' RED='' NC=''
fi

log_info() { echo -e "${GREEN}[rust-ensure]${NC} $*"; }
log_warn() { echo -e "${YELLOW}[rust-ensure]${NC} $*" >&2; }
log_error() { echo -e "${RED}[rust-ensure]${NC} $*" >&2; }

# Check if rustc is available and meets version requirements
check_rust_version() {
    if command -v rustc >/dev/null 2>&1; then
        local version
        version=$(rustc --version | grep -oE '[0-9]+\.[0-9]+\.[0-9]+')
        local major_minor="${version%.*}"

        if [[ "$major_minor" == "$REQUIRED_MAJOR_MINOR" ]]; then
            log_info "Found compatible Rust: $version"
            return 0
        else
            log_warn "Found Rust $version, but $REQUIRED_RUST_VERSION required"
        fi
    fi
    return 1
}

# Check if required components are available
check_components() {
    command -v rustfmt >/dev/null 2>&1 && \
    command -v cargo-clippy >/dev/null 2>&1
}

# Check if environment is already set up
is_environment_ready() {
    local project_dir
    project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

    # Check for Spack environment
    if [[ -d "$project_dir/.spack-env" ]] && \
       [[ -f "$project_dir/spack.lock" ]] && \
       [[ -f "$project_dir/.spack-activate.sh" ]]; then
        return 0
    fi

    # Check for mise environment
    if [[ -d "$project_dir/.mise" ]] && \
       command -v mise >/dev/null 2>&1; then
        return 0
    fi

    return 1
}

# Provision via mise
provision_mise() {
    log_info "Provisioning via mise..."
    mise trust
    mise install

    # Install cargo tools
    if [[ -f "./scripts/install-cargo-tools.sh" ]]; then
        mise exec -- bash ./scripts/install-cargo-tools.sh
    fi
}

# Provision via Spack
provision_spack() {
    log_info "Provisioning via Spack..."

    # Find or install Spack
    if ! command -v spack >/dev/null 2>&1; then
        local spack_dir="${SPACK_USER_DIR:-$HOME/.local/share/spack}"
        if [[ -x "$spack_dir/bin/spack" ]]; then
            # shellcheck disable=SC1091
            source "$spack_dir/share/spack/setup-env.sh"
        else
            log_error "Spack not found. Please install Spack first."
            exit 1
        fi
    fi

    # Concretize and install
    spack -e . concretize --reuse
    spack -e . install

    # Generate activation script
    generate_activation_script

    # Install cargo tools
    if [[ -f "./scripts/install-cargo-tools.sh" ]]; then
        bash ./scripts/install-cargo-tools.sh
    fi
}

generate_activation_script() {
    local project_dir
    project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
    local activate_script="$project_dir/.spack-activate.sh"

    cat > "$activate_script" << 'EOF'
# Auto-generated Spack activation script
_SPACK_ENSURE_DIR="${SPACK_USER_DIR:-$HOME/.local/share/spack}"

if command -v spack >/dev/null 2>&1; then
    : # Spack already available
elif [[ -f "$_SPACK_ENSURE_DIR/share/spack/setup-env.sh" ]]; then
    # shellcheck disable=SC1091
    source "$_SPACK_ENSURE_DIR/share/spack/setup-env.sh"
fi

if command -v spack >/dev/null 2>&1 && [[ -f "spack.yaml" ]]; then
    spack env activate . 2>/dev/null || true
fi

unset _SPACK_ENSURE_DIR
EOF

    chmod +x "$activate_script"
    log_info "Generated activation script: $activate_script"
}

# Main entry point
main() {
    # Fast path: if environment is already set up, skip
    if is_environment_ready; then
        log_info "Rust environment already configured"
        return 0
    fi

    # Check if compatible Rust is already available
    if check_rust_version && check_components; then
        log_info "Rust environment is ready"
        # Still install cargo tools if needed
        if [[ -f "./scripts/install-cargo-tools.sh" ]]; then
            bash ./scripts/install-cargo-tools.sh
        fi
        return 0
    fi

    # Provisioning needed - prefer mise if available
    if command -v mise >/dev/null 2>&1 && [[ -f "mise.toml" ]]; then
        provision_mise
    elif command -v spack >/dev/null 2>&1 && [[ -f "spack.yaml" ]]; then
        provision_spack
    elif [[ -f "mise.toml" ]]; then
        log_error "mise.toml found but mise not installed. Please install mise first:"
        log_error "  curl https://mise.run | sh"
        exit 1
    elif [[ -f "spack.yaml" ]]; then
        log_error "spack.yaml found but Spack not installed."
        exit 1
    else
        log_error "No provisioning method available. Please install mise or Spack."
        exit 1
    fi
}

main "$@"
```

**scripts/install-cargo-tools.sh Specification:**

```bash
#!/usr/bin/env bash
# install-cargo-tools.sh - Install additional cargo tools for development

set -euo pipefail

# Colors for output
if [[ -t 1 ]]; then
    GREEN='\033[0;32m'
    NC='\033[0m'
else
    GREEN='' NC=''
fi

log_info() { echo -e "${GREEN}[cargo-tools]${NC} $*"; }

# Tools to install
TOOLS=(
    "cargo-nextest"      # Fast test runner
    "cargo-llvm-cov"     # Code coverage
    "cargo-audit"        # Security audit
    "cargo-deny"         # License and dependency checks
    "cargo-watch"        # File watcher for development
)

for tool in "${TOOLS[@]}"; do
    # Extract binary name (remove cargo- prefix for check)
    bin_name="${tool#cargo-}"

    # Check if already installed
    if cargo "$bin_name" --version >/dev/null 2>&1; then
        log_info "$tool already installed"
    else
        log_info "Installing $tool..."
        cargo install "$tool"
    fi
done

log_info "All cargo tools installed"
```

**Expected Outcome:**
- `just setup` provisions Rust toolchain
- Spack or mise can be used interchangeably
- All cargo tools are installed

**Validation:**
```bash
cd /tmp/rust-project
just setup
cargo nextest --version
cargo llvm-cov --version
cargo audit --version
cargo deny --version
echo "Milestone 5: PASSED"
```

---

### Milestone 6: Documentation and Polish

**Goal:** Complete justfile with all required recipes and create comprehensive documentation.

**Files to Create/Modify:**

1. `templates/simple-rust/{{cookiecutter.project_slug}}/justfile` (complete)
2. `templates/simple-rust/{{cookiecutter.project_slug}}/README.md` (enhance)
3. `templates/simple-rust/TEMPLATE_FEATURES.md`
4. `templates/simple-rust/{{cookiecutter.project_slug}}/scripts/test-package.sh`

**justfile Specification:**

```just
{% raw %}
# justfile for {{ cookiecutter.project_name }} (Cargo + rustfmt + clippy + nextest)
# See docs: https://just.systems/man/en

set shell := ["bash", "-eu", "-o", "pipefail", "-c"]
set dotenv-load := true

# Default task prints available recipes
default: help

help:
    just --list

# ---------------------------------------
# Public recipes (align with source repo)
# ---------------------------------------

# Setup dev environment: provision Rust toolchain and install prek hooks
setup: ensure-rust ensure-tools install-hooks
    @echo "Setup complete. Run 'just build' to build the project."

# Build the project
build:
    cargo build

# Build in release mode
build-release:
    cargo build --release

# Run unit and integration tests
test:
    cargo nextest run

# Run tests with standard cargo test (for doc tests)
test-doc:
    cargo test --doc

# Run all tests (nextest + doc tests)
test-all: test test-doc

# Run formatting hooks (fixers that modify files)
format: ensure-tools
    #!/usr/bin/env bash
    export PATH="${HOME}/.local/bin:${PATH}"

    run_fmt() {
      local hook_id="$1"
      echo "Running $hook_id..."
      local output
      output=$(prek run "$hook_id" --all-files 2>&1) || true
      if echo "$output" | grep -q "No hook with id"; then
        return 0
      fi
      if echo "$output" | grep -qE "(Fixing|Fixed|files were modified)"; then
        echo "$output" | grep -E "^Fixing" | head -20 || true
      fi
    }

    echo "==> Running formatting hooks"
    run_fmt end-of-file-fixer
    run_fmt trailing-whitespace
    run_fmt mixed-line-ending
    run_fmt fix-byte-order-marker
    run_fmt yamlfix
    run_fmt shfmt
    run_fmt format-justfiles
    run_fmt taplo-format
    run_fmt typos
    run_fmt tidy-gitignore

    # Rust formatting
    cargo fmt

    echo "==> Formatting complete"

# Validate via prek (runs format first, then all hooks)
validate: format
    #!/usr/bin/env bash
    export PATH="${HOME}/.local/bin:${PATH}"
    echo "==> Running all prek hooks"
    prek run --all-files

# Lint with clippy
lint:
    cargo clippy --all-targets --all-features -- -D warnings

# Security audit
audit:
    cargo audit
    cargo deny check

# Generate coverage report
coverage-report:
    cargo llvm-cov --html
    @echo "Coverage report: target/llvm-cov/html/index.html"

# Check coverage threshold
coverage-check min="80":
    #!/usr/bin/env bash
    set -euo pipefail
    min="{{ min }}"

    # Get coverage percentage
    output=$(cargo llvm-cov --json 2>/dev/null)
    pct=$(echo "$output" | jq -r '.data[0].totals.lines.percent // 0')

    echo "Coverage: ${pct}% (required: ${min}%)"

    if (( $(echo "$pct < $min" | bc -l) )); then
        echo "Coverage threshold not met" >&2
        exit 2
    fi
    echo "Coverage threshold met"

# Generate documentation
docs:
    cargo doc --open

# Clean build artifacts
clean:
    cargo clean
    rm -rf target/ .coverage/ 2>/dev/null || true

# Upgrade prek hooks to their latest versions
upgrade-prek-dependencies:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
    if command -v prek >/dev/null 2>&1; then
      prek auto-update --freeze
    else
      echo "prek not found; run 'just setup' first" >&2
      exit 1
    fi

# Alias for upgrade-prek-dependencies
alias update-prek := upgrade-prek-dependencies

# Upgrade Cargo dependencies
upgrade-cargo-dependencies:
    cargo update

# Upgrade Spack environment dependencies
upgrade-spack-dependencies:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ ! -f "spack.yaml" ]; then
      echo "No spack.yaml found; skipping Spack upgrade" >&2
      exit 0
    fi

    if ! command -v spack >/dev/null 2>&1; then
      echo "Spack not found" >&2
      exit 1
    fi

    echo "==> Re-concretizing Spack environment..."
    spack -e . concretize --force

    echo "==> Installing updated Spack environment..."
    spack -e . install

    echo "==> Spack dependencies upgraded successfully"

# Upgrade all project dependencies
upgrade-dependencies: upgrade-spack-dependencies upgrade-cargo-dependencies upgrade-prek-dependencies

# Build and package for distribution
package:
    cargo build --release
    @echo "Release binary: target/release/{{ cookiecutter.project_slug }}"

# Test the built package
test-package: package
    bash ./scripts/test-package.sh

# Watch for changes and rebuild
watch:
    cargo watch -x build

# Watch for changes and run tests
watch-test:
    cargo watch -x 'nextest run'

# ---------------------------------------
# Private helpers
# ---------------------------------------

[private]
ensure-tools:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="$HOME/.local/bin:${PATH}"
    if ! command -v pipx >/dev/null 2>&1; then
      echo "pipx not found. Install with your OS package manager." >&2
      exit 1
    fi
    command -v prek >/dev/null 2>&1 || pipx install prek

[private]
ensure-rust:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -f "scripts/rust-ensure.sh" ]; then
      bash scripts/rust-ensure.sh
      if [ -f ".spack-activate.sh" ]; then
        # shellcheck disable=SC1091
        source .spack-activate.sh
      fi
    fi

[private]
install-hooks: ensure-tools
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -d .git ]; then
      prek install --install-hooks
    else
      echo "Not a git repository; skipping prek hook install" >&2
    fi

{% endraw %}
```

**Expected Outcome:**
- All required justfile actions work
- Documentation is complete and accurate
- `just validate` passes

**Validation:**
```bash
cd /tmp/rust-project
just setup
just build
just test
just format
just validate
just lint
just audit
just coverage-report
just clean
echo "Milestone 6: PASSED"
```

---

### Milestone 7: Monorepo Integration

**Goal:** Ensure template works correctly in monorepo context with Cargo workspaces.

**Files to Modify:**

1. `templates/simple-rust/hooks/post_gen_project.py` (add monorepo detection)
2. `templates/simple-rust/{{cookiecutter.project_slug}}/Cargo.toml` (workspace-ready)

**post_gen_project.py Specification:**

```python
#!/usr/bin/env python3
from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path


def is_monorepo_context() -> bool:
    """Check if running in monorepo-builder context."""
    return os.environ.get("MONOREPO_BUILDER") == "1"


RUST_VERSION = "{{ cookiecutter._rust_version }}"


def run(cmd: list[str]) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, check=False, capture_output=True, text=True)
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        return p.returncode, "\n".join(x for x in [out, err] if x)
    except Exception as e:
        return 1, str(e)


def main() -> None:
    root = Path.cwd()
    log = root / ".cookiecutter_postgen.log"
    lines: list[str] = []
    lines.append(f"post-gen at: {root}")
    lines.append(f"Rust version: {RUST_VERSION}")

    # Initialize git repository if not in monorepo context
    if is_monorepo_context():
        lines.append("git init: SKIPPED (monorepo context)")
    elif not (root / ".git").exists():
        code, out = run(["git", "init", "-q"])
        if code == 0:
            lines.append("git init: OK")
        else:
            lines.append(f"git init: FAILED: {out}")

    # Ensure shell scripts are executable
    scripts_dir = root / "scripts"
    if scripts_dir.exists():
        for p in sorted(scripts_dir.glob("*.sh")):
            try:
                p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                lines.append(f"chmod +x {p.relative_to(root)}: OK")
            except Exception as e:
                lines.append(f"chmod +x {p.relative_to(root)}: FAILED: {e}")

    # Next steps
    lines.append("Next steps:")
    lines.append("  1) just setup      # provision Rust toolchain and prek hooks")
    lines.append("  2) just build      # build the project")
    lines.append("  3) just test       # run tests")
    lines.append("  4) just validate   # run all quality checks")

    try:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass


if __name__ == "__main__":
    main()
```

**Expected Outcome:**
- Template works standalone
- Template works in monorepo context (no git init)
- Cargo workspace integration is possible

**Validation:**
```bash
# Standalone test
cd /tmp
cookiecutter --no-input /path/to/Cookiecutters/templates/simple-rust
cd rust-project
test -d .git
just setup
just validate

# Monorepo test
cd /tmp
mkdir monorepo && cd monorepo
git init
export MONOREPO_BUILDER=1
cookiecutter --no-input /path/to/Cookiecutters/templates/simple-rust -o projects/
test ! -d projects/rust-project/.git
echo "Milestone 7: PASSED"
```

---

## 4. File Specifications

### 4.1 Complete File List

| File | Purpose | Priority |
|------|---------|----------|
| `cookiecutter.json` | Template variables | M1 |
| `template-meta.toml` | Monorepo metadata | M1 |
| `hooks/post_gen_project.py` | Post-generation script | M1, M7 |
| `Cargo.toml` | Project manifest | M1, M2 |
| `src/lib.rs` | Library code | M1, M3 |
| `src/main.rs` | CLI entrypoint | M1 |
| `tests/integration_test.rs` | Integration tests | M1, M3 |
| `.gitignore` | Git ignore patterns | M1 |
| `README.md` | Documentation | M1, M6 |
| `rustfmt.toml` | Formatter config | M2 |
| `clippy.toml` | Linter config | M2 |
| `deny.toml` | Audit config | M2 |
| `.config/nextest.toml` | Test runner config | M3 |
| `.pre-commit-config.yaml` | Pre-commit hooks | M4 |
| `.markdownlint.yaml` | Markdown linting | M4 |
| `.editorconfig` | Editor config | M4 |
| `codespell_exceptions.txt` | Spelling exceptions | M4 |
| `typos.toml` | Typos config | M4 |
| `spack.yaml` | Spack environment | M5 |
| `mise.toml` | mise-en-place config | M5 |
| `scripts/rust-ensure.sh` | Toolchain provisioning | M5 |
| `scripts/install-cargo-tools.sh` | Cargo tools | M5 |
| `justfile` | Task runner | M6 |
| `scripts/test-package.sh` | Package verification | M6 |
| `TEMPLATE_FEATURES.md` | Feature documentation | M6 |

---

## 5. Validation Strategy

### 5.1 Automated Test Script

Create a comprehensive test script that validates each milestone:

```bash
#!/usr/bin/env bash
# test-rust-template.sh - Validate the Rust template

set -euo pipefail

TEMPLATE_DIR="${1:-templates/simple-rust}"
TEST_DIR=$(mktemp -d)
trap 'rm -rf "$TEST_DIR"' EXIT

echo "=== Testing Rust Template ==="
echo "Template: $TEMPLATE_DIR"
echo "Test dir: $TEST_DIR"

cd "$TEST_DIR"

# Generate project
echo "==> Generating project..."
cookiecutter --no-input "$TEMPLATE_DIR"
cd rust-project

# Milestone 1: Core structure
echo "==> Milestone 1: Core structure..."
test -f Cargo.toml
test -f src/lib.rs
test -f src/main.rs
cargo build
cargo test
echo "Milestone 1: PASSED"

# Milestone 2: Build system
echo "==> Milestone 2: Build system..."
test -f rustfmt.toml
test -f clippy.toml
test -f deny.toml
cargo fmt -- --check
cargo clippy -- -D warnings
echo "Milestone 2: PASSED"

# Milestone 3: Testing
echo "==> Milestone 3: Testing..."
test -f .config/nextest.toml
cargo install cargo-nextest cargo-llvm-cov --quiet
cargo nextest run
cargo llvm-cov --html
test -f target/llvm-cov/html/index.html
echo "Milestone 3: PASSED"

# Milestone 4: Pre-commit
echo "==> Milestone 4: Pre-commit..."
test -f .pre-commit-config.yaml
git init -q
pipx install prek --quiet
prek install --install-hooks
prek run --all-files
echo "Milestone 4: PASSED"

# Milestone 5: Toolchain provisioning
echo "==> Milestone 5: Toolchain provisioning..."
test -f spack.yaml
test -f mise.toml
test -f scripts/rust-ensure.sh
test -f scripts/install-cargo-tools.sh
echo "Milestone 5: PASSED"

# Milestone 6: Justfile
echo "==> Milestone 6: Justfile..."
test -f justfile
just build
just test
just lint
just clean
echo "Milestone 6: PASSED"

# Milestone 7: Monorepo
echo "==> Milestone 7: Monorepo..."
cd "$TEST_DIR"
mkdir monorepo && cd monorepo
git init -q
export MONOREPO_BUILDER=1
cookiecutter --no-input "$TEMPLATE_DIR" -o projects/
test ! -d projects/rust-project/.git
echo "Milestone 7: PASSED"

echo ""
echo "=== ALL MILESTONES PASSED ==="
```

### 5.2 CI Integration

The template should be validated in CI with:

1. **Template generation test:** Ensure `cookiecutter` generates valid output
2. **Build test:** Ensure `cargo build` succeeds
3. **Test test:** Ensure `cargo nextest run` passes
4. **Lint test:** Ensure `cargo clippy` and `cargo fmt --check` pass
5. **Pre-commit test:** Ensure `prek run --all-files` passes

---

## 6. Dependencies and Prerequisites

### 6.1 System Requirements

| Tool | Version | Purpose |
|------|---------|---------|
| `cookiecutter` | >= 2.0 | Template generation |
| `just` | >= 1.0 | Task runner |
| `pipx` | >= 1.0 | Python tool installation |
| `prek` | >= 0.1 | Pre-commit hooks |
| `git` | >= 2.0 | Version control |

### 6.2 Rust Toolchain

| Component | Version | Purpose |
|-----------|---------|---------|
| `rustc` | >= 1.85.0 | Rust compiler |
| `cargo` | >= 1.85.0 | Package manager |
| `rustfmt` | (bundled) | Code formatter |
| `clippy` | (bundled) | Linter |
| `rust-analyzer` | (bundled) | IDE support |

### 6.3 Cargo Tools

| Tool | Purpose |
|------|---------|
| `cargo-nextest` | Fast test runner |
| `cargo-llvm-cov` | Code coverage |
| `cargo-audit` | Security audit |
| `cargo-deny` | Dependency checks |
| `cargo-watch` | File watcher |

---

## Appendix A: Comparison with Existing Templates

| Feature | simple-cpp23 | simple-python-1 | simple-rust (planned) |
|---------|--------------|-----------------|----------------------|
| Build system | CMake + Conan | Poetry | Cargo |
| Formatter | clang-format | ruff | rustfmt |
| Linter | clang-tidy, cppcheck | ruff, pyright | clippy |
| Test runner | GoogleTest + CTest | pytest | cargo-nextest |
| Coverage | gcovr / llvm-cov | coverage.py | cargo-llvm-cov |
| Security | N/A | N/A | cargo-audit, cargo-deny |
| Pre-commit | prek | prek | prek |
| Task runner | just | just | just |
| Toolchain | Spack | Spack | Spack / mise |

---

## Appendix B: Version Pinning Strategy

Following the pattern from `simple-cpp23`:

1. **Rust version:** Pinned in `cookiecutter.json` as `_rust_version`
2. **Pre-commit hooks:** Pinned to specific revisions in `.pre-commit-config.yaml`
3. **Cargo tools:** Installed via `cargo install` (uses latest compatible)
4. **Spack packages:** Version range in `spack.yaml`

---

## Appendix C: Future Enhancements

1. **Workspace template:** A separate `rust-workspace` template for multi-crate projects
2. **WASM support:** Optional WebAssembly target configuration
3. **Cross-compilation:** Support for cross-compiling to different targets
4. **Benchmarking:** Integration with `criterion` for benchmarks
5. **Fuzzing:** Integration with `cargo-fuzz` for fuzz testing

---

## Changelog

- **2025-01-09:** Initial plan created based on research report
