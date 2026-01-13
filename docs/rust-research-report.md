# Rust Project Instrumentation Research Report

**Date:** January 9, 2025
**Purpose:** Research best practices for Rust project instrumentation, including pre-commit checks, code formatters, linters, test frameworks, and monorepo integration with other languages.

## Executive Summary

Rust has a mature and well-integrated tooling ecosystem that is largely built around Cargo, the official package manager and build system. The key tools for project instrumentation are:

- **Formatter:** `rustfmt` (official, via `cargo fmt`)
- **Linter:** `clippy` (official, via `cargo clippy`)
- **Test Runner:** `cargo test` (built-in) or `cargo-nextest` (next-generation, faster)
- **Coverage:** `cargo-llvm-cov` (recommended) or `cargo-tarpaulin`
- **Security Audit:** `cargo-audit` and `cargo-deny`
- **Pre-commit:** `pre-commit` framework with `doublify/pre-commit-rust` hooks or `prek` (Rust reimplementation)

## 1. Pre-commit Checks

### 1.1 Pre-commit Framework Integration

The standard approach for Rust pre-commit hooks uses the [pre-commit](https://pre-commit.com/) framework with the [doublify/pre-commit-rust](https://github.com/doublify/pre-commit-rust) repository.

**Example `.pre-commit-config.yaml`:**

```yaml
repos:
  - repo: https://github.com/doublify/pre-commit-rust
    rev: v1.0  # Check for latest version
    hooks:
      - id: fmt
        args: ["--", "--check"]
      - id: clippy
        args: ["--", "-D", "warnings"]
      - id: cargo-check
```

**Available hooks from doublify/pre-commit-rust:**
- `fmt` - Runs `cargo fmt` to check formatting
- `cargo-check` - Runs `cargo check` for compilation errors
- `clippy` - Runs `cargo clippy` for linting

### 1.2 Prek (Rust-based Pre-commit Alternative)

[prek](https://github.com/j178/prek) is a Rust reimplementation of pre-commit that offers:
- Faster execution (written in Rust)
- Dependency-free binary
- Drop-in replacement for pre-commit
- Compatible with existing `.pre-commit-config.yaml` files

**Installation:**
```bash
pipx install prek
# or
cargo install prek
```

### 1.3 Recommended Pre-commit Configuration for Rust

```yaml
repos:
  # General hooks
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: end-of-file-fixer
      - id: trailing-whitespace
      - id: check-toml
      - id: check-yaml

  # Rust-specific hooks
  - repo: https://github.com/doublify/pre-commit-rust
    rev: v1.0
    hooks:
      - id: fmt
        args: ["--", "--check"]
      - id: clippy
        args: ["--", "-D", "warnings"]
      - id: cargo-check

  # Security
  - repo: https://github.com/sirwart/ripsecrets
    rev: v0.1.11
    hooks:
      - id: ripsecrets

  # Spelling
  - repo: https://github.com/codespell-project/codespell
    rev: v2.4.1
    hooks:
      - id: codespell
```

**Sources:**
- https://heuristicpedals.com/blog/posts/rust-pre-commits/
- https://github.com/doublify/pre-commit-rust
- https://github.com/j178/prek

## 2. Code Formatters

### 2.1 rustfmt (Official)

`rustfmt` is Rust's official code formatter. It automatically formats code to follow the standard Rust style guide.

**Installation:**
```bash
rustup component add rustfmt
```

**Usage:**
```bash
# Format a single file
cargo fmt

# Format all files in workspace
cargo fmt --all

# Check formatting without modifying files (CI mode)
cargo fmt -- --check
```

**Configuration (`rustfmt.toml` or `.rustfmt.toml`):**
```toml
edition = "2021"
max_width = 100
tab_spaces = 4
use_small_heuristics = "Default"
```

**Key Features:**
- No configuration needed for basic use
- Integrates with all major IDEs
- Supports edition-specific formatting (2018, 2021, 2024)
- Can be configured via `rustfmt.toml`

**Sources:**
- https://codeforgeek.com/rustfmt-and-clippy-in-rust/
- https://rust-lang.github.io/rustfmt/

## 3. Linters

### 3.1 Clippy (Official)

`clippy` is Rust's official linter. It catches common mistakes and suggests improvements.

**Installation:**
```bash
rustup component add clippy
```

**Usage:**
```bash
# Run clippy
cargo clippy

# Treat warnings as errors (recommended for CI)
cargo clippy -- -D warnings

# Run on all targets including tests
cargo clippy --all-targets --all-features -- -D warnings
```

**What Clippy Checks:**
- Unused code
- Redundant patterns
- Inefficient expressions
- Potential bugs
- Style issues
- Performance issues
- Correctness issues

**Configuration (`clippy.toml` or `.clippy.toml`):**
```toml
# Allow specific lints
allow = ["clippy::too_many_arguments"]

# Warn on specific lints
warn = ["clippy::unwrap_used"]

# Deny specific lints
deny = ["clippy::panic"]
```

**Lint Categories:**
- `clippy::correctness` - Code that is outright wrong or useless
- `clippy::suspicious` - Code that is most likely wrong
- `clippy::style` - Code that should be written in a more idiomatic way
- `clippy::complexity` - Code that does something simple in a complex way
- `clippy::perf` - Code that can be written to run faster
- `clippy::pedantic` - Lints which are rather strict

**Sources:**
- https://github.com/rust-lang/rust-clippy
- https://codeforgeek.com/rustfmt-and-clippy-in-rust/

## 4. Test Frameworks

### 4.1 Built-in Testing (`cargo test`)

Rust has a built-in test framework that requires no external dependencies.

**Usage:**
```bash
# Run all tests
cargo test

# Run tests with output
cargo test -- --nocapture

# Run specific test
cargo test test_name

# Run tests in release mode
cargo test --release
```

**Test Attributes:**
```rust
#[test]
fn test_basic() {
    assert_eq!(2 + 2, 4);
}

#[test]
#[should_panic(expected = "panic message")]
fn test_panic() {
    panic!("panic message");
}

#[test]
#[ignore]
fn expensive_test() {
    // Long-running test
}
```

### 4.2 cargo-nextest (Next-Generation Test Runner)

[cargo-nextest](https://github.com/nextest-rs/nextest) is a next-generation test runner for Rust with significant improvements over `cargo test`.

**Key Features:**
- **60% faster** than `cargo test` on average
- Runs each test in a separate process (better isolation)
- Better output formatting
- JUnit XML output for CI integration
- Retries for flaky tests
- Test partitioning for parallel CI

**Installation:**
```bash
cargo install cargo-nextest
```

**Usage:**
```bash
# Run all tests
cargo nextest run

# Run with retries for flaky tests
cargo nextest run --retries 2

# Generate JUnit XML report
cargo nextest run --profile ci
```

**Configuration (`.config/nextest.toml`):**
```toml
[profile.default]
retries = 0
test-threads = "num-cpus"

[profile.ci]
retries = 2
fail-fast = false
```

**Statistics:**
- 2.8k GitHub stars
- 391 releases
- Latest version: 0.9.121 (actively maintained)
- Minimum Rust version: 1.41 (to run), 1.89 (to build)

**Sources:**
- https://github.com/nextest-rs/nextest
- https://nexte.st/

### 4.3 Property-Based Testing

**proptest** - Property-based testing library:
```toml
[dev-dependencies]
proptest = "1.4"
```

**quickcheck** - Another property-based testing library:
```toml
[dev-dependencies]
quickcheck = "1.0"
quickcheck_macros = "1.0"
```

## 5. Code Coverage

### 5.1 cargo-llvm-cov (Recommended)

`cargo-llvm-cov` is the officially recommended tool for measuring code coverage in Rust. It uses LLVM's source-based code coverage.

**Installation:**
```bash
cargo install cargo-llvm-cov
```

**Usage:**
```bash
# Run tests with coverage
cargo llvm-cov

# Generate HTML report
cargo llvm-cov --html

# Generate JSON report (for CI)
cargo llvm-cov --json --output-path coverage.json

# Generate lcov format
cargo llvm-cov --lcov --output-path lcov.info
```

**Output Formats:**
- Text (terminal)
- HTML
- JSON
- LCOV
- Cobertura

### 5.2 cargo-tarpaulin

`cargo-tarpaulin` is a code coverage tool specifically designed for Rust.

**Installation:**
```bash
cargo install cargo-tarpaulin
```

**Usage:**
```bash
# Run coverage
cargo tarpaulin

# Generate HTML report
cargo tarpaulin --out Html

# Generate multiple formats
cargo tarpaulin --out Html --out Xml
```

**Platform Support:**
- Linux: Full support
- macOS: Limited support
- Windows: Not supported

**Sources:**
- https://www.rustprojectprimer.com/measure/coverage.html
- https://github.com/taiki-e/cargo-llvm-cov
- https://github.com/xd009642/tarpaulin

## 6. Security Auditing

### 6.1 cargo-audit

`cargo-audit` audits `Cargo.lock` files for crates with security vulnerabilities.

**Installation:**
```bash
cargo install cargo-audit
```

**Usage:**
```bash
# Audit dependencies
cargo audit

# Ignore specific advisories
cargo audit --ignore RUSTSEC-2017-0001

# Generate JSON output
cargo audit --json
```

**Configuration (`audit.toml`):**
```toml
[advisories]
ignore = ["RUSTSEC-2020-0001"]
informational_warnings = ["unmaintained"]

[output]
format = "terminal"
```

### 6.2 cargo-deny

`cargo-deny` is a more comprehensive tool that checks:
- Security vulnerabilities
- License compliance
- Banned dependencies
- Duplicate dependencies
- Source restrictions

**Installation:**
```bash
cargo install cargo-deny
```

**Usage:**
```bash
# Check all
cargo deny check

# Check specific category
cargo deny check licenses
cargo deny check advisories
cargo deny check bans
```

**Configuration (`deny.toml`):**
```toml
[advisories]
vulnerability = "deny"
unmaintained = "warn"

[licenses]
allow = ["MIT", "Apache-2.0", "BSD-3-Clause"]
copyleft = "deny"

[bans]
multiple-versions = "warn"
deny = [
    { name = "openssl" }
]
```

**Sources:**
- https://github.com/RustSec/advisory-db
- https://rustsec.org/
- https://github.com/EmbarkStudios/cargo-deny

## 7. Documentation

### 7.1 rustdoc (Built-in)

Rust has built-in documentation generation via `rustdoc`.

**Usage:**
```bash
# Generate documentation
cargo doc

# Generate and open in browser
cargo doc --open

# Include private items
cargo doc --document-private-items
```

**Documentation Comments:**
```rust
/// This is a documentation comment for the following item.
///
/// # Examples
///
/// ```
/// let result = my_function(5);
/// assert_eq!(result, 10);
/// ```
pub fn my_function(x: i32) -> i32 {
    x * 2
}
```

### 7.2 Documentation Best Practices

- Use `///` for item documentation
- Use `//!` for module-level documentation
- Include examples in doc comments (they're tested!)
- Use `#[doc(hidden)]` for internal items
- Enable `#![warn(missing_docs)]` in `lib.rs`

## 8. Monorepo Integration

### 8.1 Cargo Workspaces

Cargo Workspaces are the standard way to manage multiple Rust packages in a monorepo.

**Root `Cargo.toml`:**
```toml
[workspace]
members = [
    "crates/core",
    "crates/cli",
    "crates/lib",
]
resolver = "2"

[workspace.package]
version = "0.1.0"
edition = "2021"
license = "MIT"
authors = ["Your Name <you@example.com>"]

[workspace.dependencies]
serde = { version = "1.0", features = ["derive"] }
tokio = { version = "1.0", features = ["full"] }
```

**Member `Cargo.toml`:**
```toml
[package]
name = "my-crate"
version.workspace = true
edition.workspace = true

[dependencies]
serde.workspace = true
core = { path = "../core" }
```

**Benefits:**
- Shared dependency versions
- Single `Cargo.lock` for all crates
- Build all crates with one command
- Shared target directory

### 8.2 Integration with Python (PyO3 + Maturin)

[PyO3](https://pyo3.rs/) is the standard library for Rust-Python bindings. [Maturin](https://github.com/PyO3/maturin) is the build tool.

**Cargo.toml:**
```toml
[package]
name = "my-rust-lib"
version = "0.1.0"
edition = "2021"

[lib]
name = "my_rust_lib"
crate-type = ["cdylib"]

[dependencies]
pyo3 = { version = "0.26", features = ["extension-module"] }
```

**Rust code:**
```rust
use pyo3::prelude::*;

#[pyfunction]
fn sum_as_string(a: usize, b: usize) -> PyResult<String> {
    Ok((a + b).to_string())
}

#[pymodule]
fn my_rust_lib(_py: Python, m: &PyModule) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(sum_as_string, m)?)?;
    Ok(())
}
```

**Build with Maturin:**
```bash
pip install maturin
maturin develop  # Development build
maturin build    # Release build
```

**Monorepo Structure:**
```
my-monorepo/
├── Cargo.toml           # Workspace root
├── pyproject.toml       # Python project config
├── crates/
│   ├── core/           # Pure Rust library
│   └── python-bindings/ # PyO3 bindings
└── python/
    └── my_package/     # Python package
```

**Sources:**
- https://pyo3.rs/v0.26.0/
- https://github.com/PyO3/maturin

### 8.3 Integration with C++ (CXX)

[CXX](https://cxx.rs/) provides safe interop between Rust and C++.

**Cargo.toml:**
```toml
[dependencies]
cxx = "1.0"

[build-dependencies]
cxx-build = "1.0"
```

**Rust code:**
```rust
#[cxx::bridge]
mod ffi {
    extern "Rust" {
        fn rust_function() -> i32;
    }

    unsafe extern "C++" {
        include!("my_cpp_lib.h");
        fn cpp_function() -> i32;
    }
}

fn rust_function() -> i32 {
    42
}
```

**Monorepo Structure:**
```
my-monorepo/
├── Cargo.toml
├── CMakeLists.txt       # C++ build
├── crates/
│   └── rust-lib/
├── cpp/
│   ├── include/
│   └── src/
└── bindings/
    └── cxx-bridge/
```

#### Alternative: cbindgen

For C-compatible FFI, use [cbindgen](https://github.com/mozilla/cbindgen) to generate C/C++ headers from Rust code.

```bash
cargo install cbindgen
cbindgen --config cbindgen.toml --crate my_crate --output my_crate.h
```

**Sources:**
- https://cxx.rs/
- https://github.com/mozilla/cbindgen

### 8.4 Multi-Language Monorepo Best Practices

1. **Use a top-level build orchestrator** (e.g., `just`, `make`, or `nx`)
2. **Separate language-specific directories:**
   ```
   monorepo/
   ├── rust/           # Rust workspace
   ├── python/         # Python packages
   ├── cpp/            # C++ code
   └── justfile        # Top-level orchestration
   ```

3. **Shared tooling configuration:**
   - `.pre-commit-config.yaml` with hooks for all languages
   - Unified CI/CD pipeline

4. **Version management:**
   - Use workspace inheritance in Cargo
   - Coordinate versions across languages

## 9. Recommended Justfile for Rust Projects

Based on the existing templates in this repository, here's a recommended justfile for Rust projects:

```just
set shell := ["bash", "-eu", "-o", "pipefail", "-c"]

default: help

help:
    just --list

# Setup development environment
setup: ensure-tools install-hooks

# Build the project
build:
    cargo build

build-release:
    cargo build --release

# Run tests
test:
    cargo nextest run

test-coverage:
    cargo llvm-cov --html

# Format code
format:
    cargo fmt --all

# Lint code
lint:
    cargo clippy --all-targets --all-features -- -D warnings

# Run all checks (format check + lint + test)
validate:
    cargo fmt --all -- --check
    cargo clippy --all-targets --all-features -- -D warnings
    cargo nextest run

# Security audit
audit:
    cargo audit
    cargo deny check

# Generate documentation
docs:
    cargo doc --open

# Clean build artifacts
clean:
    cargo clean

[private]
ensure-tools:
    #!/usr/bin/env bash
    command -v cargo-nextest >/dev/null 2>&1 || cargo install cargo-nextest
    command -v cargo-llvm-cov >/dev/null 2>&1 || cargo install cargo-llvm-cov
    command -v cargo-audit >/dev/null 2>&1 || cargo install cargo-audit
    command -v cargo-deny >/dev/null 2>&1 || cargo install cargo-deny

[private]
install-hooks:
    #!/usr/bin/env bash
    if [ -d .git ]; then
      prek install --install-hooks
    fi
```

## 10. Comparison with Existing Templates

The existing Cookiecutter templates in this repository use:

| Feature | Python Templates | C++ Templates | Recommended for Rust |
|---------|-----------------|---------------|---------------------|
| Formatter | ruff | clang-format | rustfmt |
| Linter | ruff, pyright | clang-tidy | clippy |
| Test Runner | pytest | GoogleTest | cargo-nextest |
| Coverage | coverage.py | gcovr/llvm-cov | cargo-llvm-cov |
| Pre-commit | prek | prek | prek |
| Build System | poetry | CMake + Conan | Cargo |
| Orchestration | just | just | just |

**Key Observations:**
- Rust's tooling is more integrated (all official tools work together seamlessly)
- No need for external package managers like Conan (Cargo handles everything)
- The `just` orchestration pattern from existing templates works well for Rust
- `prek` (used in existing templates) is actually written in Rust and works well for Rust projects

## 11. Summary of Recommended Tools

| Category | Tool | Installation | Command |
|----------|------|--------------|---------|
| Formatter | rustfmt | `rustup component add rustfmt` | `cargo fmt` |
| Linter | clippy | `rustup component add clippy` | `cargo clippy` |
| Test Runner | cargo-nextest | `cargo install cargo-nextest` | `cargo nextest run` |
| Coverage | cargo-llvm-cov | `cargo install cargo-llvm-cov` | `cargo llvm-cov` |
| Security | cargo-audit | `cargo install cargo-audit` | `cargo audit` |
| License Check | cargo-deny | `cargo install cargo-deny` | `cargo deny check` |
| Pre-commit | prek | `pipx install prek` | `prek run --all-files` |
| Documentation | rustdoc | Built-in | `cargo doc` |

## 12. Tooling Provisioning

This section covers how to provision Rust tooling on a per-folder basis without affecting the system globally. This is essential for reproducible development environments and aligns with the existing patterns used in C++ templates (Spack) and Python templates (mise-en-place).

### 12.1 Provisioning Strategy Overview

The provisioning strategy has two phases:

1. **Discovery Phase:** Check if compatible tools are already installed (system-wide or user-local)
2. **Provisioning Phase:** If tools are missing or outdated, install them in a per-folder environment

**Key Requirements:**
- Per-folder isolation (no global system changes)
- Support for specific version pinning
- Reproducible across different machines
- Integration with existing template patterns (Spack, mise-en-place)

### 12.2 Spack-based Provisioning

Spack provides a `rust` package that can be used for per-folder Rust tooling provisioning.

**Spack Rust Package:**
- **Available versions:** 1.60.0 to 1.92.0 (as of January 2025)
- **Variants:**
  - `+dev` - Includes rustfmt, clippy, and rust-analyzer (recommended for development)
  - `+analysis` - Includes rust-analyzer only
  - `+clippy` - Includes clippy only
  - `+rustfmt` - Includes rustfmt only
  - `+src` - Includes Rust source code (for IDE support)
  - `+extra_targets` - Additional compilation targets

**Example `spack.yaml` for Rust project:**
```yaml
---
# Spack environment for Rust project
# This file defines system-level dependencies managed by Spack.
spack:
  specs:
    # Rust toolchain with development tools
    # Using +dev variant to include rustfmt, clippy, and rust-analyzer
    - "rust@{{cookiecutter._rust_version}}+dev+src"

    # Additional cargo tools (installed separately)
    # Note: cargo-nextest, cargo-llvm-cov, etc. are not in Spack
    # and should be installed via `cargo install`

  # Create a unified view with symlinks for easy PATH integration
  view:
    default:
      root: .spack-env/view
      link: roots

  concretizer:
    unify: when_possible
```

**Spack Provisioning Script Pattern:**

Following the pattern from [`templates/simple-cpp23/{{cookiecutter.project_slug}}/scripts/spack-ensure.sh`](templates/simple-cpp23/{{cookiecutter.project_slug}}/scripts/spack-ensure.sh), a Rust-specific version would:

1. Check if Spack is installed
2. Validate Rust version meets project requirements
3. Check for compatible installed versions (major version match)
4. Install via Spack if needed
5. Generate activation script

**Rust Version Compatibility Rules:**
- For Rust, **major.minor** version match is recommended (e.g., 1.85.x matches 1.85)
- This is because Rust has a 6-week release cycle with potential breaking changes in minor versions

**Advantages of Spack:**
- Consistent with existing C++ templates
- Handles complex dependency graphs
- Supports multiple versions side-by-side
- Works well in HPC environments

**Disadvantages of Spack:**
- Slower initial setup (compilation from source)
- Limited cargo tool support (only core Rust toolchain)
- Cargo tools (nextest, llvm-cov, etc.) must be installed separately

### 12.3 mise-en-place Provisioning

mise-en-place (formerly rtx) provides a simpler approach for Rust tooling provisioning using rustup under the hood.

**mise-en-place Rust Support:**
- Uses rustup as the backend
- Supports per-folder configuration via `mise.toml` or `.mise.toml`
- Supports component installation (rustfmt, clippy, rust-analyzer)
- Supports profile selection (minimal, default, complete)
- Supports target installation for cross-compilation

**Example `mise.toml` for Rust project:**
```toml
[tools]
# Rust toolchain with specific version
rust = "1.85.0"

# Alternative: use "stable", "beta", or "nightly"
# rust = "stable"

[tools.rust]
# Components to install (rustfmt and clippy are included by default in "default" profile)
components = ["rustfmt", "clippy", "rust-analyzer", "rust-src"]

# Profile: minimal, default, or complete
profile = "default"

# Additional targets for cross-compilation (optional)
# targets = ["wasm32-unknown-unknown", "x86_64-unknown-linux-musl"]

[env]
# Per-folder isolation for rustup and cargo
# This ensures the toolchain is installed in the project directory
MISE_RUSTUP_HOME = "{{config_root}}/.mise/rustup"
MISE_CARGO_HOME = "{{config_root}}/.mise/cargo"

# Add cargo bin to PATH
_.path = ["{{config_root}}/.mise/cargo/bin"]
```

**Per-Folder Isolation:**

mise-en-place supports per-folder isolation via environment variables:
- `MISE_RUSTUP_HOME` - Directory for rustup installation
- `MISE_CARGO_HOME` - Directory for cargo cache and installed binaries

When set to project-local paths, all Rust tooling is installed within the project directory, achieving true per-folder isolation.

**mise Provisioning Script Pattern:**
```bash
#!/usr/bin/env bash
# mise-ensure.sh - Ensure mise is installed and Rust environment is ready

set -euo pipefail

MISE_VERSION="2025.1.0"  # Minimum required version

# Check if mise is installed
if ! command -v mise >/dev/null 2>&1; then
    echo "mise not found. Please install mise first:"
    echo "  curl https://mise.run | sh"
    exit 1
fi

# Trust the mise.toml file (required for env vars)
mise trust

# Install tools defined in mise.toml
mise install

# Install additional cargo tools
mise exec -- cargo install cargo-nextest cargo-llvm-cov cargo-audit cargo-deny

echo "Rust environment ready!"
```

**Advantages of mise-en-place:**
- Faster setup (uses pre-built binaries via rustup)
- Native rustup integration
- Simple configuration
- Per-folder isolation with `MISE_RUSTUP_HOME` and `MISE_CARGO_HOME`
- Consistent with existing Python templates

**Disadvantages of mise-en-place:**
- Requires mise to be installed globally (or per-user)
- Less suitable for HPC environments
- Depends on rustup infrastructure

### 12.4 Hybrid Approach (Recommended)

For maximum flexibility, a hybrid approach is recommended:

1. **Discovery:** Check for existing Rust installation (system, rustup, or Spack)
2. **Preference Order:**
   - If mise is available and preferred: use mise-en-place
   - If Spack is available and preferred: use Spack
   - Fallback: install via rustup directly

**Example Discovery Script:**
```bash
#!/usr/bin/env bash
# rust-ensure.sh - Ensure Rust toolchain is available

set -euo pipefail

REQUIRED_RUST_VERSION="1.85"

# Check if rustc is available and meets version requirements
check_rust_version() {
    if command -v rustc >/dev/null 2>&1; then
        local version
        version=$(rustc --version | grep -oE '[0-9]+\.[0-9]+\.[0-9]+')
        local major_minor="${version%.*}"

        if [[ "$major_minor" == "$REQUIRED_RUST_VERSION" ]]; then
            echo "Found compatible Rust: $version"
            return 0
        fi
    fi
    return 1
}

# Check if required components are available
check_components() {
    command -v rustfmt >/dev/null 2>&1 && \
    command -v cargo-clippy >/dev/null 2>&1
}

# Main logic
if check_rust_version && check_components; then
    echo "Rust environment is ready"
    exit 0
fi

# Provisioning needed
if command -v mise >/dev/null 2>&1 && [[ -f "mise.toml" ]]; then
    echo "Provisioning via mise..."
    mise trust && mise install
elif command -v spack >/dev/null 2>&1 && [[ -f "spack.yaml" ]]; then
    echo "Provisioning via Spack..."
    spack -e . install
else
    echo "No provisioning method available. Please install mise or Spack."
    exit 1
fi
```

### 12.5 Cargo Tools Installation

Regardless of the provisioning method, additional cargo tools need to be installed separately:

```bash
# Essential development tools
cargo install cargo-nextest      # Fast test runner
cargo install cargo-llvm-cov     # Code coverage
cargo install cargo-audit        # Security audit
cargo install cargo-deny         # License and dependency checks
cargo install cargo-watch        # File watcher for development
cargo install cargo-edit         # Add/remove/upgrade dependencies
```

**Integration with Provisioning:**

These tools should be installed after the base Rust toolchain is provisioned:

```bash
# In spack-ensure.sh or mise-ensure.sh
install_cargo_tools() {
    local tools=(
        "cargo-nextest"
        "cargo-llvm-cov"
        "cargo-audit"
        "cargo-deny"
    )

    for tool in "${tools[@]}"; do
        if ! command -v "${tool#cargo-}" >/dev/null 2>&1; then
            echo "Installing $tool..."
            cargo install "$tool"
        fi
    done
}
```

### 12.6 Comparison of Provisioning Methods

| Feature | Spack | mise-en-place | rustup (direct) |
|---------|-------|---------------|-----------------|
| Per-folder isolation | ✅ (spack.yaml) | ✅ (MISE_*_HOME) | ❌ (user-global) |
| Pre-built binaries | ❌ (builds from source) | ✅ | ✅ |
| Setup speed | Slow (minutes) | Fast (seconds) | Fast (seconds) |
| HPC compatibility | ✅ Excellent | ⚠️ Limited | ⚠️ Limited |
| Component support | ✅ (+dev variant) | ✅ (components) | ✅ (components) |
| Cargo tools | ❌ (separate install) | ❌ (separate install) | ❌ (separate install) |
| Existing template pattern | ✅ (C++ templates) | ✅ (Python templates) | ❌ |

### 12.7 Recommended Approach for Cookiecutter Template

Based on the analysis, the recommended approach for the Rust Cookiecutter template is:

1. **Primary Method:** mise-en-place with per-folder isolation
   - Faster setup
   - Simpler configuration
   - Consistent with Python templates

2. **Alternative Method:** Spack (for HPC environments)
   - Provide `spack.yaml` as an alternative
   - Consistent with C++ templates

3. **Discovery Script:** Check for existing compatible Rust installation first
   - Avoid unnecessary provisioning if tools are already available

**Template Structure:**
```
rust-project/
├── mise.toml              # Primary: mise-en-place configuration
├── spack.yaml             # Alternative: Spack configuration
├── scripts/
│   ├── rust-ensure.sh     # Discovery and provisioning script
│   └── install-cargo-tools.sh  # Cargo tools installation
├── justfile               # Build orchestration
├── Cargo.toml
└── src/
```

**Sources:**
- https://spack.readthedocs.io/en/latest/package_list.html#rust
- https://mise.jdx.dev/lang/rust.html
- https://github.com/jdx/mise
- https://rustup.rs/

## 13. Sources

### Pre-commit and Hooks
- https://heuristicpedals.com/blog/posts/rust-pre-commits/ (June 2024)
- https://github.com/doublify/pre-commit-rust
- https://github.com/j178/prek

### Formatters and Linters
- https://codeforgeek.com/rustfmt-and-clippy-in-rust/ (June 2025)
- https://github.com/rust-lang/rust-clippy
- https://rust-lang.github.io/rustfmt/

### Testing
- https://github.com/nextest-rs/nextest (2.8k stars, actively maintained)
- https://nexte.st/

### Coverage
- https://www.rustprojectprimer.com/measure/coverage.html
- https://github.com/taiki-e/cargo-llvm-cov
- https://github.com/xd009642/tarpaulin

### Security
- https://rustsec.org/
- https://github.com/RustSec/advisory-db
- https://github.com/EmbarkStudios/cargo-deny

### Monorepo and Multi-Language Integration
- https://www.slingacademy.com/article/developing-monorepos-with-cargo-workspaces-in-rust/ (January 2025)
- https://doc.rust-lang.org/book/ch14-03-cargo-workspaces.html
- https://pyo3.rs/v0.26.0/ (August 2025)
- https://cxx.rs/
- https://github.com/mozilla/cbindgen
