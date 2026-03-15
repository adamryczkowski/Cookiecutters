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

    favored_managers: list[str] = field(default_factory=list)
    """Package manager families to elevate to tier 1 (e.g., ['brew', 'spack'])."""


# Sources that provide pre-built binaries (ready to download)
_DOWNLOAD_SOURCES = frozenset(
    {
        VersionSource.MISE_REMOTE,
        VersionSource.PYENV_REMOTE,
        VersionSource.MAMBA_REMOTE,
        VersionSource.VCPKG_REMOTE,
        VersionSource.BREW_REMOTE,
        VersionSource.SPACK_BUILDCACHE,
    }
)

# Source families for deduplication - only deduplicate within the same family
_SOURCE_FAMILIES: dict[VersionSource, str] = {
    VersionSource.SYSTEM_PATH: "system",
    VersionSource.SPACK_INSTALLED: "spack",
    VersionSource.SPACK_BUILDCACHE: "spack",
    VersionSource.SPACK_REPOSITORY: "spack",
    VersionSource.MISE: "mise",
    VersionSource.MISE_REMOTE: "mise",
    VersionSource.MAMBA: "mamba",
    VersionSource.MAMBA_REMOTE: "mamba",
    VersionSource.PYENV: "pyenv",
    VersionSource.PYENV_REMOTE: "pyenv",
    VersionSource.VCPKG: "vcpkg",
    VersionSource.VCPKG_REMOTE: "vcpkg",
    VersionSource.BREW: "brew",
    VersionSource.BREW_REMOTE: "brew",
}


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
        1. Remove blacklisted sources (USER_BLACKLIST)
        2. Keep only latest minor per major version across ALL sources
           (if only_major_versions=True). For each major version, only
           versions matching the highest available version are kept.

        Sorting (ascending key, lower values first):
        1. Source preference tier (1-4):
           1=system-provided, 2=preferred source, 3=other installed, 4=not installed
        2. Time tier (1-3):
           1=already installed, 2=ready to download, 3=ready to build
        3. Version (descending - negated for ascending sort)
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
        """Keep only latest minor version per major version PER SOURCE.

        For each (source, major_version) combination, find the highest version
        available from that source, then keep only that version.

        IMPORTANT: Installed versions are ALWAYS preserved, regardless of whether
        a higher version is available from a remote source. This ensures users
        can always see and select their already-installed versions.

        DEDUPLICATION: If a version is already installed from a source family,
        do not show it again from remote sources in the SAME family. For example:
        - spack_installed 3.12.12 filters out spack_repository 3.12.12 (same family)
        - mise 4.2.0 does NOT filter out spack_repository 4.2.0 (different families)

        Example with CMake:
        - Input: mise_remote 4.2.1, spack_repository 4.2.0, mise_remote 4.1.4, spack 4.1.2
        - For major 4.2 from mise_remote: keep 4.2.1
        - For major 4.2 from spack_repository: keep 4.2.0
        - For major 4.1 from mise_remote: keep 4.1.4
        - For major 4.1 from spack_repository: keep 4.1.2
        - Output: all four versions (highest per source per major)
        """
        # Step 1: Separate installed and non-installed versions
        installed_versions = [v for v in versions if v.is_installed]
        non_installed_versions = [v for v in versions if not v.is_installed]

        # Step 2: Collect installed version strings PER SOURCE FAMILY for deduplication
        # Key: (family, version_string), Value: True if installed
        installed_per_family: dict[tuple[str, str], bool] = {}
        for v in installed_versions:
            family = _SOURCE_FAMILIES.get(v.source, v.source.value)
            installed_per_family[(family, v.version)] = True

        # Step 3: Filter out non-installed versions that match an installed version
        # in the SAME source family
        non_installed_versions = [
            v
            for v in non_installed_versions
            if (_SOURCE_FAMILIES.get(v.source, v.source.value), v.version)
            not in installed_per_family
        ]

        # Step 4: Find the highest version for each (source, major) combination
        # Key: (source, major_version), Value: highest version tuple
        highest_per_source_major: dict[tuple[VersionSource, tuple[int, ...]], tuple[int, ...]] = {}

        for v in non_installed_versions:
            v_tuple = _version_tuple(v.version)
            major = get_major_version(tool_name, v_tuple)
            key = (v.source, major)
            if key not in highest_per_source_major or v_tuple > highest_per_source_major[key]:
                highest_per_source_major[key] = v_tuple

        # Step 5: Keep only non-installed versions that match the highest for their (source, major)
        filtered_non_installed = []
        for v in non_installed_versions:
            v_tuple = _version_tuple(v.version)
            major = get_major_version(tool_name, v_tuple)
            key = (v.source, major)
            if v_tuple == highest_per_source_major.get(key):
                filtered_non_installed.append(v)

        # Step 6: Combine installed versions (always kept) with filtered non-installed
        return installed_versions + filtered_non_installed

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

        Without favored_managers:
        1 = system-provided (always first, regardless of use_system flag)
        2 = preferred source (from preferred_sources list)
        3 = other installed source
        4 = not installed source

        With favored_managers:
        1 = favored manager family sources (elevated)
        2 = system path (demoted) or preferred sources
        3 = other installed source
        4 = not installed source

        Note: The use_system flag affects whether system versions are *eligible*
        for selection, not their sorting tier. System PATH versions always get
        tier 1 because they represent the most immediately available option.
        """
        source_name = version.source.value
        family = _SOURCE_FAMILIES.get(version.source)

        # When favored_managers is set, re-tier based on manager preference
        if self.config.favored_managers:
            # Tier 1: Favored manager sources (elevated)
            if family and family in self.config.favored_managers:
                return 1
            # Tier 2: System path (demoted when managers are favored)
            if version.source == VersionSource.SYSTEM_PATH:
                return 2
            # Tier 2: Preferred sources (same as before)
            if source_name in self.config.preferred_sources:
                return 2
            # Tier 3: Other installed
            if version.is_installed:
                return 3
            # Tier 4: Not installed
            return 4

        # Original logic when no favored_managers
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
