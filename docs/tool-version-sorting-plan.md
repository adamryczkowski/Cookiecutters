# Tool Version Sorting Implementation Plan

## Overview

This document describes the plan to implement a new version sorting logic for the version-discovery module. The new logic replaces the current priority-based sorting with a more sophisticated algorithm that considers user preferences, blacklists, and major version filtering.

## Current State

The current sorting in [`selector.py`](../version-discovery/spack_version_discovery/selector.py) uses:

1. `is_installed` (boolean) - Installed versions first
2. `priority` (integer) - Source-based priority (system_path=100, spack_installed=90, mise=85, etc.)
3. `version` (parsed) - Higher versions first within same priority

## New Sorting Logic

### External Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `USER_BLACKLIST` | `set[str]` | `set()` | Package managers to exclude |
| `USER_PREFERENCE` | `list[str]` | `[]` | Preferred package managers (previously selected) |
| `ONLY_MAJOR_VERSIONS` | `bool` | `True` | Show only latest minor per major version |

### Filtering Phase

Applied before sorting:

1. **Blacklist filter**: Remove versions from sources in `USER_BLACKLIST`
2. **Major version filter** (if `ONLY_MAJOR_VERSIONS=True`): Keep only the latest minor version within each major version per source

### Sorting Criteria (ascending order)

1. **Source preference tier** (1-4):
   - 1 = system-provided (if `use_system=True` for the tool)
   - 2 = preferred tool (source in `USER_PREFERENCE`)
   - 3 = other installed tool
   - 4 = not installed tool

2. **Time tier** (1-3):
   - 1 = Already installed
   - 2 = Ready to download (pre-built binaries)
   - 3 = Ready to build (requires compilation)

3. **Version** (descending): Higher versions first

## Implementation Plan

### 1. Add Major Version Extraction Registry

**File**: `version-discovery/spack_version_discovery/major_version.py` (new)

```python
"""Major version extraction logic per tool type."""

from typing import Callable

# Registry: tool_name -> function(version_tuple) -> major_version_tuple
MAJOR_VERSION_EXTRACTORS: dict[str, Callable[[tuple[int, ...]], tuple[int, ...]]] = {
    # Python: X.Y is major (3.12.x, 3.13.x are different major versions)
    "python": lambda v: v[:2] if len(v) >= 2 else v,
    "python3": lambda v: v[:2] if len(v) >= 2 else v,

    # Node.js: X is major (20.x.x, 22.x.x are different major versions)
    "node": lambda v: v[:1] if len(v) >= 1 else v,
    "nodejs": lambda v: v[:1] if len(v) >= 1 else v,
    "node-js": lambda v: v[:1] if len(v) >= 1 else v,

    # Java/OpenJDK: X is major (17.x.x, 21.x.x are different major versions)
    "java": lambda v: v[:1] if len(v) >= 1 else v,
    "openjdk": lambda v: v[:1] if len(v) >= 1 else v,

    # Compilers: X is major
    "gcc": lambda v: v[:1] if len(v) >= 1 else v,
    "clang": lambda v: v[:1] if len(v) >= 1 else v,
    "llvm": lambda v: v[:1] if len(v) >= 1 else v,

    # Ruby: X.Y is major
    "ruby": lambda v: v[:2] if len(v) >= 2 else v,

    # Go: X.Y is major (1.21.x, 1.22.x are different major versions)
    "go": lambda v: v[:2] if len(v) >= 2 else v,
    "golang": lambda v: v[:2] if len(v) >= 2 else v,

    # Rust: X.Y is major
    "rust": lambda v: v[:2] if len(v) >= 2 else v,
}

def get_major_version(tool_name: str, version_tuple: tuple[int, ...]) -> tuple[int, ...]:
    """Extract major version for a tool."""
    extractor = MAJOR_VERSION_EXTRACTORS.get(tool_name)
    if extractor:
        return extractor(version_tuple)
    # Default: X.Y is major
    return version_tuple[:2] if len(version_tuple) >= 2 else version_tuple
```

