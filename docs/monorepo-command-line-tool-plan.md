# Monorepo Builder Non-Interactive CLI Tool Plan

## Overview

This document describes the plan for extending the monorepo-builder tool with non-interactive command-line capabilities, allowing programmatic monorepo creation without user interaction.

**Date:** 2026-01-18
**Current Version:** monorepo-builder v1.17.0
**CLI Framework:** Typer v0.20.0+ (built on Click 8.0+)
**Package Manager:** Poetry with pyproject.toml

## Goals

1. Enable fully non-interactive monorepo creation via CLI arguments or configuration files
2. Provide commands to list required tools, compatible versions, and cookiecutter arguments
3. Support batch creation of monorepos with multiple subprojects from a single configuration file
4. Maintain backward compatibility with existing interactive commands

---

## Command-Line Interface Design

### Command Structure

```
monorepo-builder [OPTIONS] COMMAND [ARGS]...

Commands:
  create              Create a new monorepo (existing, interactive)
  add                 Add a subproject to existing monorepo (existing, interactive)
  info                Display monorepo information (existing)
  remove              Remove a subproject (existing)
  list-templates      List available templates (existing)

  # New non-interactive commands:
  init                Initialize empty monorepo structure
  add-project         Add a subproject non-interactively
  build               Build complete monorepo from configuration file
  list-tools          List required tools for a template
  list-versions       List compatible versions for a tool
  list-args           List cookiecutter arguments for a template
```

### New Commands

#### 1. `init` - Initialize Empty Monorepo

Initialize an empty monorepo structure in a non-existent directory.

```
monorepo-builder init [OPTIONS] DIRECTORY

Arguments:
  DIRECTORY           Path to create the monorepo (must not exist)

Options:
  --name, -n TEXT     Monorepo name [default: directory name]
  --python-version    Python version to use [default: 3.12]
  --use-spack         Enable Spack for environment management [default: false]
  --use-mise          Enable mise for environment management [default: true]
  --templates-dir     Path to templates directory
  --force, -f         Overwrite if directory exists
```

**Signature:**
```python
def init(
    directory: Annotated[Path, typer.Argument(...)],
    name: Annotated[str | None, typer.Option("--name", "-n")] = None,
    python_version: Annotated[str, typer.Option("--python-version")] = "3.12",
    use_spack: Annotated[bool, typer.Option("--use-spack")] = False,
    use_mise: Annotated[bool, typer.Option("--use-mise")] = True,
    templates_dir: Annotated[Path | None, typer.Option("--templates-dir", "-t")] = None,
    force: Annotated[bool, typer.Option("--force", "-f")] = False,
) -> None: ...
```

#### 2. `add-project` - Add Subproject Non-Interactively

Add a new package to the monorepo using command-line arguments or a configuration file.

```
monorepo-builder add-project [OPTIONS] MONOREPO_DIR

Arguments:
  MONOREPO_DIR        Path to the existing monorepo

Options:
  # Template selection
  --template, -T TEXT          Template name (required unless --config)
  --name, -n TEXT              Subproject name (required unless --config)
  --path, -p TEXT              Subproject path [default: same as name]

  # Cookiecutter arguments (non-private)
  --arg KEY=VALUE              Template argument (repeatable)

  # Version specifications
  --tool-version TOOL=VERSION  Tool version specification (repeatable)
  --tool-source TOOL=SOURCE    Tool source preference (repeatable)

  # Configuration file
  --config, -c PATH            TOML configuration file for this subproject

  # Post-generation actions
  --run-update-prek            Run 'just update-prek' after generation
  --run-validate               Run 'just validate' after generation
  --no-hooks                   Skip cookiecutter hooks

  # Dependencies
  --depends-on TEXT            Dependency on another subproject (repeatable)

  --templates-dir, -t PATH     Templates directory
```

**Signature:**
```python
def add_project(
    monorepo_dir: Annotated[Path, typer.Argument(...)],
    template: Annotated[str | None, typer.Option("--template", "-T")] = None,
    name: Annotated[str | None, typer.Option("--name", "-n")] = None,
    path: Annotated[str | None, typer.Option("--path", "-p")] = None,
    arg: Annotated[list[str], typer.Option("--arg")] = [],
    tool_version: Annotated[list[str], typer.Option("--tool-version")] = [],
    tool_source: Annotated[list[str], typer.Option("--tool-source")] = [],
    config: Annotated[Path | None, typer.Option("--config", "-c")] = None,
    run_update_prek: Annotated[bool, typer.Option("--run-update-prek")] = False,
    run_validate: Annotated[bool, typer.Option("--run-validate")] = False,
    no_hooks: Annotated[bool, typer.Option("--no-hooks")] = False,
    depends_on: Annotated[list[str], typer.Option("--depends-on")] = [],
    templates_dir: Annotated[Path | None, typer.Option("--templates-dir", "-t")] = None,
) -> None: ...
```

