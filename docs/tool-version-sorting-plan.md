# Tool Version Sorting Plan

## Overview

This document describes the new sorting logic for tool versions in the version-discovery module.

## Current State

The existing implementation in [`sorter.py`](../version-discovery/spack_version_discovery/sorter.py) has issues:

1. **System path not prioritized**: The `_get_source_tier()` method only gives tier 1 to system_path when `requirement.use_system=True`, but `use_system` defaults to `False` in `ToolRequirement`.

2. **Major version filtering**: The filter groups by `(source, major_version)` which is correct, but the interaction with the sorting tiers may cause unexpected results.

## Requirements

### External Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `USER_BLACKLIST` | `set[str]` | `{}` | Package managers to exclude |
| `USER_PREFERENCE` | `list[str]` | `[]` | Preferred package managers (order matters) |
| `ONLY_MAJOR_VERSIONS` | `bool` | `True` | Show only latest minor per major per source |

### Filtering (Applied First)

1. Remove versions from blacklisted sources
2. If `ONLY_MAJOR_VERSIONS=True`:
   - Group versions by `(source, major_version)`
   - Keep only the highest version in each group
   - Major version extraction is tool-specific (see below)

### Sorting Criteria (In Order)

1. **Source Preference Tier** (ascending, 1 is best):
   - Tier 1: System-provided (always, not conditional on `use_system`)
   - Tier 2: Preferred source (from `USER_PREFERENCE` list)
   - Tier 3: Other installed sources
   - Tier 4: Not installed sources

2. **Time Tier** (ascending, 1 is fastest):
   - Tier 1: Already installed
   - Tier 2: Ready to download (pre-built binaries)
   - Tier 3: Ready to build (requires compilation)

3. **Version** (descending, higher is better)

### Major Version Extraction

Tool-specific major version extraction:

| Tool Pattern | Major Version | Example |
|--------------|---------------|---------|
| `python` | `X.Y` | 3.14.2 → (3, 14) |
| `node`, `openjdk`, `java` | `X` | 21.0.3 → (21,) |
| `gcc`, `llvm`, `clang` | `X` | 15.2.0 → (15,) |
| Default | `X.Y` | 1.2.3 → (1, 2) |

## Implementation Plan

### Files to Modify

1. **[`sorter.py`](../version-discovery/spack_version_discovery/sorter.py)**:
   - Fix `_get_source_tier()` to always give tier 1 to `system_path`
   - The `use_system` flag should affect whether system versions are *eligible* for selection, not their sorting tier

2. **[`major_version.py`](../version-discovery/spack_version_discovery/major_version.py)** (already exists):
   - Verify tool-specific extraction logic is correct

3. **[`cli.py`](../version-discovery/spack_version_discovery/cli.py)**:
   - Ensure `--blacklist`, `--prefer`, `--all-versions` options work correctly

### Key Changes

```python
# In sorter.py, _get_source_tier() should be:
def _get_source_tier(self, version: VersionInfo, requirement: ToolRequirement) -> int:
    source_name = version.source.value

    # Tier 1: System-provided (always first, regardless of use_system)
    if version.source == VersionSource.SYSTEM_PATH:
        return 1

    # Tier 2: Preferred source
    if source_name in self.config.preferred_sources:
        return 2

    # Tier 3: Other installed
    if version.is_installed:
        return 3

    # Tier 4: Not installed
    return 4
```

### Version Sources

| Source | `is_installed` | Time Tier |
|--------|----------------|-----------|
| `system_path` | True | 1 (installed) |
| `spack_installed` | True | 1 (installed) |
| `mise` | True | 1 (installed) |
| `pyenv` | True | 1 (installed) |
| `mamba` | True | 1 (installed) |
| `mise_remote` | False | 2 (download) |
| `pyenv_remote` | False | 2 (download) |
| `mamba_remote` | False | 2 (download) |
| `spack_buildcache` | False | 2 (download) |
| `spack_repository` | False | 3 (build) |

## Testing

After implementation:
1. Run `just validate` in version-discovery directory
2. Run `prek run` for pre-commit checks
3. Test with `spack-version-discovery select python` and verify:
   - System path versions appear first
   - Installed versions from other sources appear next
   - Non-installed versions appear last
   - Within each tier, higher versions appear first
