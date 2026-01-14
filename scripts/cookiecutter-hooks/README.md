# cookiecutter-hooks

Shared library for cookiecutter post-generation hooks.

## Overview

This library provides common utilities used by cookiecutter templates in this repository. It extracts duplicated code from individual template hooks into a single, tested library.

## Installation

```bash
cd scripts/cookiecutter-hooks
poetry install
```

## Usage

```python
from pathlib import Path
from cookiecutter_hooks import (
    PostGenLogger,
    ensure_executable_scripts,
    ensure_trailing_newlines,
    git_init,
    is_monorepo_context,
    run,
)

root = Path.cwd()
logger = PostGenLogger(root)

# Ensure trailing newlines in generated files
messages = ensure_trailing_newlines(root)
logger.log_all(messages)

# Initialize git repository (skipped in monorepo context)
success, message = git_init(root)
logger.log(message)

# Make scripts executable
messages = ensure_executable_scripts(root)
logger.log_all(messages)

# Add next steps
logger.add_next_steps([
    "just setup      # install deps, install pre-commit hooks",
    "just test       # run tests with coverage",
    "just validate   # run pre-commit hooks on all files",
])

# Write log file
logger.write()
```

## API Reference

### Core Module (`cookiecutter_hooks.core`)

- `is_monorepo_context() -> bool`: Check if running in monorepo-builder context (MONOREPO_BUILDER=1).
- `run(cmd: list[str], env: dict | None = None) -> tuple[int, str]`: Run a command and return (returncode, output).
- `ensure_trailing_newlines(root: Path, files: list[str] | None = None) -> list[str]`: Ensure files have exactly one trailing newline.

### Git Module (`cookiecutter_hooks.git`)

- `git_init(root: Path) -> tuple[bool, str]`: Initialize a git repository if none exists.
- `ensure_executable_scripts(root: Path, patterns: list[str] | None = None) -> list[str]`: Make shell scripts executable.

### Logging Module (`cookiecutter_hooks.logging`)

- `PostGenLogger`: Class for collecting and writing post-generation log messages.

## Running Tests

```bash
cd scripts/cookiecutter-hooks
poetry run pytest
```

## License

MIT