#### 3. `build` - Build Complete Monorepo from Configuration

Create a complete monorepo with all subprojects from a configuration file.

```
monorepo-builder build [OPTIONS] CONFIG_FILE

Arguments:
  CONFIG_FILE         Path to the monorepo configuration file (TOML)

Options:
  --output, -o PATH   Output directory [default: from config]
  --templates-dir     Templates directory [default: from config or auto-detect]
  --force, -f         Overwrite existing directory
  --dry-run           Show what would be created without creating
  --parallel, -j INT  Number of parallel subproject generations [default: 1]
```

**Signature:**
```python
def build(
    config_file: Annotated[Path, typer.Argument(...)],
    output: Annotated[Path | None, typer.Option("--output", "-o")] = None,
    templates_dir: Annotated[Path | None, typer.Option("--templates-dir", "-t")] = None,
    force: Annotated[bool, typer.Option("--force", "-f")] = False,
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
    parallel: Annotated[int, typer.Option("--parallel", "-j")] = 1,
) -> None: ...
```

#### 4. `list-tools` - List Required Tools for Template

```
monorepo-builder list-tools [OPTIONS] TEMPLATE

Arguments:
  TEMPLATE            Template name

Options:
  --templates-dir     Templates directory
  --format, -f        Output format: table, json, yaml [default: table]
```

**Signature:**
```python
def list_tools(
    template: Annotated[str, typer.Argument(...)],
    templates_dir: Annotated[Path | None, typer.Option("--templates-dir", "-t")] = None,
    format: Annotated[str, typer.Option("--format", "-f")] = "table",
) -> None: ...
```

#### 5. `list-versions` - List Compatible Versions for Tool

```
monorepo-builder list-versions [OPTIONS] TOOL

Arguments:
  TOOL                Tool name (e.g., python, gcc, node-js)

Options:
  --template          Filter by template requirements
  --constraint, -c    Version constraint (e.g., ">=3.12")
  --source            Filter by source (system_path, spack_installed, mise, etc.)
  --installed-only    Show only installed versions
  --format, -f        Output format: table, json [default: table]
  --limit, -n INT     Maximum versions to show [default: 20]
```

**Signature:**
```python
def list_versions(
    tool: Annotated[str, typer.Argument(...)],
    template: Annotated[str | None, typer.Option("--template")] = None,
    constraint: Annotated[str | None, typer.Option("--constraint", "-c")] = None,
    source: Annotated[str | None, typer.Option("--source")] = None,
    installed_only: Annotated[bool, typer.Option("--installed-only")] = False,
    format: Annotated[str, typer.Option("--format", "-f")] = "table",
    limit: Annotated[int, typer.Option("--limit", "-n")] = 20,
) -> None: ...
```

#### 6. `list-args` - List Cookiecutter Arguments for Template

```
monorepo-builder list-args [OPTIONS] TEMPLATE

Arguments:
  TEMPLATE            Template name

Options:
  --templates-dir     Templates directory
  --include-private   Include private variables (prefixed with _)
  --format, -f        Output format: table, json [default: table]
```

**Signature:**
```python
def list_args(
    template: Annotated[str, typer.Argument(...)],
    templates_dir: Annotated[Path | None, typer.Option("--templates-dir", "-t")] = None,
    include_private: Annotated[bool, typer.Option("--include-private")] = False,
    format: Annotated[str, typer.Option("--format", "-f")] = "table",
) -> None: ...
```

---

## Configuration File Structure

### Recommendation: TOML Format

TOML is recommended for configuration files because:
1. Python 3.11+ includes `tomllib` in the standard library
2. The project already uses TOML for `template-meta.toml` and `pyproject.toml`
3. TOML has a formal specification and is less error-prone than YAML
4. Better support for inline tables and cleaner syntax for nested structures

### Subproject Configuration File (`subproject.toml`)

For use with `add-project --config`:

