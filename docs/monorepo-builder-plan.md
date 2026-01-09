# Monorepo Builder Implementation Plan

## Overview

This document provides a detailed implementation plan for the monorepo builder tool described in [monorepo-builder-research.md](./monorepo-builder-research.md). The monorepo builder will allow users to combine multiple cookiecutter templates into a single, coherent monorepo with shared instrumentation.

**Plan Date:** January 8, 2025

---

## Table of Contents

1. [Language Decision](#language-decision)
2. [Architecture Overview](#architecture-overview)
3. [Module Design](#module-design)
4. [Implementation Milestones](#implementation-milestones)
5. [Testing Strategy](#testing-strategy)
6. [File Structure](#file-structure)

---

## Language Decision

### Recommendation: **Python**

After evaluating the options, **Python** is the recommended implementation language for the monorepo builder.

### Evaluation Matrix

| Factor | Bash | Python | Go | Rust |
|--------|------|--------|-----|------|
| **Performance** | ⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Ease of Development** | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐ |
| **Maintainability** | ⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| **Ecosystem Support** | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| **Cookiecutter Integration** | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐ |
| **YAML/TOML Handling** | ⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| **Interactive Prompts** | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| **Already in Toolchain** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐ |

### Rationale

1. **Native Cookiecutter Integration**: Cookiecutter is a Python library. Python allows direct API access rather than subprocess calls, enabling:
   - Programmatic template rendering
   - Access to template context and hooks
   - Better error handling and validation

2. **Rich Ecosystem for Configuration Files**:
   - `ruamel.yaml` for YAML manipulation with comment preservation
   - `tomlkit` for TOML manipulation with comment preservation
   - `pydantic` for configuration validation and schema enforcement

3. **Excellent Interactive Prompt Libraries**:
   - `questionary` or `InquirerPy` for rich interactive prompts
   - Support for fuzzy search, multi-select, and validation

4. **Consistent with Existing Templates**: All Python templates already use Poetry, and the toolchain includes `pipx`, `poetry`, and `prek` (Python-based).

5. **Maintainability**: Python's clear syntax, type hints, and testing frameworks (pytest) make the codebase maintainable.

6. **Bash Limitations**: While Bash is available, it lacks:
   - Proper data structures for dependency graphs
   - Robust YAML/TOML parsing with comment preservation
   - Clean error handling and testing frameworks

### Implementation Approach

- Package as a Poetry project in `scripts/monorepo-builder/`
- Expose CLI via `just create-monorepo` action in root justfile
- Use `pipx` for installation or run directly via `poetry run`

---

## Architecture Overview

### High-Level Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                        User Interaction Layer                        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │
│  │   Prompts   │  │  Validation │  │   Display   │  │   Errors    │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        Orchestration Layer                           │
│  ┌─────────────────────────────────────────────────────────────────┐│
│  │                    MonorepoBuilder (main.py)                    ││
│  │  - Coordinates all operations                                   ││
│  │  - Manages state and configuration                              ││
│  │  - Handles error recovery                                       ││
│  └─────────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        ▼                        ▼                        ▼
┌───────────────┐      ┌───────────────┐      ┌───────────────┐
│   Template    │      │  Config File  │      │   Monorepo    │
│   Generator   │      │   Processor   │      │   Metadata    │
│  (generator/) │      │  (config/)    │      │  (metadata/)  │
└───────────────┘      └───────────────┘      └───────────────┘
        │                        │                        │
        ▼                        ▼                        ▼
┌───────────────┐      ┌───────────────┐      ┌───────────────┐
│  Cookiecutter │      │ YAML/TOML/    │      │ .monorepo.yaml│
│    API        │      │ Justfile      │      │   Schema      │
└───────────────┘      └───────────────┘      └───────────────┘
```

### Core Principles

1. **Single Responsibility**: Each module handles one concern
2. **Dependency Injection**: Components receive dependencies, not create them
3. **Immutable Configuration**: Configuration objects are immutable after creation
4. **Fail Fast**: Validate early, fail with clear messages
5. **Idempotency**: Operations can be safely re-run

---

## Module Design

### Package Structure

```
scripts/monorepo-builder/
├── pyproject.toml
├── README.md
├── monorepo_builder/
│   ├── __init__.py
│   ├── __main__.py              # Entry point
│   ├── cli.py                   # CLI argument parsing
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── builder.py           # Main orchestrator
│   │   ├── models.py            # Pydantic models for configuration
│   │   └── exceptions.py        # Custom exceptions
│   │
│   ├── prompts/
│   │   ├── __init__.py
│   │   ├── monorepo.py          # Monorepo-level prompts
│   │   ├── subproject.py        # Subproject configuration prompts
│   │   ├── dependencies.py      # Dependency specification prompts
│   │   └── validators.py        # Input validators
│   │
│   ├── templates/
│   │   ├── __init__.py
│   │   ├── discovery.py         # Template discovery and metadata
│   │   ├── generator.py         # Cookiecutter wrapper
│   │   └── adapters.py          # Template-specific adaptations
│   │
│   ├── config/
│   │   ├── __init__.py
│   │   ├── yaml_processor.py    # YAML file manipulation
│   │   ├── toml_processor.py    # TOML file manipulation
│   │   ├── justfile_processor.py # Justfile manipulation
│   │   └── gitignore_processor.py # .gitignore manipulation
│   │
│   ├── metadata/
│   │   ├── __init__.py
│   │   ├── schema.py            # .monorepo.yaml schema
│   │   ├── reader.py            # Read existing monorepo metadata
│   │   └── writer.py            # Write monorepo metadata
│   │
│   ├── graph/
│   │   ├── __init__.py
│   │   ├── dependency.py        # Dependency graph representation
│   │   └── topological.py       # Topological sort implementation
│   │
│   └── output/
│       ├── __init__.py
│       ├── root_files.py        # Generate root-level files
│       ├── shared_recipes.py    # Generate scripts/common.just
│       └── readme.py            # Generate root README.md
│
└── tests/
    ├── __init__.py
    ├── conftest.py              # Pytest fixtures
    ├── test_builder.py
    ├── test_prompts/
    ├── test_templates/
    ├── test_config/
    ├── test_metadata/
    ├── test_graph/
    └── test_output/
```

### Module Responsibilities

#### `core/builder.py` - MonorepoBuilder

The main orchestrator that coordinates the entire build process.

```python
class MonorepoBuilder:
    """
    Orchestrates the monorepo creation process.

    Responsibilities:
    - Coordinate prompts, template generation, and configuration
    - Manage the build state machine
    - Handle errors and provide recovery options
    - Ensure atomic operations where possible
    """

    def create_monorepo(self) -> Path:
        """Create a new monorepo from scratch."""

    def add_subproject(self, monorepo_path: Path) -> None:
        """Add a new subproject to an existing monorepo."""
```

#### `core/models.py` - Configuration Models

Pydantic models for type-safe configuration.

```python
class SubprojectConfig(BaseModel):
    """Configuration for a single subproject."""
    name: str
    template: str
    path: Path
    dependencies: list[str] = []
    template_context: dict[str, Any] = {}

class MonorepoConfig(BaseModel):
    """Complete monorepo configuration."""
    name: str
    path: Path
    subprojects: list[SubprojectConfig]
    python_version: str = "3.12"
    use_spack: bool = False
    use_mise: bool = True
```

#### `prompts/monorepo.py` - Monorepo Prompts

Interactive prompts for monorepo-level configuration.

```python
class MonorepoPrompter:
    """
    Handles interactive prompts for monorepo configuration.

    Responsibilities:
    - Prompt for monorepo location and name
    - Validate paths and names
    - Handle existing directory detection
    """

    def prompt_location(self) -> Path:
        """Prompt for monorepo location."""

    def prompt_name(self) -> str:
        """Prompt for monorepo name."""

    def prompt_environment_options(self) -> EnvironmentConfig:
        """Prompt for environment manager options."""
```

#### `prompts/subproject.py` - Subproject Prompts

Interactive prompts for subproject configuration.

```python
class SubprojectPrompter:
    """
    Handles interactive prompts for subproject configuration.

    Responsibilities:
    - Template selection with descriptions
    - Subproject naming and path configuration
    - Template-specific context prompts
    """

    def prompt_template_selection(self, available: list[TemplateInfo]) -> TemplateInfo:
        """Prompt user to select a template."""

    def prompt_subproject_config(self, template: TemplateInfo) -> SubprojectConfig:
        """Prompt for subproject configuration."""

    def prompt_add_another(self) -> bool:
        """Ask if user wants to add another subproject."""
```

#### `prompts/dependencies.py` - Dependency Prompts

Interactive prompts for inter-project dependencies.

```python
class DependencyPrompter:
    """
    Handles interactive prompts for dependency specification.

    Responsibilities:
    - Display current subprojects
    - Allow dependency selection per subproject
    - Validate for circular dependencies
    """

    def prompt_dependencies(self, subprojects: list[SubprojectConfig]) -> dict[str, list[str]]:
        """Prompt for dependencies between subprojects."""
```

#### `templates/discovery.py` - Template Discovery

Discover and describe available templates.

```python
class TemplateDiscovery:
    """
    Discovers available cookiecutter templates.

    Responsibilities:
    - Scan templates directory
    - Parse cookiecutter.json for metadata
    - Provide template descriptions and compatibility info
    """

    def discover_templates(self) -> list[TemplateInfo]:
        """Discover all available templates."""

    def get_template_info(self, template_name: str) -> TemplateInfo:
        """Get detailed info for a specific template."""
```

#### `templates/generator.py` - Template Generator

Wrapper around cookiecutter for template generation.

```python
class TemplateGenerator:
    """
    Generates projects from cookiecutter templates.

    Responsibilities:
    - Invoke cookiecutter programmatically
    - Handle template context and overrides
    - Manage output directory structure
    """

    def generate(self, template: TemplateInfo, config: SubprojectConfig,
                 output_dir: Path) -> Path:
        """Generate a subproject from a template."""
```

#### `templates/adapters.py` - Template Adapters

Template-specific adaptations for monorepo context.

```python
class TemplateAdapter:
    """
    Adapts generated templates for monorepo context.

    Responsibilities:
    - Modify justfiles to work as modules
    - Adjust pre-commit configs for orphan mode
    - Update pyproject.toml for monorepo paths
    """

    def adapt_for_monorepo(self, subproject_path: Path,
                           config: SubprojectConfig) -> None:
        """Adapt a generated subproject for monorepo context."""
```

#### `config/yaml_processor.py` - YAML Processor

YAML file manipulation with comment preservation.

```python
class YAMLProcessor:
    """
    Processes YAML files with comment preservation.

    Responsibilities:
    - Read YAML files preserving comments
    - Modify YAML content programmatically
    - Write YAML files preserving formatting
    """

    def read(self, path: Path) -> CommentedMap:
        """Read YAML file preserving comments."""

    def write(self, path: Path, data: CommentedMap) -> None:
        """Write YAML file preserving comments."""

    def add_orphan_mode(self, path: Path) -> None:
        """Add orphan: true to a pre-commit config."""
```

#### `config/justfile_processor.py` - Justfile Processor

Justfile manipulation for module integration.

```python
class JustfileProcessor:
    """
    Processes justfiles for monorepo integration.

    Responsibilities:
    - Parse justfile structure
    - Add/remove module declarations
    - Add/remove import statements
    - Generate root justfile from template
    """

    def add_module(self, justfile_path: Path, module_name: str,
                   module_path: str | None = None) -> None:
        """Add a module declaration to a justfile."""

    def add_import(self, justfile_path: Path, import_path: str) -> None:
        """Add an import statement to a justfile."""

    def generate_root_justfile(self, config: MonorepoConfig) -> str:
        """Generate root justfile content."""
```

#### `metadata/schema.py` - Monorepo Schema

Schema definition for .monorepo.yaml.

```python
class MonorepoMetadata(BaseModel):
    """
    Schema for .monorepo.yaml file.

    Tracks:
    - Monorepo version and creation info
    - Subproject configurations
    - Dependency relationships
    - Environment settings
    """
    version: str = "1.0"
    name: str
    created_with: str = "cookiecutters-monorepo-builder"
    projects: dict[str, ProjectMetadata]
    environment: EnvironmentMetadata
```

#### `graph/dependency.py` - Dependency Graph

Dependency graph representation and operations.

```python
class DependencyGraph:
    """
    Represents dependencies between subprojects.

    Responsibilities:
    - Build graph from configuration
    - Detect circular dependencies
    - Provide dependency queries
    """

    def add_project(self, name: str, dependencies: list[str]) -> None:
        """Add a project with its dependencies."""

    def has_cycle(self) -> bool:
        """Check if the graph has circular dependencies."""

    def get_dependents(self, name: str) -> list[str]:
        """Get all projects that depend on the given project."""
```

#### `graph/topological.py` - Topological Sort

Topological sort for dependency ordering.

```python
class TopologicalSorter:
    """
    Performs topological sort on dependency graph.

    Responsibilities:
    - Sort projects in dependency order
    - Handle multiple valid orderings consistently
    """

    def sort(self, graph: DependencyGraph) -> list[str]:
        """Return projects in dependency order (dependencies first)."""
```

#### `output/root_files.py` - Root File Generator

Generate root-level monorepo files.

```python
class RootFileGenerator:
    """
    Generates root-level monorepo files.

    Responsibilities:
    - Generate root justfile with modules
    - Generate root .pre-commit-config.yaml
    - Generate root .gitignore
    - Generate .editorconfig
    """

    def generate_all(self, config: MonorepoConfig, output_dir: Path) -> None:
        """Generate all root-level files."""
```

#### `output/shared_recipes.py` - Shared Recipes Generator

Generate shared justfile recipes.

```python
class SharedRecipesGenerator:
    """
    Generates scripts/common.just with shared recipes.

    Responsibilities:
    - Extract common patterns from templates
    - Generate reusable recipe library
    - Handle template-specific variations
    """

    def generate(self, config: MonorepoConfig, output_dir: Path) -> None:
        """Generate scripts/common.just."""
```

---

## Implementation Milestones

### Milestone 1: Project Foundation (Week 1)

**Goal**: Set up the project structure and core infrastructure.

**Deliverables**:
1. Poetry project structure in `scripts/monorepo-builder/`
2. Core models (`core/models.py`) with Pydantic validation
3. Custom exceptions (`core/exceptions.py`)
4. Basic CLI entry point (`cli.py`, `__main__.py`)
5. Unit tests for models

**Acceptance Criteria**:
- `poetry install` succeeds
- `poetry run monorepo-builder --help` shows usage
- All model validation tests pass

**Dependencies**: None

---

### Milestone 2: Template Discovery (Week 1-2)

**Goal**: Implement template discovery and metadata extraction.

**Deliverables**:
1. Template discovery (`templates/discovery.py`)
2. Template info models with compatibility matrix
3. Template listing command (`monorepo-builder list-templates`)
4. Unit tests for discovery

**Acceptance Criteria**:
- All 8 templates are discovered correctly
- Template metadata (name, description, compatibility) is extracted
- `complex-python-1` is correctly excluded

**Dependencies**: Milestone 1

---

### Milestone 3: Interactive Prompts (Week 2)

**Goal**: Implement the interactive prompt system.

**Deliverables**:
1. Monorepo prompts (`prompts/monorepo.py`)
2. Subproject prompts (`prompts/subproject.py`)
3. Input validators (`prompts/validators.py`)
4. Integration tests for prompt flows

**Acceptance Criteria**:
- Users can interactively configure monorepo location and name
- Users can select templates from a list
- Users can configure multiple subprojects
- Input validation provides clear error messages

**Dependencies**: Milestone 2

---

### Milestone 4: Dependency Specification (Week 2-3)

**Goal**: Implement dependency graph and specification.

**Deliverables**:
1. Dependency graph (`graph/dependency.py`)
2. Topological sort (`graph/topological.py`)
3. Dependency prompts (`prompts/dependencies.py`)
4. Circular dependency detection
5. Unit tests for graph operations

**Acceptance Criteria**:
- Users can specify dependencies between subprojects
- Circular dependencies are detected and rejected
- Topological sort produces correct ordering
- All graph operation tests pass

**Dependencies**: Milestone 3

---

### Milestone 5: Template Generation (Week 3)

**Goal**: Implement cookiecutter template generation.

**Deliverables**:
1. Template generator (`templates/generator.py`)
2. Template context handling
3. Output directory management
4. Integration tests with actual templates

**Acceptance Criteria**:
- Templates generate correctly into subproject directories
- Template context is properly passed
- Generated files match expected structure

**Dependencies**: Milestone 2

---

### Milestone 6: Configuration Processors (Week 3-4)

**Goal**: Implement configuration file processors.

**Deliverables**:
1. YAML processor (`config/yaml_processor.py`)
2. TOML processor (`config/toml_processor.py`)
3. Justfile processor (`config/justfile_processor.py`)
4. Gitignore processor (`config/gitignore_processor.py`)
5. Unit tests for each processor

**Acceptance Criteria**:
- YAML files are modified with comment preservation
- TOML files are modified with comment preservation
- Justfiles can have modules and imports added
- All processor tests pass

**Dependencies**: Milestone 1

---

### Milestone 7: Template Adapters (Week 4)

**Goal**: Implement template-specific adaptations for monorepo context.

**Deliverables**:
1. Base adapter class (`templates/adapters.py`)
2. Python template adapter (simple-python-1, mcp-server-python)
3. C++ template adapter (simple-cpp23, nanobind-cpp23-poetry)
4. Other template adapters (bash, asciidoc, slidev, flutter)
5. Integration tests for adaptations

**Acceptance Criteria**:
- Justfiles are modified to work as modules
- Pre-commit configs have `orphan: true` added
- pyproject.toml paths are adjusted for monorepo
- All template types are properly adapted

**Dependencies**: Milestones 5, 6

---

### Milestone 8: Monorepo Metadata (Week 4-5)

**Goal**: Implement .monorepo.yaml schema and handling.

**Deliverables**:
1. Metadata schema (`metadata/schema.py`)
2. Metadata reader (`metadata/reader.py`)
3. Metadata writer (`metadata/writer.py`)
4. Unit tests for metadata operations

**Acceptance Criteria**:
- .monorepo.yaml is generated with correct schema
- Existing .monorepo.yaml can be read and validated
- Metadata updates preserve existing data

**Dependencies**: Milestone 6

---

### Milestone 9: Root File Generation (Week 5)

**Goal**: Implement root-level file generation.

**Deliverables**:
1. Root file generator (`output/root_files.py`)
2. Shared recipes generator (`output/shared_recipes.py`)
3. README generator (`output/readme.py`)
4. Root justfile template
5. Root pre-commit config template
6. Integration tests for file generation

**Acceptance Criteria**:
- Root justfile includes all subproject modules
- Root pre-commit config has common hooks
- scripts/common.just has shared recipes
- README.md documents the monorepo structure

**Dependencies**: Milestones 6, 8

---

### Milestone 10: Main Orchestrator (Week 5-6)

**Goal**: Implement the main builder orchestrator.

**Deliverables**:
1. MonorepoBuilder class (`core/builder.py`)
2. Build state machine
3. Error handling and recovery
4. Progress reporting
5. End-to-end integration tests

**Acceptance Criteria**:
- Complete monorepo creation flow works
- Errors are handled gracefully with recovery options
- Progress is reported to the user
- Generated monorepo passes `just validate`

**Dependencies**: All previous milestones

---

### Milestone 11: Just Integration (Week 6)

**Goal**: Integrate with the Cookiecutters repository justfile.

**Deliverables**:
1. `just create-monorepo` action in root justfile
2. Installation/setup documentation
3. Usage examples in README

**Acceptance Criteria**:
- `just create-monorepo` launches the builder
- Documentation is complete and accurate
- Examples work as documented

**Dependencies**: Milestone 10

---

### Milestone 12: Add-to-Existing Feature (Week 7 - Stretch)

**Goal**: Implement adding subprojects to existing monorepos.

**Deliverables**:
1. Existing monorepo detection
2. Add subproject flow
3. Metadata and justfile updates
4. Integration tests for add flow

**Acceptance Criteria**:
- Existing monorepos are correctly detected
- New subprojects integrate with existing structure
- .monorepo.yaml and root justfile are updated
- Dependencies can reference existing subprojects

**Dependencies**: Milestone 10

---

## Testing Strategy

### Unit Tests

Each module has corresponding unit tests:

```
tests/
├── test_core/
│   ├── test_models.py           # Model validation tests
│   └── test_exceptions.py       # Exception behavior tests
├── test_prompts/
│   ├── test_validators.py       # Input validation tests
│   └── test_monorepo.py         # Prompt logic tests (mocked I/O)
├── test_templates/
│   ├── test_discovery.py        # Template discovery tests
│   └── test_generator.py        # Generation tests (mocked cookiecutter)
├── test_config/
│   ├── test_yaml_processor.py   # YAML manipulation tests
│   ├── test_toml_processor.py   # TOML manipulation tests
│   └── test_justfile_processor.py # Justfile manipulation tests
├── test_metadata/
│   └── test_schema.py           # Schema validation tests
├── test_graph/
│   ├── test_dependency.py       # Graph operation tests
│   └── test_topological.py      # Sort algorithm tests
└── test_output/
    └── test_root_files.py       # File generation tests
```

### Integration Tests

Integration tests verify end-to-end flows:

```
tests/integration/
├── test_create_python_monorepo.py    # Create monorepo with Python templates
├── test_create_mixed_monorepo.py     # Create monorepo with mixed templates
├── test_dependency_ordering.py       # Verify dependency-ordered execution
└── test_add_to_existing.py           # Add subproject to existing monorepo
```

### Test Fixtures

```python
# conftest.py
@pytest.fixture
def temp_templates_dir(tmp_path):
    """Create a temporary templates directory with mock templates."""

@pytest.fixture
def sample_monorepo_config():
    """Return a sample MonorepoConfig for testing."""

@pytest.fixture
def mock_cookiecutter(mocker):
    """Mock cookiecutter to avoid actual template generation."""
```

---

## File Structure

### Generated Monorepo Structure

```
my-monorepo/
├── .git/
├── .gitignore                      # Root gitignore (aggregated)
├── .pre-commit-config.yaml         # Root prek config (common hooks)
├── .editorconfig                   # Editor configuration
├── .monorepo.yaml                  # Monorepo metadata
├── justfile                        # Root justfile with modules
├── README.md                       # Monorepo documentation
├── scripts/
│   └── common.just                 # Shared justfile recipes
│
├── lib-core/                       # Example: simple-python-1
│   ├── .gitignore
│   ├── .pre-commit-config.yaml     # orphan: true
│   ├── justfile                    # Works as module
│   ├── pyproject.toml
│   ├── src/
│   │   └── lib_core/
│   └── tests/
│
├── app-main/                       # Example: mcp-server-python
│   ├── .gitignore
│   ├── .pre-commit-config.yaml     # orphan: true
│   ├── justfile                    # Works as module
│   ├── pyproject.toml
│   ├── src/
│   │   └── app_main/
│   └── tests/
│
└── docs/                           # Example: asciidoc-framework
    ├── .gitignore
    ├── .pre-commit-config.yaml     # orphan: true
    ├── justfile                    # Works as module
    └── ...
```

### Root Justfile Example

```just
set shell := ["bash", "-euo", "pipefail", "-c"]

# Import shared recipes
import 'scripts/common.just'

# Declare subproject modules
mod lib-core
mod app-main
mod docs

# === Monorepo-wide commands ===

# Show available commands
[private]
help:
    just --list

# Setup all projects in dependency order
setup:
    #!/usr/bin/env bash
    set -euo pipefail
    for project in $(just _get-ordered-projects); do
      echo "==> Setting up $project"
      just "${project}::setup"
    done

# Run tests in dependency order
test:
    #!/usr/bin/env bash
    set -euo pipefail
    for project in $(just _get-ordered-projects); do
      echo "==> Testing $project"
      just "${project}::test" || true
    done

# Run formatting on all files
format:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "==> Running formatting hooks"
    prek run --all-files end-of-file-fixer trailing-whitespace ruff ruff-format shfmt yamlfix taplo-format || true
    echo "==> Formatting complete"

# Validate all projects
validate: format
    #!/usr/bin/env bash
    set -euo pipefail
    echo "==> Running all prek hooks"
    prek run --all-files

# Clean all projects
clean:
    #!/usr/bin/env bash
    set -euo pipefail
    for project in $(just _get-ordered-projects); do
      echo "==> Cleaning $project"
      just "${project}::clean" || true
    done

# Get projects in dependency order (topological sort)
[private]
_get-ordered-projects:
    #!/usr/bin/env python3
    import yaml
    from pathlib import Path

    config_path = Path('.monorepo.yaml')
    if not config_path.exists():
        print('')
        exit(0)

    with open(config_path) as f:
        config = yaml.safe_load(f)

    projects = config.get('projects', {})

    # Simple topological sort
    ordered = []
    remaining = set(projects.keys())

    while remaining:
        for name in list(remaining):
            deps = set(projects[name].get('dependencies', []))
            if deps.issubset(set(ordered)):
                ordered.append(name)
                remaining.remove(name)
                break
        else:
            # Circular dependency - just add remaining in any order
            ordered.extend(remaining)
            break

    print(' '.join(ordered))
```

### .monorepo.yaml Example

```yaml
# Monorepo configuration
# Generated by cookiecutters-monorepo-builder
version: "1.0"
name: my-monorepo
created_with: cookiecutters-monorepo-builder
created_at: "2025-01-08T12:00:00Z"

projects:
  lib-core:
    template: simple-python-1
    path: lib-core
    dependencies: []

  app-main:
    template: mcp-server-python
    path: app-main
    dependencies:
      - lib-core

  docs:
    template: asciidoc-framework
    path: docs
    dependencies: []

environment:
  python_version: "3.12"
  use_spack: false
  use_mise: true
```

---

## Dependencies

### Python Dependencies

```toml
[tool.poetry.dependencies]
python = "^3.12"
cookiecutter = "^2.6.0"
pydantic = "^2.10.0"
questionary = "^2.1.0"
ruamel-yaml = "^0.18.0"
tomlkit = "^0.13.0"
rich = "^13.9.0"
typer = "^0.15.0"

[tool.poetry.group.dev.dependencies]
pytest = "^8.3.0"
pytest-mock = "^3.14.0"
coverage = "^7.6.0"
```

### External Tools

The monorepo builder assumes these tools are available (consistent with existing templates):

- `cookiecutter` - Template generation
- `prek` - Pre-commit hook management
- `poetry` - Python dependency management
- `just` - Command runner
- `git` - Version control

---

## Risk Mitigation

| Risk | Mitigation |
|------|------------|
| Cookiecutter API changes | Pin cookiecutter version, add integration tests |
| Template structure changes | Use discovery to detect structure, fail gracefully |
| Complex justfile syntax | Use simple string manipulation, not full parser |
| YAML comment loss | Use ruamel.yaml which preserves comments |
| Circular dependencies | Detect early in prompt phase, reject with clear message |
| Partial generation failure | Implement rollback or cleanup on failure |

---

## Success Metrics

1. **Functionality**: All 8 templates can be combined into monorepos
2. **Reliability**: Generated monorepos pass `just validate`
3. **Usability**: Interactive prompts are intuitive and well-documented
4. **Maintainability**: Code coverage > 80%, clear module boundaries
5. **Performance**: Monorepo creation completes in < 30 seconds
