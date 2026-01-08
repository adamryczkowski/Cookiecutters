# {{ cookiecutter.project_name }}

{{ cookiecutter.project_description }}

## Overview

This is an MCP (Model Context Protocol) server built with [FastMCP](https://github.com/jlowin/fastmcp). It provides tools, resources, and prompts that AI agents can use to interact with your system.

## Features

- **Tools**: Callable functions that AI agents can invoke
- **Resources**: Read-only data sources for context
- **Prompts**: Reusable prompt templates

## Quick Start

### Prerequisites

- Python {{ cookiecutter._python_version }}+
- [Poetry](https://python-poetry.org/) for dependency management
- [Just](https://github.com/casey/just) command runner (optional but recommended)

### Installation

```bash
# Clone the repository
git clone https://github.com/{{ cookiecutter.github_username }}/{{ cookiecutter._project_slug }}.git
cd {{ cookiecutter._project_slug }}

# Setup development environment
just setup
```

### Running the Server

#### Stdio Transport (Default)

For use with AI agents that communicate via stdio:

```bash
just serve
# or
poetry run {{ cookiecutter._project_slug }} serve
```

#### HTTP Transport (Shared Mode)

For running as a shared service accessible by multiple clients:

```bash
just serve-http
# or
poetry run {{ cookiecutter._project_slug }} serve --transport streamable-http --port {{ cookiecutter.mcp_server_port }}
```

### Development Mode

Use FastMCP's development tools for interactive testing:

```bash
just dev
```

## Configuration

### Environment Variables

Configuration can be set via environment variables with the `{{ cookiecutter.package_name | upper }}_` prefix:

| Variable | Description | Default |
|----------|-------------|---------|
| `{{ cookiecutter.package_name | upper }}_MCP_SERVER_NAME` | Server name | `{{ cookiecutter._project_slug }}` |
| `{{ cookiecutter.package_name | upper }}_MCP_SERVER_PORT` | HTTP server port | `{{ cookiecutter.mcp_server_port }}` |
| `{{ cookiecutter.package_name | upper }}_LOG_LEVEL` | Logging level | `INFO` |
| `{{ cookiecutter.package_name | upper }}_DEBUG_MODE` | Enable debug mode | `false` |

You can also create a `.env` file in the project root.

## VS Code / Cursor Integration

### Stdio Mode (Recommended for Single User)

Add to your VS Code settings:

```json
{
  "mcp.servers": {
    "{{ cookiecutter._project_slug }}": {
      "command": "{{ cookiecutter._project_slug }}",
      "args": ["serve"]
    }
  }
}
```

### HTTP Mode (Shared Server)

First, start the server:

```bash
just serve-http
```

Then configure VS Code:

```json
{
  "mcp.servers": {
    "{{ cookiecutter._project_slug }}": {
      "url": "http://127.0.0.1:{{ cookiecutter.mcp_server_port }}/mcp"
    }
  }
}
```

## Available Tools

| Tool | Description |
|------|-------------|
| `hello` | Say hello to someone |
| `add_numbers` | Add two numbers together |
| `echo` | Echo a message back |

## Development

### Running Tests

```bash
# Run all tests with coverage
just test

# Run only unit tests
just test-unit

# Run only integration tests
just test-integration
```

### Code Quality

```bash
# Format code
just format

# Run all pre-commit hooks
just validate

# Type checking
just typecheck
```

### Building

```bash
# Build wheel package
just package

# Test the built package
just test-package
```

## Upgrading Dependencies

The project provides recipes to upgrade various dependency categories. You can upgrade all dependencies at once or selectively upgrade specific categories.

### Upgrade all dependencies

To upgrade all project dependencies (Poetry packages and pre-commit hooks):

```bash
just upgrade-dependencies
```

### Upgrade individual dependency categories

#### Poetry (pip) dependencies

Updates `pyproject.toml` dependencies to their latest compatible versions and regenerates the lock file:

```bash
just upgrade-pip-dependencies
```

> **Note:** This upgrades dependencies within their version constraints. To upgrade to a new major version, edit `pyproject.toml` first.

#### Pre-commit hooks

Updates `.pre-commit-config.yaml` with the newest hook versions (pinned to commit hashes for reproducibility):

```bash
just upgrade-pre-commit-dependencies
```

> **Note:** Upgrading pre-commit hooks may introduce new linting rules that require code changes. Run `just validate` after upgrading to check for any issues.

## Systemd Service (Linux)

To run the MCP server as a systemd user service:

```bash
# Install and start the service
just install-systemd-service

# Check status
systemctl --user status {{ cookiecutter._project_slug }}

# View logs
journalctl --user -u {{ cookiecutter._project_slug }} -f

# Uninstall
just uninstall-systemd-service
```

## Project Structure

```
{{ cookiecutter._project_slug }}/
├── {{ cookiecutter.package_name }}/     # Main package
│   ├── __init__.py
│   ├── cli.py                           # CLI entry point
│   ├── server.py                        # MCP server definition
│   ├── config.py                        # Configuration management
│   ├── constants.py                     # Application constants
│   ├── exceptions.py                    # Custom exceptions
│   ├── tools/                           # MCP tools
│   ├── resources/                       # MCP resources
│   ├── services/                        # Business logic
│   └── models/                          # Pydantic models
├── tests/                               # Test suite
│   ├── unit/                            # Unit tests
│   ├── integration/                     # Integration tests
│   └── e2e/                             # End-to-end tests
├── scripts/                             # Utility scripts
├── pyproject.toml                       # Project configuration
├── justfile                             # Just command runner
└── .pre-commit-config.yaml              # Pre-commit hooks
```

## License

{{ cookiecutter.license }}

## Author

{{ cookiecutter.author_name }} <{{ cookiecutter.author_email }}>