### 2. Add Time Tier Classification

**File**: `version-discovery/spack_version_discovery/models.py`

Add to `VersionSource` enum classification:

```python
# Add method to VersionSource or create utility function
def get_time_tier(source: VersionSource, is_installed: bool) -> int:
    """Get time tier for a version source.

    Returns:
        1 = Already installed
        2 = Ready to download (pre-built)
        3 = Ready to build (compilation required)
    """
    if is_installed:
        return 1

    # Sources that provide pre-built binaries
    DOWNLOAD_SOURCES = {
        VersionSource.MISE_REMOTE,
        VersionSource.PYENV_REMOTE,
        VersionSource.MAMBA_REMOTE,
        VersionSource.SPACK_BUILDCACHE,
    }

    if source in DOWNLOAD_SOURCES:
        return 2

    # SPACK_REPOSITORY requires building from source
    return 3
```

### 3. Create Sorting Configuration Model

**File**: `version-discovery/spack_version_discovery/models.py`

Add new model:

```python
class SortingConfig(BaseModel):
    """Configuration for version sorting."""

    blacklist: set[str] = Field(
        default_factory=set,
        description="Package manager sources to exclude"
    )
    preferred_sources: list[str] = Field(
        default_factory=list,
        description="Preferred package managers (in order of preference)"
    )
    only_major_versions: bool = Field(
        True,
        description="Show only latest minor version per major version"
    )
```

### 4. Create Version Sorter Class

**File**: `version-discovery/spack_version_discovery/sorter.py` (new)

```python
"""Version sorting with user preferences and filtering."""

from spack_version_discovery.models import (
    SortingConfig,
    ToolRequirement,
    VersionInfo,
    VersionSource,
)
from spack_version_discovery.major_version import get_major_version


class VersionSorter:
    """Sorts and filters versions according to user preferences."""

    def __init__(self, config: SortingConfig | None = None):
        self.config = config or SortingConfig()

    def filter_and_sort(
        self,
        versions: list[VersionInfo],
        requirement: ToolRequirement,
    ) -> list[VersionInfo]:
        """Filter and sort versions according to configuration."""
        # Phase 1: Apply filters
        filtered = self._apply_blacklist(versions)
        if self.config.only_major_versions:
            filtered = self._filter_major_versions(filtered, requirement.name)

        # Phase 2: Sort
        return self._sort_versions(filtered, requirement)

    def _apply_blacklist(self, versions: list[VersionInfo]) -> list[VersionInfo]:
        """Remove versions from blacklisted sources."""
        if not self.config.blacklist:
            return versions
        return [
            v for v in versions
            if v.source.value not in self.config.blacklist
        ]

    def _filter_major_versions(
        self,
        versions: list[VersionInfo],
        tool_name: str,
    ) -> list[VersionInfo]:
        """Keep only latest minor version per major version per source."""
        # Group by (source, major_version)
        groups: dict[tuple[VersionSource, tuple[int, ...]], list[VersionInfo]] = {}

        for v in versions:
            v_tuple = self._version_tuple(v.version)
            major = get_major_version(tool_name, v_tuple)
            key = (v.source, major)
            if key not in groups:
                groups[key] = []
            groups[key].append(v)

        # Keep only the highest version in each group
        result = []
        for group_versions in groups.values():
            best = max(group_versions, key=lambda v: self._version_tuple(v.version))
            result.append(best)

        return result

    def _sort_versions(
        self,
        versions: list[VersionInfo],
        requirement: ToolRequirement,
    ) -> list[VersionInfo]:
        """Sort versions by preference, time tier, and version."""

        def sort_key(v: VersionInfo) -> tuple:
            source_tier = self._get_source_tier(v, requirement)
            time_tier = self._get_time_tier(v)
            # Negate version tuple for descending order
            version_tuple = self._version_tuple(v.version)
            neg_version = tuple(-x for x in version_tuple)

            return (source_tier, time_tier, neg_version)

        return sorted(versions, key=sort_key)

    def _get_source_tier(
        self,
        version: VersionInfo,
        requirement: ToolRequirement,
    ) -> int:
        """Get source preference tier (1-4)."""
        source_name = version.source.value

        # Tier 1: System-provided (if use_system=True)
        if requirement.use_system and version.source == VersionSource.SYSTEM_PATH:
            return 1

        # Tier 2: Preferred source
        if source_name in self.config.preferred_sources:
            return 2

        # Tier 3: Other installed
        if version.is_installed:
            return 3

        # Tier 4: Not installed
        return 4

    def _get_time_tier(self, version: VersionInfo) -> int:
        """Get time tier (1-3)."""
        if version.is_installed:
            return 1

        DOWNLOAD_SOURCES = {
            VersionSource.MISE_REMOTE,
            VersionSource.PYENV_REMOTE,
            VersionSource.MAMBA_REMOTE,
            VersionSource.SPACK_BUILDCACHE,
        }

        if version.source in DOWNLOAD_SOURCES:
            return 2

        return 3

    def _version_tuple(self, version: str) -> tuple[int, ...]:
        """Convert version string to comparable tuple."""
        import re
        parts = re.findall(r"\d+", version)
        return tuple(int(p) for p in parts)
```

