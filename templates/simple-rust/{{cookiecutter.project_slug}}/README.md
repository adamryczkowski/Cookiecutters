# {{ cookiecutter.project_name }}

{{ cookiecutter.project_description }}

## Features

- Cargo-based build and dependency management
- rustfmt and clippy for formatting and linting
- cargo-nextest for fast test execution
- cargo-llvm-cov for code coverage
- cargo-audit and cargo-deny for security auditing
- Prek hooks (formatting, linting, security)
- Justfile with common developer tasks
- Spack or mise-en-place for Rust toolchain provisioning

## Requirements

- Git (for version control)
- just (command runner)

The following are managed automatically by Spack or mise (installed on first `just setup`):

- Rust {{ cookiecutter._rust_version }}+ (edition {{ cookiecutter._rust_edition }})

The following are installed via pipx:

- prek

## Quickstart

Initialize the development environment:

```bash
just setup
```

Build the project:

```bash
just build
```

Run tests:

```bash
just test
```

Run all prek hooks on all files:

```bash
just validate
```

Build a release binary:

```bash
just build-release
```

Clean build artifacts:

```bash
just clean
```

## Project Layout

```text
{{ cookiecutter.project_slug }}/
├── src/
│   ├── lib.rs          # Library code
│   └── main.rs         # CLI entrypoint
├── tests/
│   └── integration_test.rs
├── scripts/
│   ├── rust-ensure.sh        # Rust toolchain provisioning
│   ├── install-cargo-tools.sh # Cargo tools installation
│   └── test-package.sh       # Package verification
├── .config/
│   └── nextest.toml    # Test runner configuration
├── Cargo.toml          # Project manifest
├── rustfmt.toml        # Formatter configuration
├── clippy.toml         # Linter configuration
├── deny.toml           # Dependency audit configuration
├── justfile            # Task runner
├── spack.yaml          # Spack environment
├── mise.toml           # mise-en-place configuration
├── .pre-commit-config.yaml
├── .gitignore
└── README.md
```

## Development Workflow

### Building

```bash
just build          # Debug build
just build-release  # Release build with optimizations
```

### Testing

```bash
just test           # Run tests with nextest
just test-doc       # Run doc tests
just test-all       # Run all tests (nextest + doc tests)
```

### Code Quality

```bash
just format         # Format code (rustfmt + prek hooks)
just lint           # Run clippy linting
just validate       # Run all prek hooks
just audit          # Run security audit (cargo-audit + cargo-deny)
```

### Coverage

```bash
just coverage-report    # Generate HTML coverage report
just coverage-nextest   # Generate coverage using nextest
just coverage-check 80  # Check coverage threshold (default: 80%)
```

### Packaging

```bash
just package        # Build release binary
just test-package   # Build and verify release binary
```

### Watch Mode

```bash
just watch          # Watch for changes and rebuild
just watch-test     # Watch for changes and run tests
```

## Upgrading Dependencies

The project provides recipes to upgrade various dependency categories:

### Upgrade all dependencies

```bash
just upgrade-dependencies
```

### Upgrade individual categories

```bash
just upgrade-cargo-dependencies   # Update Cargo.lock
just upgrade-spack-dependencies   # Re-concretize Spack environment
just upgrade-prek-dependencies    # Update prek hook versions
```

## Toolchain Provisioning

This project supports two toolchain provisioning methods:

### mise-en-place (recommended)

If [mise](https://mise.jdx.dev/) is installed, run:

```bash
mise trust
mise install
```

### Spack

If [Spack](https://spack.io/) is installed, the environment will be automatically
provisioned on `just setup`. To manually activate:

```bash
source .spack-activate.sh
```

## License

MIT