```toml
# subproject.toml - Configuration for a single subproject

[subproject]
template = "simple-python-1"
name = "my-library"
path = "libs/my-library"  # Optional, defaults to name
dependencies = ["core-lib"]  # Optional

[cookiecutter]
# Non-private cookiecutter arguments
project_name = "My Library"
project_description = "A utility library for the monorepo"
author_name = "Adam"
author_email = "adam@example.com"

[tools]
# Tool version specifications
# Format: tool_name = { version = "X.Y", source = "preferred_source" }
python = { version = "3.12", source = "system_path" }
# Or simple version string:
# python = "3.12"

[tools.gcc]
version = "14"
source = "spack_installed"

[post_generation]
run_update_prek = true
run_validate = false
```

### Monorepo Configuration File (`monorepo.toml`)

For use with `build` command:

```toml
# monorepo.toml - Complete monorepo configuration

[monorepo]
name = "my-awesome-monorepo"
output_directory = "/path/to/output"  # Or relative path
templates_directory = "~/.local/share/Cookiecutters/templates"  # Optional

[environment]
python_version = "3.12"
use_spack = true
use_mise = true

# Subprojects are defined as [[subproject]] array of tables
[[subproject]]
template = "simple-python-1"
name = "core-lib"
path = "libs/core"

[subproject.cookiecutter]
project_description = "Core library with shared utilities"
author_name = "Adam"
author_email = "adam@example.com"

[subproject.tools]
python = "3.12"

[subproject.post_generation]
run_update_prek = true
run_validate = true

[[subproject]]
template = "simple-python-1"
name = "api-service"
path = "services/api"
dependencies = ["core-lib"]

[subproject.cookiecutter]
project_description = "REST API service"
author_name = "Adam"
author_email = "adam@example.com"

[subproject.tools]
python = "3.12"

[[subproject]]
template = "simple-cpp23"
name = "native-lib"
path = "libs/native"

[subproject.cookiecutter]
project_description = "High-performance native library"
author_name = "Adam"

[subproject.tools]
gcc = { version = "14", source = "spack_installed" }
llvm = { version = "18", source = "spack_installed" }
cmake = "3.28"
ninja = "1.11"

[subproject.post_generation]
run_update_prek = true
run_validate = true
```

---

## Module Structure

### New Modules

```
monorepo_builder/
├── cli.py                      # Extended with new commands
├── noninteractive/             # NEW: Non-interactive mode support
│   ├── __init__.py
│   ├── commands.py             # Command implementations
│   ├── config_parser.py        # TOML configuration parsing
│   └── config_models.py        # Pydantic models for configuration
├── core/
│   ├── builder.py              # Extended for non-interactive builds
│   └── ...
├── tools/                      # NEW: Tool discovery integration
│   ├── __init__.py
│   ├── discovery.py            # Integration with spack-version-discovery
│   ├── requirements.py         # Tool requirements extraction
│   └── resolver.py             # Version resolution logic
└── ...
```

### Class and Function Signatures

#### `noninteractive/config_models.py`

```python
from pydantic import BaseModel, Field
from pathlib import Path

class ToolConfig(BaseModel):
    """Configuration for a single tool."""
    version: str
    source: str | None = None

class PostGenerationConfig(BaseModel):
    """Post-generation action configuration."""
    run_update_prek: bool = False
    run_validate: bool = False

class SubprojectConfig(BaseModel):
    """Configuration for a single subproject."""
    template: str
    name: str
    path: str | None = None
    dependencies: list[str] = Field(default_factory=list)
    cookiecutter: dict[str, str] = Field(default_factory=dict)
    tools: dict[str, ToolConfig | str] = Field(default_factory=dict)
    post_generation: PostGenerationConfig = Field(default_factory=PostGenerationConfig)

class EnvironmentConfig(BaseModel):
    """Monorepo environment configuration."""
    python_version: str = "3.12"
    use_spack: bool = False
    use_mise: bool = True

class MonorepoConfig(BaseModel):
    """Complete monorepo configuration."""
    name: str
    output_directory: Path
    templates_directory: Path | None = None
    environment: EnvironmentConfig = Field(default_factory=EnvironmentConfig)
    subprojects: list[SubprojectConfig] = Field(default_factory=list, alias="subproject")
```

#### `noninteractive/config_parser.py`

