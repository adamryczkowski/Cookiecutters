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
├── Cargo.toml          # Project manifest
├── justfile            # Task runner
├── .gitignore
└── README.md
```

## License

MIT
