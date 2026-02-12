# Rust/Cargo project recipes
# This module provides recipes for Cargo-based Rust projects

# Ensure Rust toolchain is available (via mise or Spack)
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

# Ensure cargo tools are installed (nextest, llvm-cov, audit, deny, watch)
[private]
ensure-cargo-tools:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -f "scripts/install-cargo-tools.sh" ]; then
      bash scripts/install-cargo-tools.sh
    else
      # Fallback: install minimal tools inline
      install_if_missing() {
        local tool="$1"
        local bin_name="${tool#cargo-}"
        if ! cargo "$bin_name" --version >/dev/null 2>&1; then
          echo "Installing $tool..."
          cargo install --locked "$tool"
        fi
      }
      install_if_missing cargo-nextest
      install_if_missing cargo-llvm-cov
    fi

# Build the project
build-rust:
    cargo build

# Build in release mode
build-release-rust:
    cargo build --release

# Run unit and integration tests with nextest
test-rust: ensure-cargo-tools
    cargo nextest run

# Run tests with standard cargo test (for doc tests)
test-doc-rust:
    cargo test --doc

# Lint with clippy
lint-rust:
    cargo clippy --all-targets --all-features -- -D warnings

# Run security audit (cargo-audit and cargo-deny)
audit-rust: ensure-cargo-tools
    #!/usr/bin/env bash
    set -euo pipefail
    echo "==> Running cargo audit..."
    cargo audit
    echo "==> Running cargo deny check..."
    cargo deny check
    echo "==> Security audit complete"

# Generate HTML coverage report
coverage-report-rust: ensure-cargo-tools
    #!/usr/bin/env bash
    set -euo pipefail
    cargo llvm-cov --html
    echo "Coverage report: target/llvm-cov/html/index.html"

# Check coverage threshold (default: 80%)
coverage-check-rust min="80": ensure-cargo-tools
    #!/usr/bin/env bash
    set -euo pipefail
    min="{{ min }}"

    # Get coverage percentage from JSON output
    output=$(cargo llvm-cov --json 2>/dev/null)
    pct=$(echo "$output" | jq -r '.data[0].totals.lines.percent // 0')

    echo "Coverage: ${pct}% (required: ${min}%)"

    if (( $(echo "$pct < $min" | bc -l) )); then
      echo "Coverage threshold not met" >&2
      exit 2
    fi
    echo "Coverage threshold met"

# Run formatting hooks for Rust projects
format-rust: install-prek
    #!/usr/bin/env bash
    set -euo pipefail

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

# Run all prek hooks for Rust projects
validate-rust: format-rust
    #!/usr/bin/env bash
    set -euo pipefail
    echo "==> Running all prek hooks"
    prek run --all-files

# Upgrade Cargo dependencies
upgrade-cargo-dependencies:
    cargo update

# Clean Rust build artifacts
clean-rust:
    #!/usr/bin/env bash
    set -euo pipefail
    cargo clean
    rm -rf target/ .coverage/ 2>/dev/null || true

# Build and package for distribution
package-rust:
    cargo build --release

# Watch for changes and rebuild
watch-rust:
    cargo watch -x build

# Watch for changes and run tests
watch-test-rust:
    cargo watch -x 'nextest run'