```python
from pathlib import Path
from .config_models import MonorepoConfig, SubprojectConfig

class ConfigParser:
    """Parse TOML configuration files for non-interactive mode."""

    def parse_monorepo_config(self, config_path: Path) -> MonorepoConfig:
        """Parse a complete monorepo configuration file."""
        ...

    def parse_subproject_config(self, config_path: Path) -> SubprojectConfig:
        """Parse a single subproject configuration file."""
        ...

    def validate_config(self, config: MonorepoConfig) -> list[str]:
        """Validate configuration and return list of errors."""
        ...
```

#### `noninteractive/commands.py`

```python
from pathlib import Path
from rich.console import Console

class NonInteractiveCommands:
    """Implementation of non-interactive CLI commands."""

    def __init__(self, console: Console | None = None) -> None: ...

    def init_monorepo(
        self,
        directory: Path,
        name: str | None,
        python_version: str,
        use_spack: bool,
        use_mise: bool,
        templates_dir: Path | None,
        force: bool,
    ) -> None:
        """Initialize an empty monorepo structure."""
        ...

    def add_project(
        self,
        monorepo_dir: Path,
        template: str,
        name: str,
        path: str | None,
        args: dict[str, str],
        tool_versions: dict[str, str],
        tool_sources: dict[str, str],
        run_update_prek: bool,
        run_validate: bool,
        no_hooks: bool,
        dependencies: list[str],
        templates_dir: Path | None,
    ) -> None:
        """Add a subproject non-interactively."""
        ...

    def build_monorepo(
        self,
        config: MonorepoConfig,
        force: bool,
        dry_run: bool,
        parallel: int,
    ) -> None:
        """Build complete monorepo from configuration."""
        ...
```

#### `tools/discovery.py`

```python
from pathlib import Path
from dataclasses import dataclass

@dataclass
class ToolRequirement:
    """A tool required by a template."""
    name: str
    version_constraint: str | None
    description: str

@dataclass
class ToolVersion:
    """An available version of a tool."""
    version: str
    source: str
    path: str | None
    is_installed: bool

class ToolDiscovery:
    """Discover tools required by templates and available versions."""

    def __init__(self, version_discovery_path: Path | None = None) -> None: ...

    def get_template_tools(self, template_name: str, templates_dir: Path) -> list[ToolRequirement]:
        """Get list of tools required by a template."""
        ...

    def get_available_versions(
        self,
        tool_name: str,
        constraint: str | None = None,
        source_filter: str | None = None,
        installed_only: bool = False,
    ) -> list[ToolVersion]:
        """Get available versions for a tool."""
        ...

    def resolve_version(
        self,
        tool_name: str,
        requested_version: str,
        preferred_source: str | None = None,
    ) -> ToolVersion | None:
        """Resolve a version specification to a concrete version."""
        ...
```

#### `tools/requirements.py`

```python
from pathlib import Path
from dataclasses import dataclass

@dataclass
class TemplateArgument:
    """A cookiecutter argument for a template."""
    name: str
    default_value: str | list | bool
    description: str
    is_private: bool

class TemplateRequirements:
    """Extract requirements from template metadata."""

    def __init__(self, templates_dir: Path) -> None: ...

    def get_arguments(self, template_name: str, include_private: bool = False) -> list[TemplateArgument]:
        """Get cookiecutter arguments for a template."""
        ...

    def get_argument_descriptions(self, template_name: str) -> dict[str, str]:
        """Get descriptions for template arguments from template-meta.toml."""
        ...
```

---

## Testing Framework Recommendation

### Framework: pytest with typer.testing.CliRunner

The project already uses pytest with `typer.testing.CliRunner` for CLI testing. This approach should be continued for the new commands.

### Test Structure

```
tests/
├── test_cli/
│   ├── test_init_command.py          # NEW
│   ├── test_add_project_command.py   # NEW
│   ├── test_build_command.py         # NEW
│   ├── test_list_tools_command.py    # NEW
│   ├── test_list_versions_command.py # NEW
│   ├── test_list_args_command.py     # NEW
│   └── ...
├── test_noninteractive/              # NEW
│   ├── test_config_parser.py
│   ├── test_config_models.py
│   └── test_commands.py
├── test_tools/                       # NEW
│   ├── test_discovery.py
│   ├── test_requirements.py
│   └── test_resolver.py
└── ...
```

### Testing Approach

1. **Unit Tests**: Test individual functions and classes in isolation
2. **Integration Tests**: Test command execution with mock templates
3. **E2E Tests**: Test complete workflows with real templates (optional, slower)

