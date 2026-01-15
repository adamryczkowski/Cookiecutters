"""Version sorting with user preferences and filtering."""

import re
from dataclasses import dataclass, field

from spack_version_discovery.major_version import get_major_version
from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource


@dataclass
class SortingConfig:
    """Configuration for version sorting."""

    blacklist: set[str] = field(default_factory=set)
    """Package manager sources to exclude (e.g., {'spack_repository', 'pyenv'})."""

    preferred_sources: list[str] = field(default_factory=list)
    """Preferred package managers in order of preference."""

    only_major_versions: bool = True
    """Show only latest minor version per major version per source."""


# Sources that provide pre-built binaries (ready to download)
_DOWNLOAD_SOURCES = frozenset(
    {
        VersionSource.MISE_REMOTE,
        VersionSource.PYENV_REMOTE,
        VersionSource.MAMBA_REMOTE,
        VersionSource.VCPKG_REMOTE,
        VersionSource.SPACK_BUILDCACHE,
    }
)


class VersionSorter:
    """Sorts and filters versions according to user preferences."""

    def __init__(self, config: SortingConfig | None = None):
        self.config = config or SortingConfig()

    def filter_and_sort(
        self,
        versions: list[VersionInfo],
        requirement: ToolRequirement,
    ) -> list[VersionInfo]:
        """Filter and sort versions according to configuration.

        Filtering:
        1. Remove blacklisted sources
        2. Keep only latest minor per major version (if only_major_versions=True)

        Sorting (ascending):
        1. Source preference tier (1-4)
        2. Time tier (1-3)
        3. Version (descending)
        """
        filtered = self._apply_blacklist(versions)
        if self.config.only_major_versions:
            filtered = self._filter_major_versions(filtered, requirement.name)
        return self._sort_versions(filtered, requirement)

    def _apply_blacklist(self, versions: list[VersionInfo]) -> list[VersionInfo]:
        if not self.config.blacklist:
            return versions
        return [v for v in versions if v.source.value not in self.config.blacklist]

    def _filter_major_versions(
        self,
        versions: list[VersionInfo],
        tool_name: str,
    ) -> list[VersionInfo]:
        """Keep only latest minor version per major version per source."""
        # Group by (source, major_version)
        groups: dict[tuple[VersionSource, tuple[int, ...]], list[VersionInfo]] = {}

        for v in versions:
            v_tuple = _version_tuple(v.version)
            major = get_major_version(tool_name, v_tuple)
            key = (v.source, major)
            if key not in groups:
                groups[key] = []
            groups[key].append(v)

        # Keep only the highest version in each group
        result = []
        for group_versions in groups.values():
            best = max(group_versions, key=lambda v: _version_tuple(v.version))
            result.append(best)

        return result

    def _sort_versions(
        self,
        versions: list[VersionInfo],
        requirement: ToolRequirement,
    ) -> list[VersionInfo]:
        """Sort versions by preference tier, time tier, and version (descending)."""

        def sort_key(v: VersionInfo) -> tuple:
            source_tier = self._get_source_tier(v, requirement)
            time_tier = self._get_time_tier(v)
            # Negate version tuple for descending order
            version_tuple = _version_tuple(v.version)
            neg_version = tuple(-x for x in version_tuple)
            return (source_tier, time_tier, neg_version)

        return sorted(versions, key=sort_key)

    def _get_source_tier(
        self,
        version: VersionInfo,
        requirement: ToolRequirement,  # noqa: ARG002 - kept for API compatibility
    ) -> int:
        """Get source preference tier (1-4).

        1 = system-provided (always first, regardless of use_system flag)
        2 = preferred source (from USER_PREFERENCE list)
        3 = other installed source
        4 = not installed source

        Note: The use_system flag affects whether system versions are *eligible*
        for selection, not their sorting tier. System PATH versions always get
        tier 1 because they represent the most immediately available option.
        """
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

    def _get_time_tier(self, version: VersionInfo) -> int:
        """Get time tier (1-3).

        1 = Already installed
        2 = Ready to download (pre-built)
        3 = Ready to build (requires compilation)
        """
        if version.is_installed:
            return 1

        if version.source in _DOWNLOAD_SOURCES:
            return 2

        return 3


def _version_tuple(version: str) -> tuple[int, ...]:
    """Convert version string to comparable tuple."""
    parts = re.findall(r"\d+", version)
    return tuple(int(p) for p in parts)
