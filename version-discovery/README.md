# Spack Version Discovery

A Python-based version discovery mechanism for Spack-managed tools in cookiecutter templates.

## Overview

This package provides a unified, extensible mechanism for discovering tool versions from multiple sources:

1. **System PATH** - Tools already installed and available in the system
2. **Spack Installed** - Packages installed via Spack
3. **Spack Buildcache** - Pre-built binaries available in Spack buildcaches
4. **Spack Repository** - All versions available in Spack's package repository

## Features

- **TOML-based metafiles** - Define tool requirements in a declarative format
- **Multiple version sources** - Discover versions from PATH, Spack, buildcaches, and repositories
- **Version selection** - Intelligent selection based on constraints and preferences
- **Rich CLI** - Interactive terminal UI with progress indicators
- **Pydantic models** - Type-safe data validation
- **Async support** - Efficient parallel version discovery

## Installation

```bash
pip install spack-version-discovery
```

Or with Poetry:

```bash
poetry add spack-version-discovery
```

## Usage

### CLI

```bash
# Discover versions for a template metafile
spack-version-discovery discover template-meta.toml

# Show available versions for a specific tool
spack-version-discovery show python

# Interactive mode
spack-version-discovery interactive template-meta.toml
```

### Python API

```python
from spack_version_discovery import VersionDiscoveryService
from spack_version_discovery.models import ToolRequirement

# Create service
service = VersionDiscoveryService()

# Discover versions for a tool
requirement = ToolRequirement(name="python", version_constraint=">=3.10")
versions = await service.discover_versions(requirement)

# Select best version
selected = service.select_version(versions, requirement)
```

## Template Metafile Format

```toml
[template]
name = "my-python-project"
version = "1.0.0"

[tools.python]
version = ">=3.10"
required = true

[tools.cmake]
version = ">=3.20"
required = false
```

## Development

```bash
# Setup development environment
just setup

# Run tests
just test

# Run type checking
just typecheck

# Format code
just format
```

## License

MIT