### Example Test Pattern

```python
from typer.testing import CliRunner
from monorepo_builder.cli import app

runner = CliRunner()

class TestInitCommand:
    """Tests for the init command."""

    def test_init_creates_empty_monorepo(self, tmp_path: Path) -> None:
        """Should create an empty monorepo structure."""
        output_dir = tmp_path / "new-monorepo"

        result = runner.invoke(app, [
            "init",
            str(output_dir),
            "--name", "test-monorepo",
        ])

        assert result.exit_code == 0
        assert (output_dir / ".monorepo.yaml").exists()
        assert (output_dir / "justfile").exists()

    def test_init_fails_if_directory_exists(self, tmp_path: Path) -> None:
        """Should fail if directory already exists without --force."""
        existing_dir = tmp_path / "existing"
        existing_dir.mkdir()

        result = runner.invoke(app, ["init", str(existing_dir)])

        assert result.exit_code != 0
        assert "exists" in result.output.lower()
```

---

## Implementation Milestones

### Milestone 1: Configuration Models and Parser

**Goal:** Implement TOML configuration parsing with Pydantic validation.

**Deliverables:**
- `noninteractive/config_models.py` - Pydantic models
- `noninteractive/config_parser.py` - TOML parsing logic
- Unit tests for configuration parsing

**Verification:**
- Parse sample configuration files successfully
- Validate required fields and types
- Report clear error messages for invalid configurations

### Milestone 2: Tool Discovery Integration

**Goal:** Integrate with spack-version-discovery for tool listing and version resolution.

**Deliverables:**
- `tools/discovery.py` - Tool discovery integration
- `tools/requirements.py` - Template requirements extraction
- `list-tools` command implementation
- `list-versions` command implementation
- `list-args` command implementation
- Unit tests for tool discovery

**Verification:**
- List tools for each template type
- Query available versions with filtering
- List cookiecutter arguments with descriptions

### Milestone 3: Init Command

**Goal:** Implement the `init` command for creating empty monorepos.

**Deliverables:**
- `init` command in CLI
- Extension to `NonInteractiveCommands.init_monorepo()`
- Unit and integration tests

**Verification:**
- Create empty monorepo with correct structure
- Handle existing directory with/without --force
- Generate valid .monorepo.yaml

### Milestone 4: Add-Project Command

**Goal:** Implement non-interactive subproject addition.

**Deliverables:**
- `add-project` command in CLI
- Support for CLI arguments and config file
- Post-generation action execution
- Unit and integration tests

**Verification:**
- Add subproject using CLI arguments
- Add subproject using config file
- Execute post-generation actions
- Handle dependencies correctly

### Milestone 5: Build Command

**Goal:** Implement complete monorepo building from configuration.

**Deliverables:**
- `build` command in CLI
- `NonInteractiveCommands.build_monorepo()` implementation
- Dry-run support
- Parallel generation support (optional)
- E2E tests

**Verification:**
- Build complete monorepo from TOML config
- Verify all subprojects are created correctly
- Verify dependencies are respected in build order
- Dry-run shows planned actions without creating files

### Milestone 6: Documentation and Polish

**Goal:** Complete documentation and polish the implementation.

**Deliverables:**
- Updated README.md with non-interactive usage
- Example configuration files
- Command help text improvements
- Error message improvements

**Verification:**
- All commands have comprehensive --help output
- Example configurations work correctly
- Error messages are actionable

---

## Research Sources

- **Typer Documentation**: https://typer.tiangolo.com (v0.21.1 as of January 2026)
- **Typer Source Code**: Cloned to `ref/typer/` for reference
- **Python TOML**: tomllib in stdlib since Python 3.11
- **Pydantic**: For configuration validation (already a project dependency)
- **Existing Tests**: `scripts/monorepo-builder/tests/` for testing patterns

---

## Notes

1. The project uses Typer (not Click directly) as confirmed with the operator. Typer is built on Click and provides a more modern, type-hint-based interface.

2. TOML is recommended over YAML for configuration files because:
   - Python 3.11+ includes tomllib in the standard library
   - The project already uses TOML for template-meta.toml
   - TOML has a formal specification and is less error-prone

3. The existing interactive commands (`create`, `add`) should remain unchanged for backward compatibility.

4. The spack-version-discovery integration already exists in `prompts/version_selection.py` and can be reused for the non-interactive mode.
