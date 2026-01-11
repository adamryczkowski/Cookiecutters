# Plan: Add Subproject to Existing Monorepo

## Overview

This document describes the implementation plan for adding a `just add-subproject` action to monorepos created with `create-monorepo`. This feature enables users to add new subprojects to an existing monorepo, reusing the original Cookiecutter templates and machinery.

**Plan Date:** January 9, 2025

---

## Table of Contents

1. [Current State Analysis](#current-state-analysis)
2. [Detecting the Original Cookiecutter Location](#detecting-the-original-cookiecutter-location)
3. [Invoking Cookiecutter Machinery](#invoking-cookiecutter-machinery)
4. [Edge Case Handling](#edge-case-handling)
5. [Implementation Architecture](#implementation-architecture)
6. [Testing Strategy](#testing-strategy)
7. [Implementation Milestones](#implementation-milestones)

---

## Current State Analysis

### Existing Infrastructure

The monorepo-builder already has substantial infrastructure for adding subprojects:

1. **`MonorepoBuilder.add_subproject()`** in [`scripts/monorepo-builder/monorepo_builder/core/builder.py`](../scripts/monorepo-builder/monorepo_builder/core/builder.py:393):
   - Reads existing monorepo metadata from `.monorepo.yaml`
   - Validates the new subproject doesn't conflict with existing ones
   - Generates the subproject from template
   - Adapts it for monorepo context
   - Detects environment tools
   - Updates root files and metadata

2. **CLI `add` command** in [`scripts/monorepo-builder/monorepo_builder/cli.py`](../scripts/monorepo-builder/monorepo_builder/cli.py:386):
   - Interactive prompts for subproject configuration
   - Template selection from available templates
   - Dependency specification on existing projects

3. **Template Discovery** in [`scripts/monorepo-builder/monorepo_builder/templates/discovery.py`](../scripts/monorepo-builder/monorepo_builder/templates/discovery.py):
   - Discovers templates from a `templates/` directory
   - Extracts metadata from `cookiecutter.json` and `template-meta.toml`

### Gap Analysis

The current implementation assumes the templates directory is available locally (either in the current working directory or relative to the package). For a `just add-subproject` action inside a generated monorepo, we need to:

1. **Detect where the original Cookiecutters repository is located**
2. **Handle the case where it's not available locally**
3. **Provide a seamless experience that matches the original creation flow**

---

## Detecting the Original Cookiecutter Location

### Strategy Overview

We use a simple two-step detection strategy:

```
┌─────────────────────────────────────────────────────────────────┐
│                    Detection Priority Order                      │
├─────────────────────────────────────────────────────────────────┤
│ 1. Check .monorepo.yaml for stored template source (PRIMARY)    │
│ 2. Fallback to ~/.local/share/Cookiecutters                     │
└─────────────────────────────────────────────────────────────────┘
```

This approach is simple, predictable, and avoids complex heuristics.

### Primary Method: Store Template Source in .monorepo.yaml

**Enhancement to MonorepoMetadata schema:**

Add a new `template_source` field to track where templates came from:

```yaml
# .monorepo.yaml
version: "1.1"  # Bump version for schema change
name: my-monorepo
created_with: cookiecutters-monorepo-builder
created_at: "2025-01-09T12:00:00Z"

# Template source information (REQUIRED for add-subproject)
template_source:
  type: "local"  # or "git" or "github"
  path: "/home/user/Cookiecutters/templates"  # Local path
  # OR for remote:
  # url: "https://github.com/user/Cookiecutters.git"
  # checkout: "main"  # branch/tag/commit

projects:
  # ... existing projects
```

**Implementation:**

```python
# In core/models.py
class TemplateSourceConfig(BaseModel):
    """Configuration for template source location."""

    type: Literal["local", "git", "github"] = Field(
        ...,
        description="Type of template source",
    )
    path: str | None = Field(
        default=None,
        description="Local path to templates directory",
    )
    url: str | None = Field(
        default=None,
        description="Git URL for remote templates",
    )
    checkout: str | None = Field(
        default=None,
        description="Branch, tag, or commit to checkout",
    )
```

**When creating a monorepo**, the `template_source` is automatically recorded based on the templates directory used. This ensures that `add-subproject` always knows where to find templates.

### Fallback: Standard Location (~/.local/share/Cookiecutters)

If `.monorepo.yaml` does not contain a `template_source` field (e.g., for monorepos created before this feature), we fall back to a single, well-known location:

```python
# Standard fallback location following XDG conventions
FALLBACK_TEMPLATES_PATH = Path.home() / ".local" / "share" / "Cookiecutters" / "templates"
```

**Implementation:**

```python
# In templates/source_detector.py
from pathlib import Path
from monorepo_builder.core.models import TemplateSourceConfig

# Standard fallback location following XDG conventions
FALLBACK_TEMPLATES_PATH = Path.home() / ".local" / "share" / "Cookiecutters" / "templates"

class TemplateSourceDetector:
    """Detects the source location of Cookiecutter templates."""

    def detect(self, metadata: MonorepoMetadata) -> TemplateSourceConfig:
        """Detect template source from metadata or use fallback.

        Args:
            metadata: Existing monorepo metadata.

        Returns:
            TemplateSourceConfig from metadata or fallback location.

        Raises:
            TemplateSourceError: If neither source is available.
        """
        # Primary: Check metadata for stored source
        source = self.detect_from_metadata(metadata)
        if source is not None:
            return source

        # Fallback: Use standard location
        if FALLBACK_TEMPLATES_PATH.is_dir():
            return TemplateSourceConfig(type="local", path=str(FALLBACK_TEMPLATES_PATH))

        # Neither available - raise error with clear guidance
        raise TemplateSourceError(
            f"Template source not found.\n\n"
            f"The monorepo metadata does not contain template source information, "
            f"and the fallback location does not exist:\n"
            f"  {FALLBACK_TEMPLATES_PATH}\n\n"
            f"To fix this, either:\n"
            f"  1. Clone/symlink Cookiecutters to {FALLBACK_TEMPLATES_PATH.parent}\n"
            f"  2. Specify --templates-dir explicitly\n"
            f"  3. Update .monorepo.yaml with template_source information"
        )

    def detect_from_metadata(self, metadata: MonorepoMetadata) -> TemplateSourceConfig | None:
        """Detect template source from .monorepo.yaml metadata.

        Args:
            metadata: Existing monorepo metadata.

        Returns:
            TemplateSourceConfig if found in metadata, None otherwise.
        """
        if hasattr(metadata, 'template_source') and metadata.template_source is not None:
            return metadata.template_source
        return None
```

**User Setup for Fallback Location:**

Users who want to use the fallback location should set it up once:

```bash
# Option 1: Clone the repository
git clone https://github.com/user/Cookiecutters.git ~/.local/share/Cookiecutters

# Option 2: Symlink an existing checkout
ln -s /path/to/existing/Cookiecutters ~/.local/share/Cookiecutters
```

This approach is:
- **Simple:** Only two detection methods, no complex heuristics
- **Predictable:** Users know exactly where to put templates
- **XDG-compliant:** Uses standard Linux data directory conventions

---

## Invoking Cookiecutter Machinery

### Unified Template Source Resolution

Create a `TemplateSourceResolver` class that handles all source types:

```python
# In templates/source_resolver.py
class TemplateSourceResolver:
    """Resolves template sources to local paths."""

    def __init__(self, cache_dir: Path | None = None):
        self.cache_dir = cache_dir or Path.home() / ".cache" / "monorepo-builder"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def resolve(self, source: TemplateSourceConfig) -> Path:
        """Resolve a template source to a local templates directory.

        Args:
            source: Template source configuration.

        Returns:
            Path to the local templates directory.

        Raises:
            TemplateSourceError: If the source cannot be resolved.
        """
        if source.type == "local":
            return self._resolve_local(source)
        elif source.type in ("git", "github"):
            return self._resolve_git(source)
        else:
            raise TemplateSourceError(f"Unknown source type: {source.type}")

    def _resolve_local(self, source: TemplateSourceConfig) -> Path:
        """Resolve a local template source."""
        path = Path(source.path)
        if not path.exists():
            raise TemplateSourceError(f"Local path does not exist: {path}")
        return path

    def _resolve_git(self, source: TemplateSourceConfig) -> Path:
        """Clone or update a Git repository and return templates path."""
        # Use cookiecutter's repository module for cloning
        from cookiecutter.repository import determine_repo_dir

        repo_dir, _ = determine_repo_dir(
            template=source.url,
            abbreviations={},
            clone_to_dir=str(self.cache_dir),
            checkout=source.checkout,
            no_input=True,
            password=None,
            directory=None,
        )

        templates_dir = Path(repo_dir) / "templates"
        if not templates_dir.is_dir():
            # Maybe the repo IS the templates directory
            templates_dir = Path(repo_dir)

        return templates_dir
```

### Integration with Existing add_subproject Flow

The existing `MonorepoBuilder.add_subproject()` method already handles most of the work. We need to:

1. Add template source detection before calling `add_subproject()`
2. Initialize `TemplateDiscovery` with the resolved templates directory
3. Pass the discovery instance to `MonorepoBuilder`

```python
# In cli.py - enhanced add command
@app.command()
def add(
    monorepo_dir: Path | None = None,
    templates_dir: Path | None = None,  # Optional override
) -> None:
    """Add a new subproject to an existing monorepo."""

    monorepo_path = (monorepo_dir or Path.cwd()).resolve()

    # Read existing metadata
    metadata_reader = MetadataReader()
    metadata = metadata_reader.read(monorepo_path)

    # Resolve template source
    if templates_dir is None:
        source_detector = TemplateSourceDetector()
        source = source_detector.detect(monorepo_path, metadata)

        if source is None:
            source = prompt_for_template_source()

        resolver = TemplateSourceResolver()
        templates_dir = resolver.resolve(source)

    # Initialize discovery with resolved templates directory
    discovery = TemplateDiscovery(templates_dir)

    # Continue with existing flow...
    builder = MonorepoBuilder(
        console=console,
        templates_dir=templates_dir,
        discovery=discovery,
    )
    # ... rest of add command
```

---

## Edge Case Handling

### Edge Case 1: Original Cookiecutter Not Available

**Scenario:** The original Cookiecutters repository is not available locally (e.g., user is on a different machine, or the repository was deleted).

**Solution:**

```python
class TemplateSourceError(MonorepoBuilderError):
    """Raised when template source cannot be resolved."""

    def __init__(self, message: str, suggestions: list[str] | None = None):
        super().__init__(message)
        self.suggestions = suggestions or []

def handle_missing_source(error: TemplateSourceError) -> TemplateSourceConfig:
    """Handle missing template source with user guidance."""
    console.print(f"[red]Error:[/red] {error.message}")

    if error.suggestions:
        console.print("\n[bold]Suggestions:[/bold]")
        for suggestion in error.suggestions:
            console.print(f"  • {suggestion}")

    console.print()

    # Offer options
    choices = [
        Choice("Clone from remote repository", value="clone"),
        Choice("Specify local path", value="local"),
        Choice("Cancel", value="cancel"),
    ]

    action = questionary.select(
        "How would you like to proceed?",
        choices=choices,
    ).ask()

    if action == "clone":
        return prompt_for_git_source()
    elif action == "local":
        return prompt_for_local_path()
    else:
        raise typer.Exit(1)
```

#### Fallback: Download Templates on Demand

If the user agrees, clone the Cookiecutters repository to a cache directory:

```python
def clone_templates_to_cache(url: str, checkout: str | None = None) -> Path:
    """Clone templates repository to cache directory.

    Args:
        url: Git URL to clone.
        checkout: Optional branch/tag/commit.

    Returns:
        Path to the cloned templates directory.
    """
    cache_dir = Path.home() / ".cache" / "monorepo-builder" / "templates"

    # Use a hash of the URL for the directory name
    import hashlib
    url_hash = hashlib.sha256(url.encode()).hexdigest()[:12]
    clone_dir = cache_dir / url_hash

    if clone_dir.exists():
        # Update existing clone
        subprocess.run(["git", "-C", str(clone_dir), "fetch"], check=True)
        if checkout:
            subprocess.run(["git", "-C", str(clone_dir), "checkout", checkout], check=True)
            subprocess.run(["git", "-C", str(clone_dir), "pull"], check=False)
    else:
        # Fresh clone
        clone_dir.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", url, str(clone_dir)], check=True)
        if checkout:
            subprocess.run(["git", "-C", str(clone_dir), "checkout", checkout], check=True)

    return clone_dir / "templates"
```

### Edge Case 2: Subproject Already Exists

**Scenario:** User tries to add a subproject with a name or path that already exists.

**Current Handling:** The existing code already handles this in [`builder.py`](../scripts/monorepo-builder/monorepo_builder/core/builder.py:437):

```python
# Check if subproject already exists
subproject_path = monorepo_path / subproject.path
if subproject.name in metadata.projects and not overwrite:
    existing = metadata.projects[subproject.name]
    raise SubprojectExistsError(subproject.name, existing.path)

if subproject_path.exists() and not overwrite:
    raise SubprojectExistsError(subproject.name, str(subproject.path))
```

**Enhancement:** Add more helpful error messages:

```python
class SubprojectExistsError(MonorepoBuilderError):
    """Raised when a subproject already exists."""

    def __init__(self, name: str, path: str):
        self.name = name
        self.path = path
        message = (
            f"Subproject '{name}' already exists at '{path}'.\n"
            f"Options:\n"
            f"  • Use a different name for the new subproject\n"
            f"  • Use --overwrite to replace the existing subproject\n"
            f"  • Remove the existing subproject first with 'just remove-subproject'"
        )
        super().__init__(message)
```

### Edge Case 3: Cyclic Dependencies

**Scenario:** Adding a new subproject would create a circular dependency.

**Current Handling:** The existing code validates dependencies in [`builder.py`](../scripts/monorepo-builder/monorepo_builder/core/builder.py:620):

```python
def _validate_config(self, config: MonorepoConfig) -> None:
    # Validate dependency graph
    try:
        graph = self._build_dependency_graph(config)
        if graph.has_cycle():
            raise InvalidConfigurationError(
                "Circular dependencies detected in subproject configuration",
                field="dependencies",
            )
    except CircularDependencyError as e:
        raise InvalidConfigurationError(
            f"Circular dependencies detected: {e.message}",
            field="dependencies",
        ) from e
```

**Enhancement for add_subproject:** Validate before generation:

```python
def add_subproject(self, monorepo_path: Path, subproject: SubprojectConfig, ...) -> BuildResult:
    # ... existing code ...

    # Build a temporary config with the new subproject to validate
    existing_subprojects = [
        SubprojectConfig(
            name=name,
            template=proj.template,
            path=Path(proj.path),
            dependencies=proj.dependencies,
        )
        for name, proj in metadata.projects.items()
    ]
    existing_subprojects.append(subproject)

    temp_config = MonorepoConfig(
        name=metadata.name,
        path=monorepo_path,
        subprojects=existing_subprojects,
    )

    # Validate for cycles BEFORE generating
    try:
        graph = self._build_dependency_graph(temp_config)
        if graph.has_cycle():
            cycle_path = graph.find_cycle()
            raise CircularDependencyError(
                f"Adding '{subproject.name}' would create a circular dependency: "
                f"{' -> '.join(cycle_path)}"
            )
    except CircularDependencyError as e:
        raise InvalidConfigurationError(
            f"Cannot add subproject: {e.message}",
            field="dependencies",
        ) from e

    # ... continue with generation ...
```

### Edge Case 4: New Environment/Dependency Management Tools

**Scenario:** The new subproject requires environment tools (mise, spack, mamba) that are not currently configured in the monorepo.

**Current State:** The existing code detects environment tools from generated subprojects in [`builder.py`](../scripts/monorepo-builder/monorepo_builder/core/builder.py:459):

```python
# Detect environment tools from the generated subproject
env_info = EnvironmentToolInfo()
if gen_result.output_path and gen_result.output_path.exists():
    env_requirements = self.environment_detector.detect(gen_result.output_path)
    env_info = EnvironmentToolInfo.from_requirements(env_requirements)
```

**Challenge:** Adding new environment tools to an existing monorepo is non-trivial because:

1. Root-level configuration files may need to be created (e.g., `spack.yaml`, `mise.toml`, `environment.yml`)
2. Existing configuration files may need to be updated
3. The justfile may need new setup recipes
4. Pre-commit hooks may need updates

#### Conservative Solution: Warn and Guide

```python
class EnvironmentToolConflict:
    """Represents a conflict when adding new environment tools."""

    def __init__(
        self,
        new_tools: set[str],
        existing_tools: set[str],
        required_actions: list[str],
    ):
        self.new_tools = new_tools
        self.existing_tools = existing_tools
        self.required_actions = required_actions

def check_environment_compatibility(
    monorepo_path: Path,
    metadata: MonorepoMetadata,
    new_env_info: EnvironmentToolInfo,
) -> EnvironmentToolConflict | None:
    """Check if new environment tools are compatible with existing monorepo.

    Returns:
        EnvironmentToolConflict if there are issues, None if compatible.
    """
    existing_tools = set()
    for project in metadata.projects.values():
        existing_tools.update(project.environment.tools)

    new_tools = set(new_env_info.tools) - existing_tools

    if not new_tools:
        return None  # No new tools, compatible

    required_actions = []

    if "spack" in new_tools:
        spack_yaml = monorepo_path / "spack.yaml"
        if not spack_yaml.exists():
            required_actions.append(
                "Create root spack.yaml with Spack environment configuration"
            )
        required_actions.append(
            "Update justfile with Spack setup recipes"
        )

    if "mise" in new_tools:
        mise_toml = monorepo_path / "mise.toml"
        if not mise_toml.exists():
            required_actions.append(
                "Create root mise.toml with tool version configuration"
            )

    if "mamba" in new_tools:
        env_yml = monorepo_path / "environment.yml"
        if not env_yml.exists():
            required_actions.append(
                "Create root environment.yml with Conda/Mamba configuration"
            )

    return EnvironmentToolConflict(
        new_tools=new_tools,
        existing_tools=existing_tools,
        required_actions=required_actions,
    )
```

**User Interaction for New Tools:**

```python
def handle_new_environment_tools(
    conflict: EnvironmentToolConflict,
    monorepo_path: Path,
) -> bool:
    """Handle the case where new environment tools are needed.

    Returns:
        True if user wants to proceed, False to cancel.
    """
    console.print()
    console.print("[yellow]⚠ New Environment Tools Required[/yellow]")
    console.print()
    console.print(
        f"The new subproject requires environment tools not currently "
        f"configured in this monorepo:"
    )
    for tool in conflict.new_tools:
        console.print(f"  • [bold]{tool}[/bold]")

    console.print()
    console.print("[bold]Required actions:[/bold]")
    for i, action in enumerate(conflict.required_actions, 1):
        console.print(f"  {i}. {action}")

    console.print()

    choices = [
        Choice(
            "Proceed and create configuration files automatically",
            value="auto",
        ),
        Choice(
            "Proceed but I will configure manually",
            value="manual",
        ),
        Choice(
            "Cancel and choose a different template",
            value="cancel",
        ),
    ]

    action = questionary.select(
        "How would you like to proceed?",
        choices=choices,
    ).ask()

    if action == "auto":
        create_environment_configs(conflict.new_tools, monorepo_path)
        return True
    elif action == "manual":
        console.print()
        console.print("[dim]Remember to complete the required actions after adding the subproject.[/dim]")
        return True
    else:
        return False
```

**Automatic Configuration Creation (Conservative):**

```python
def create_environment_configs(tools: set[str], monorepo_path: Path) -> None:
    """Create minimal environment configuration files.

    These are intentionally minimal to avoid breaking existing functionality.
    Users should customize them after creation.
    """
    if "spack" in tools:
        spack_yaml = monorepo_path / "spack.yaml"
        if not spack_yaml.exists():
            content = """\
# Spack environment configuration
# Generated by monorepo-builder - customize as needed
spack:
  specs: []

  view: true

  concretizer:
    unify: true
"""
            spack_yaml.write_text(content)
            console.print(f"  Created [green]{spack_yaml.name}[/green]")

    if "mise" in tools:
        mise_toml = monorepo_path / "mise.toml"
        if not mise_toml.exists():
            content = """\
# mise tool version configuration
# Generated by monorepo-builder - customize as needed
[tools]
# python = "3.12"
# node = "20"
"""
            mise_toml.write_text(content)
            console.print(f"  Created [green]{mise_toml.name}[/green]")

    if "mamba" in tools:
        env_yml = monorepo_path / "environment.yml"
        if not env_yml.exists():
            content = """\
# Conda/Mamba environment configuration
# Generated by monorepo-builder - customize as needed
name: monorepo
channels:
  - conda-forge
dependencies:
  - python>=3.12
"""
            env_yml.write_text(content)
            console.print(f"  Created [green]{env_yml.name}[/green]")
```

---

## Implementation Architecture

### New Modules

```
scripts/monorepo-builder/monorepo_builder/
├── templates/
│   ├── source_detector.py    # NEW: Detect template source location
│   └── source_resolver.py    # NEW: Resolve sources to local paths
├── environment/
│   └── config_generator.py   # NEW: Generate environment config files
└── core/
    └── models.py             # MODIFIED: Add TemplateSourceConfig
```

### Class Diagram

```
┌─────────────────────────┐
│   TemplateSourceConfig  │
├─────────────────────────┤
│ + type: str             │
│ + path: str | None      │
│ + url: str | None       │
│ + checkout: str | None  │
└─────────────────────────┘
           │
           │ used by
           ▼
┌─────────────────────────┐     ┌─────────────────────────┐
│ TemplateSourceDetector  │────▶│ TemplateSourceResolver  │
├─────────────────────────┤     ├─────────────────────────┤
│ + detect()              │     │ + resolve()             │
│ + detect_from_metadata()│     │ + _resolve_local()      │
│ + use_fallback()        │     │ + _resolve_git()        │
└─────────────────────────┘     └─────────────────────────┘
                                           │
                                           │ returns
                                           ▼
                               ┌─────────────────────────┐
                               │   TemplateDiscovery     │
                               ├─────────────────────────┤
                               │ + discover_templates()  │
                               │ + get_template_info()   │
                               └─────────────────────────┘
```

### Sequence Diagram: Add Subproject Flow

```
User          CLI           Detector        Resolver       Builder
  │            │               │               │              │
  │──add───────▶               │               │              │
  │            │               │               │              │
  │            │──detect()────▶│               │              │
  │            │               │──check .monorepo.yaml        │
  │            │               │──fallback to ~/.local/share  │
  │            │◀──source──────│               │              │
  │            │               │               │              │
  │            │──resolve(source)─────────────▶│              │
  │            │               │               │──clone/verify│
  │            │◀──templates_dir───────────────│              │
  │            │               │               │              │
  │            │──add_subproject()────────────────────────────▶
  │            │               │               │              │──generate
  │            │               │               │              │──adapt
  │            │               │               │              │──update metadata
  │            │◀──result─────────────────────────────────────│
  │◀──success──│               │               │              │
```

---

## Testing Strategy

### Test-Driven Development Approach

For each new module, write tests first following this pattern:

1. **Write failing test** that describes expected behavior
2. **Implement minimal code** to make test pass
3. **Refactor** while keeping tests green
4. **Add edge case tests** and repeat

### Unit Tests

#### `test_templates/test_source_detector.py`

```python
import pytest
from pathlib import Path
from monorepo_builder.templates.source_detector import (
    TemplateSourceDetector,
    TemplateSourceError,
    FALLBACK_TEMPLATES_PATH,
)

class TestTemplateSourceDetector:
    """Tests for TemplateSourceDetector."""

    def test_detect_from_metadata_with_local_source(self, tmp_path):
        """Should detect local source from .monorepo.yaml."""
        # Arrange
        metadata = create_metadata_with_source(
            type="local",
            path="/home/user/Cookiecutters/templates",
        )

        # Act
        detector = TemplateSourceDetector()
        source = detector.detect(metadata)

        # Assert
        assert source.type == "local"
        assert source.path == "/home/user/Cookiecutters/templates"

    def test_detect_uses_fallback_when_no_metadata_source(self, tmp_path, monkeypatch):
        """Should use fallback location when metadata has no source info."""
        # Arrange
        metadata = create_metadata_without_source()
        fallback_dir = tmp_path / ".local" / "share" / "Cookiecutters" / "templates"
        fallback_dir.mkdir(parents=True)
        monkeypatch.setattr(
            "monorepo_builder.templates.source_detector.FALLBACK_TEMPLATES_PATH",
            fallback_dir
        )

        # Act
        detector = TemplateSourceDetector()
        source = detector.detect(metadata)

        # Assert
        assert source.type == "local"
        assert source.path == str(fallback_dir)

    def test_detect_raises_error_when_no_source_available(self, tmp_path, monkeypatch):
        """Should raise clear error when neither metadata nor fallback available."""
        # Arrange
        metadata = create_metadata_without_source()
        nonexistent_fallback = tmp_path / "nonexistent" / "path"
        monkeypatch.setattr(
            "monorepo_builder.templates.source_detector.FALLBACK_TEMPLATES_PATH",
            nonexistent_fallback
        )

        # Act & Assert
        detector = TemplateSourceDetector()
        with pytest.raises(TemplateSourceError) as exc_info:
            detector.detect(metadata)

        assert "Template source not found" in str(exc_info.value)
        assert str(nonexistent_fallback) in str(exc_info.value)
```

#### `test_templates/test_source_resolver.py`

```python
class TestTemplateSourceResolver:
    """Tests for TemplateSourceResolver."""

    def test_resolve_local_path_exists(self, tmp_path):
        """Should resolve existing local path."""
        templates_dir = tmp_path / "templates"
        templates_dir.mkdir()

        source = TemplateSourceConfig(type="local", path=str(templates_dir))
        resolver = TemplateSourceResolver()

        result = resolver.resolve(source)

        assert result == templates_dir

    def test_resolve_local_path_not_exists(self, tmp_path):
        """Should raise error for non-existent local path."""
        source = TemplateSourceConfig(type="local", path="/nonexistent/path")
        resolver = TemplateSourceResolver()

        with pytest.raises(TemplateSourceError):
            resolver.resolve(source)

    def test_resolve_git_clones_repository(self, tmp_path, mocker):
        """Should clone Git repository and return templates path."""
        # Mock cookiecutter's determine_repo_dir
        mock_determine = mocker.patch(
            "monorepo_builder.templates.source_resolver.determine_repo_dir"
        )
        mock_determine.return_value = (str(tmp_path / "repo"), False)

        (tmp_path / "repo" / "templates").mkdir(parents=True)

        source = TemplateSourceConfig(
            type="git",
            url="https://github.com/user/Cookiecutters.git",
        )
        resolver = TemplateSourceResolver(cache_dir=tmp_path / "cache")

        result = resolver.resolve(source)

        assert result == tmp_path / "repo" / "templates"
```

#### `test_environment/test_config_generator.py`

```python
class TestEnvironmentConfigGenerator:
    """Tests for environment configuration generation."""

    def test_create_spack_yaml(self, tmp_path):
        """Should create minimal spack.yaml."""
        generator = EnvironmentConfigGenerator()

        generator.create_spack_config(tmp_path)

        spack_yaml = tmp_path / "spack.yaml"
        assert spack_yaml.exists()
        content = spack_yaml.read_text()
        assert "spack:" in content
        assert "specs:" in content

    def test_create_mise_toml(self, tmp_path):
        """Should create minimal mise.toml."""
        generator = EnvironmentConfigGenerator()

        generator.create_mise_config(tmp_path)

        mise_toml = tmp_path / "mise.toml"
        assert mise_toml.exists()
        content = mise_toml.read_text()
        assert "[tools]" in content

    def test_does_not_overwrite_existing(self, tmp_path):
        """Should not overwrite existing configuration files."""
        existing_content = "# My custom config"
        spack_yaml = tmp_path / "spack.yaml"
        spack_yaml.write_text(existing_content)

        generator = EnvironmentConfigGenerator()
        generator.create_spack_config(tmp_path)

        assert spack_yaml.read_text() == existing_content
```

### Integration Tests

#### `test_e2e_add_subproject.py`

```python
class TestAddSubprojectE2E:
    """End-to-end tests for adding subprojects."""

    @pytest.fixture
    def monorepo_with_one_project(self, tmp_path):
        """Create a monorepo with one existing project."""
        # Use the builder to create a minimal monorepo
        builder = MonorepoBuilder(templates_dir=TEMPLATES_DIR)
        config = MonorepoConfig(
            name="test-monorepo",
            path=tmp_path / "test-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="lib-core",
                    template="simple-python-1",
                    path=Path("lib-core"),
                ),
            ],
        )
        builder.create_monorepo(config)
        return tmp_path / "test-monorepo"

    def test_add_second_subproject(self, monorepo_with_one_project):
        """Should successfully add a second subproject."""
        monorepo_path = monorepo_with_one_project

        builder = MonorepoBuilder(templates_dir=TEMPLATES_DIR)
        new_subproject = SubprojectConfig(
            name="app-main",
            template="simple-python-1",
            path=Path("app-main"),
            dependencies=["lib-core"],
        )

        result = builder.add_subproject(monorepo_path, new_subproject)

        assert result.success
        assert (monorepo_path / "app-main").is_dir()

        # Verify metadata updated
        metadata = MetadataReader().read(monorepo_path)
        assert "app-main" in metadata.projects
        assert metadata.projects["app-main"].dependencies == ["lib-core"]

    def test_add_subproject_with_new_environment_tool(self, monorepo_with_one_project):
        """Should handle adding subproject that requires new environment tools."""
        monorepo_path = monorepo_with_one_project

        # Add a C++ project that requires Spack
        builder = MonorepoBuilder(templates_dir=TEMPLATES_DIR)
        new_subproject = SubprojectConfig(
            name="native-lib",
            template="simple-cpp23",
            path=Path("native-lib"),
        )

        result = builder.add_subproject(monorepo_path, new_subproject)

        assert result.success
        # Verify spack.yaml was created or warning was issued
```

### Test Fixtures

```python
# conftest.py additions

@pytest.fixture
def mock_fallback_templates(tmp_path, monkeypatch):
    """Create a mock fallback templates directory."""
    fallback_dir = tmp_path / ".local" / "share" / "Cookiecutters" / "templates"
    fallback_dir.mkdir(parents=True)
    # Create a minimal template
    template_dir = fallback_dir / "simple-python-1"
    template_dir.mkdir()
    (template_dir / "cookiecutter.json").write_text('{"project_name": "test"}')
    monkeypatch.setattr(
        "monorepo_builder.templates.source_detector.FALLBACK_TEMPLATES_PATH",
        fallback_dir
    )
    return fallback_dir

@pytest.fixture
def sample_monorepo_metadata():
    """Create sample MonorepoMetadata for testing."""
    return MonorepoMetadata(
        name="test-monorepo",
        projects={
            "lib-core": ProjectMetadata(
                template="simple-python-1",
                path="lib-core",
                dependencies=[],
            ),
        },
    )

@pytest.fixture
def sample_monorepo_metadata_with_source():
    """Create sample MonorepoMetadata with template source."""
    return MonorepoMetadata(
        name="test-monorepo",
        template_source=TemplateSourceConfig(
            type="local",
            path="/home/user/Cookiecutters/templates",
        ),
        projects={
            "lib-core": ProjectMetadata(
                template="simple-python-1",
                path="lib-core",
                dependencies=[],
            ),
        },
    )
```

---

## Implementation Milestones

### Milestone 1: Schema Enhancement (1 day)

**Goal:** Add template source tracking to .monorepo.yaml schema.

**Deliverables:**
1. Add `TemplateSourceConfig` model to `core/models.py`
2. Add `template_source` field to `MonorepoMetadata`
3. Update `MetadataWriter` to write template source
4. Update `MetadataReader` to read template source
5. Bump schema version to "1.1"
6. Unit tests for new models

**Acceptance Criteria:**
- New monorepos include template source in .monorepo.yaml
- Existing monorepos without template source are handled gracefully

### Milestone 2: Template Source Detection (1 day)

**Goal:** Implement detection of template source location.

**Deliverables:**
1. Create `templates/source_detector.py`
2. Implement detection from .monorepo.yaml `template_source` field
3. Implement fallback to `~/.local/share/Cookiecutters/templates`
4. Unit tests for detection methods

**Acceptance Criteria:**
- Detection works when `template_source` is in metadata
- Fallback to standard location works
- Clear error message when neither source is available

### Milestone 3: Template Source Resolution (2 days)

**Goal:** Implement resolution of template sources to local paths.

**Deliverables:**
1. Create `templates/source_resolver.py`
2. Implement local path resolution
3. Implement Git repository cloning/updating
4. Integration with Cookiecutter's repository module
5. Unit and integration tests

**Acceptance Criteria:**
- Local paths are validated and returned
- Git repositories are cloned to cache
- Existing clones are updated

### Milestone 4: Environment Tool Handling (2 days)

**Goal:** Handle new environment tools gracefully.

**Deliverables:**
1. Create `environment/config_generator.py`
2. Implement environment compatibility checking
3. Implement minimal config file generation
4. User prompts for new tools
5. Unit tests

**Acceptance Criteria:**
- New tools are detected before generation
- User is warned about required actions
- Minimal configs are created on request

### Milestone 5: CLI Integration (1 day)

**Goal:** Integrate new functionality into CLI.

**Deliverables:**
1. Update `add` command to use source detection
2. Add `--templates-source` option for override
3. Improve error messages and user guidance
4. Update help text and documentation

**Acceptance Criteria:**
- `monorepo-builder add` works without explicit templates path
- User can override with explicit path/URL
- Clear error messages when source unavailable

### Milestone 6: Just Action Integration (1 day)

**Goal:** Add `just add-subproject` action to generated monorepos.

**Deliverables:**
1. Add `add-subproject` recipe to root justfile template
2. Recipe invokes `monorepo-builder add`
3. Documentation in generated README

**Acceptance Criteria:**
- `just add-subproject` works in generated monorepos
- Recipe handles missing monorepo-builder gracefully

### Milestone 7: Documentation and Testing (1 day)

**Goal:** Complete documentation and test coverage.

**Deliverables:**
1. Update README with new functionality
2. Add usage examples
3. Ensure >80% test coverage
4. End-to-end test for complete flow

**Acceptance Criteria:**
- Documentation is complete and accurate
- All tests pass
- Coverage meets threshold

---

## Code Simplicity Guidelines

### Principles

1. **Single Responsibility:** Each class/function does one thing well
2. **Explicit over Implicit:** Prefer clear, verbose code over clever shortcuts
3. **Fail Fast:** Validate inputs early and raise clear errors
4. **Composition over Inheritance:** Use composition for flexibility
5. **Dependency Injection:** Pass dependencies, don't create them internally

### Code Style

```python
# Good: Clear, explicit, single responsibility
class TemplateSourceDetector:
    """Detects the source location of Cookiecutter templates."""

    def detect(self, metadata: MonorepoMetadata) -> TemplateSourceConfig:
        """Detect template source from metadata or use fallback.

        Simple two-step detection:
        1. Check metadata for stored source
        2. Fall back to ~/.local/share/Cookiecutters/templates

        Args:
            metadata: Existing monorepo metadata.

        Returns:
            TemplateSourceConfig from metadata or fallback.

        Raises:
            TemplateSourceError: If neither source is available.
        """
        # Primary: Check metadata for stored source
        source = self.detect_from_metadata(metadata)
        if source is not None:
            return source

        # Fallback: Use standard location
        if FALLBACK_TEMPLATES_PATH.is_dir():
            return TemplateSourceConfig(type="local", path=str(FALLBACK_TEMPLATES_PATH))

        # Neither available - raise clear error
        raise TemplateSourceError(
            f"Template source not found. "
            f"Set up {FALLBACK_TEMPLATES_PATH} or specify --templates-dir."
        )
```

### Error Handling

```python
# Good: Clear error messages with actionable suggestions
class TemplateSourceError(MonorepoBuilderError):
    """Raised when template source cannot be resolved."""

    def __init__(
        self,
        message: str,
        source: TemplateSourceConfig | None = None,
        suggestions: list[str] | None = None,
    ):
        self.source = source
        self.suggestions = suggestions or [
            "Specify templates directory with --templates-dir",
            "Clone the Cookiecutters repository locally",
            "Check that the path in .monorepo.yaml is correct",
        ]
        super().__init__(message)
```

### Testing

```python
# Good: Clear test names, arrange-act-assert pattern
def test_detect_from_metadata_returns_none_when_no_source_configured(self):
    """Should return None when metadata has no template_source field."""
    # Arrange
    metadata = MonorepoMetadata(
        name="test",
        projects={},
        # No template_source field
    )
    detector = TemplateSourceDetector()

    # Act
    result = detector.detect_from_metadata(metadata)

    # Assert
    assert result is None
```

---

## References

### Cookiecutter Documentation
- [Replay Project Generation](https://cookiecutter.readthedocs.io/en/stable/advanced/replay.html)
- [API Reference](https://cookiecutter.readthedocs.io/en/stable/api.html)

### Cookiecutter Source Code
- [main.py](https://github.com/cookiecutter/cookiecutter/blob/main/cookiecutter/main.py) - Main entry point
- [replay.py](https://github.com/cookiecutter/cookiecutter/blob/main/cookiecutter/replay.py) - Replay functionality
- [repository.py](https://github.com/cookiecutter/cookiecutter/blob/main/cookiecutter/repository.py) - Repository handling

### Existing Monorepo Builder Code
- [`builder.py`](../scripts/monorepo-builder/monorepo_builder/core/builder.py) - Main orchestrator
- [`cli.py`](../scripts/monorepo-builder/monorepo_builder/cli.py) - CLI interface
- [`discovery.py`](../scripts/monorepo-builder/monorepo_builder/templates/discovery.py) - Template discovery
- [`models.py`](../scripts/monorepo-builder/monorepo_builder/core/models.py) - Data models