### 5. Update VersionSelector

**File**: `version-discovery/spack_version_discovery/selector.py`

Modify [`VersionSelector.select()`](../version-discovery/spack_version_discovery/selector.py:18) to use the new sorter:

```python
def select(
    self,
    versions: list[VersionInfo],
    requirement: ToolRequirement,
    sorting_config: SortingConfig | None = None,
) -> VersionInfo | None:
    """Select the best version that satisfies the requirement."""
    if not versions:
        return None

    # Filter by version constraint
    matching = self.filter_by_constraint(versions, requirement.version_constraint)
    if not matching:
        return None

    # Apply new sorting logic
    sorter = VersionSorter(sorting_config)
    sorted_versions = sorter.filter_and_sort(matching, requirement)

    return sorted_versions[0] if sorted_versions else None
```

### 6. Update Service Layer

**File**: `version-discovery/spack_version_discovery/service.py`

Add `SortingConfig` parameter to [`VersionDiscoveryService`](../version-discovery/spack_version_discovery/service.py:26):

```python
def __init__(
    self,
    sources: list[VersionSourceBase] | None = None,
    selector: VersionSelector | None = None,
    parser: MetafileParser | None = None,
    sorting_config: SortingConfig | None = None,
) -> None:
    # ... existing code ...
    self.sorting_config = sorting_config
```

Pass config to selector calls.

### 7. Update CLI

**File**: `version-discovery/spack_version_discovery/cli.py`

Add CLI options:

```
--blacklist <source>     Exclude package manager (repeatable)
--prefer <source>        Prefer package manager (repeatable, order matters)
--all-versions           Show all minor versions (disable ONLY_MAJOR_VERSIONS)
```

## File Changes Summary

| File | Action | Description |
|------|--------|-------------|
| `major_version.py` | Create | Major version extraction registry |
| `sorter.py` | Create | New VersionSorter class |
| `models.py` | Modify | Add SortingConfig model |
| `selector.py` | Modify | Integrate VersionSorter |
| `service.py` | Modify | Pass SortingConfig through |
| `cli.py` | Modify | Add CLI options |
| `tests/test_sorter.py` | Create | Tests for new sorting logic |
| `tests/test_major_version.py` | Create | Tests for major version extraction |

## Testing Strategy

1. **Unit tests for major version extraction**: Verify correct major version identification for each tool type
2. **Unit tests for filtering**: Test blacklist and major version filtering
3. **Unit tests for sorting**: Test all tier combinations
4. **Integration tests**: End-to-end selection with various configurations

## Migration Notes

- The new sorting is opt-in via `SortingConfig`
- Default behavior (empty config) approximates current behavior
- Existing `priority` field in `VersionInfo` becomes unused but remains for backward compatibility
