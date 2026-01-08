<!-- markdownlint-disable MD013 -->

# {{ cookiecutter.project_name }}

{{ cookiecutter.project_description }}

## Project Structure

<!-- markdownlint-disable MD040 -->

```text
{{ cookiecutter.project_slug }}/
├── bin/                    # Executable scripts
│   └── {{ cookiecutter.project_slug }}  # Main CLI script
├── lib/                    # Library functions (sourced by scripts)
│   └── common.sh           # Common utility functions
├── tests/                  # Bats test files
│   ├── test_helper.bash    # Test helper functions
│   └── main.bats           # Main test file
├── scripts/                # Development/build scripts
│   └── test-package.sh     # Package testing script
├── .pre-commit-config.yaml # Pre-commit hooks configuration
├── justfile                # Task runner recipes
└── README.md               # This file
```

## Requirements

- **Bash** {{ cookiecutter.bash_version }}+
- **bats-core** - Bash Automated Testing System
- **shellcheck** - Static analysis tool for shell scripts
- **shfmt** - Shell script formatter
- **pre-commit** - Git hooks framework

### Installing Dependencies

On Ubuntu/Debian:

```bash
sudo apt update
sudo apt install shellcheck bats
# shfmt via snap or go install
sudo snap install shfmt
# or: go install mvdan.cc/sh/v3/cmd/shfmt@latest
```

On macOS:

```bash
brew install shellcheck bats-core shfmt
```

## Quick Start

```bash
# Setup development environment (installs pre-commit hooks)
just setup

# Run tests
just test

# Run shellcheck linting
just lint

# Format shell scripts
just format

# Run all pre-commit hooks
just validate
```

## Development Workflow

### Running Tests

Tests are written using [bats-core](https://github.com/bats-core/bats-core):

```bash
# Run all tests
just test

# Run a specific test file
bats tests/main.bats
```

### Linting

[ShellCheck](https://www.shellcheck.net/) is used for static analysis:

```bash
# Run shellcheck on all scripts
just lint
```

### Formatting

[shfmt](https://github.com/mvdan/sh) is used for consistent formatting:

```bash
# Format all scripts
just format

# Check formatting without modifying
just format-check
```

### Pre-commit Hooks

This project uses pre-commit hooks to ensure code quality:

```bash
# Install hooks
just setup

# Run all hooks manually
just validate
```

## Upgrading Dependencies

The project provides recipes to upgrade various dependency categories.
You can upgrade all dependencies at once or selectively upgrade
specific categories.

### Upgrade all dependencies

To upgrade all project dependencies (pre-commit hooks):

```bash
just upgrade-dependencies
```

### Upgrade individual dependency categories

#### Pre-commit hooks

Updates `.pre-commit-config.yaml` with the newest hook versions
(pinned to commit hashes for reproducibility):

```bash
just upgrade-pre-commit-dependencies
```

> **Note:** Upgrading pre-commit hooks may introduce new linting rules
> that require code changes. Run `just validate` after upgrading to
> check for any issues.

## Writing Tests

Create test files in the `tests/` directory with `.bats` extension:

```bash
#!/usr/bin/env bats

# Load test helpers
load 'test_helper'

@test "example test" {
  run echo "hello"
  [ "$status" -eq 0 ]
  [ "$output" = "hello" ]
}

@test "main script runs without errors" {
  run bin/{{ cookiecutter.project_slug }}
  [ "$status" -eq 0 ]
}
```

## Library Functions

Common functions are defined in `lib/common.sh` and can be sourced:

```bash
#!/usr/bin/env bash
source "$(dirname "${BASH_SOURCE[0]}")/../lib/common.sh"

# Use library functions
log_info "Starting script..."
```

## License

Copyright © {{ cookiecutter.author_name }}

## Author

{{ cookiecutter.author_name }} <{{ cookiecutter.author_email }}>