"""Version discovery service - main orchestrator."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from spack_version_discovery.major_version import normalize_version
from spack_version_discovery.models import (
    DiscoveryReport,
    DiscoveryResult,
    TemplateMetafile,
    ToolRequirement,
    VersionInfo,
    VersionSource,
)
from spack_version_discovery.parser import MetafileParser
from spack_version_discovery.selector import VersionSelector
from spack_version_discovery.sources.base import VersionSourceBase

if TYPE_CHECKING:
    from spack_version_discovery.sorter import SortingConfig
from spack_version_discovery.sources.brew import BrewRemoteSource, BrewSource
from spack_version_discovery.sources.mamba import MambaRemoteSource, MambaSource
from spack_version_discovery.sources.mise import MiseRemoteSource, MiseSource
from spack_version_discovery.sources.pyenv import PyenvRemoteSource, PyenvSource
from spack_version_discovery.sources.spack_buildcache import SpackBuildcacheSource
from spack_version_discovery.sources.spack_installed import SpackInstalledSource
from spack_version_discovery.sources.spack_repository import SpackRepositorySource
from spack_version_discovery.sources.system_path import SystemPathSource
from spack_version_discovery.sources.vcpkg import VcpkgRemoteSource, VcpkgSource


class VersionDiscoveryService:
    """Main service for discovering and selecting tool versions."""

    def __init__(
        self,
        sources: list[VersionSourceBase] | None = None,
        selector: VersionSelector | None = None,
        parser: MetafileParser | None = None,
    ) -> None:
        """Initialize the service.

        Args:
            sources: List of version sources to use (default: all sources)
            selector: Version selector to use (default: VersionSelector)
            parser: Metafile parser to use (default: MetafileParser)
        """
        self.sources = sources or self._default_sources()
        self.selector = selector or VersionSelector()
        self.parser = parser or MetafileParser()

    def _default_sources(self) -> list[VersionSourceBase]:
        """Create the default list of version sources.

        Sources are ordered by priority (highest first):
        1. SystemPathSource (100) - Already installed and immediately available
        2. SpackInstalledSource (90) - Already installed via Spack
        3. MiseSource (85) - Installed via mise
        4. PyenvSource (85) - Installed via pyenv
        5. MambaSource (85) - Installed in mamba/conda environments
        6. BrewSource (82) - Installed via Homebrew
        7. VcpkgSource (80) - Installed via vcpkg
        8. MiseRemoteSource (75) - Available for download via mise
        9. MambaRemoteSource (75) - Available in conda-forge/channels
        10. BrewRemoteSource (72) - Available for download via Homebrew
        11. SpackBuildcacheSource (70) - Pre-built Spack binaries
        12. VcpkgRemoteSource (70) - Available for download via vcpkg
        13. PyenvRemoteSource (70) - Available for download via pyenv
        14. SpackRepositorySource (50) - Requires compilation from source
        """
        return [
            # Installed sources (highest priority)
            SystemPathSource(),
            SpackInstalledSource(),
            MiseSource(),
            PyenvSource(),
            MambaSource(),
            BrewSource(),
            VcpkgSource(),
            # Remote/available sources (lower priority - require download)
            MiseRemoteSource(),
            MambaRemoteSource(),
            BrewRemoteSource(),
            SpackBuildcacheSource(),
            VcpkgRemoteSource(),
            PyenvRemoteSource(),
            SpackRepositorySource(),
        ]

    def discover_versions(
        self,
        requirement: ToolRequirement,
    ) -> tuple[list[VersionInfo], list[str]]:
        """Discover all available versions for a tool requirement.

        Queries all sources sequentially. Collects errors from any
        source failures but continues with whatever versions
        were successfully discovered.

        Args:
            requirement: The tool requirement

        Returns:
            Tuple of (versions, error_messages) where versions is
            deduplicated list from all sources
        """
        all_versions: list[VersionInfo] = []
        all_errors: list[str] = []

        for source in self.sources:
            if not source.is_available():
                continue

            result = source.discover_safe(requirement)
            all_versions.extend(result.versions)
            if result.error_message:
                all_errors.append(result.error_message)

        # Normalize versions for tools with multiple versioning schemes
        # (e.g., protobuf 3.29.3 -> 29.3)
        normalized_versions = self._normalize_versions(all_versions, requirement.name)

        # Deduplicate versions by (version, source) tuple
        # When duplicates exist, prefer the one with a valid path
        deduplicated = self._deduplicate_versions(normalized_versions)

        return deduplicated, all_errors

    def _normalize_versions(
        self,
        versions: list[VersionInfo],
        tool_name: str,
    ) -> list[VersionInfo]:
        """Normalize version strings for tools with multiple versioning schemes.

        Some tools like protobuf have multiple versioning conventions that need
        to be unified for consistent comparison and selection.

        Args:
            versions: List of versions to normalize
            tool_name: Name of the tool

        Returns:
            List of versions with normalized version strings
        """
        normalized = []
        for v in versions:
            new_version = normalize_version(tool_name, v.version)
            if new_version != v.version:
                # Create a new VersionInfo with the normalized version
                normalized.append(
                    VersionInfo(
                        version=new_version,
                        source=v.source,
                        path=v.path,
                        spack_spec=v.spack_spec,
                        variants=v.variants,
                        is_installed=v.is_installed,
                        priority=v.priority,
                    )
                )
            else:
                normalized.append(v)
        return normalized

    def _deduplicate_versions(
        self,
        versions: list[VersionInfo],
    ) -> list[VersionInfo]:
        """Deduplicate versions by (version, source) tuple.

        When duplicates exist, prefer the one with a valid path.

        Args:
            versions: List of versions to deduplicate

        Returns:
            Deduplicated list of versions
        """
        seen: dict[tuple[str, VersionSource], VersionInfo] = {}
        for v in versions:
            key = (v.version, v.source)
            if key not in seen:
                seen[key] = v
            elif v.path and not seen[key].path:
                # Prefer version with a valid path
                seen[key] = v
        return list(seen.values())

    def _log_errors(self, errors: list[str]) -> None:
        """Log source errors to stderr."""
        for error in errors:
            print(f"Warning: {error}", file=sys.stderr)

    def select_version(
        self,
        versions: list[VersionInfo],
        requirement: ToolRequirement,
        sorting_config: SortingConfig | None = None,
    ) -> VersionInfo | None:
        """Select the best version from discovered versions.

        Args:
            versions: List of discovered versions
            requirement: The tool requirement with constraints
            sorting_config: Optional sorting configuration for new sorting logic

        Returns:
            The selected version, or None if no match
        """
        if sorting_config is not None:
            return self.selector.select_with_config(versions, requirement, sorting_config)
        return self.selector.select(versions, requirement)

    def get_sorted_versions(
        self,
        versions: list[VersionInfo],
        requirement: ToolRequirement,
        sorting_config: SortingConfig | None = None,
    ) -> list[VersionInfo]:
        """Get all versions filtered and sorted according to configuration.

        Useful for interactive selection where user chooses from a list.
        """
        return self.selector.get_sorted_versions(versions, requirement, sorting_config)

    def discover_and_select(
        self,
        requirement: ToolRequirement,
    ) -> tuple[DiscoveryResult, list[str]]:
        """Discover versions and select the best one.

        Args:
            requirement: The tool requirement

        Returns:
            Tuple of (DiscoveryResult, error_messages)
        """
        try:
            versions, errors = self.discover_versions(requirement)
            selected = self.select_version(versions, requirement)

            return DiscoveryResult(
                requirement=requirement,
                versions=versions,
                selected=selected,
            ), errors
        except Exception as e:
            return DiscoveryResult(
                requirement=requirement,
                error=str(e),
            ), [str(e)]

    def process_metafile(
        self,
        metafile_path: Path,
    ) -> tuple[DiscoveryReport, list[str]]:
        """Process a template metafile and discover all tool versions.

        Args:
            metafile_path: Path to the template metafile

        Returns:
            Tuple of (DiscoveryReport, all_error_messages)
        """
        metafile = self.parser.parse_file(metafile_path)
        return self.process_metafile_object(metafile, metafile_path)

    def process_metafile_object(
        self,
        metafile: TemplateMetafile,
        metafile_path: Path | None = None,
    ) -> tuple[DiscoveryReport, list[str]]:
        """Process a parsed metafile and discover all tool versions.

        Args:
            metafile: Parsed template metafile
            metafile_path: Optional path for reporting

        Returns:
            Tuple of (DiscoveryReport, all_error_messages)
        """
        results: dict[str, DiscoveryResult] = {}
        all_errors: list[str] = []

        # Process all tools sequentially
        for name, requirement in metafile.tools.items():
            result, errors = self.discover_and_select(requirement)
            results[name] = result
            all_errors.extend(errors)

        return DiscoveryReport(
            metafile_path=metafile_path,
            results=results,
        ), all_errors

    def get_available_sources(self) -> list[VersionSourceBase]:
        """Get list of currently available sources.

        Returns:
            List of sources that are available
        """
        available = []
        for source in self.sources:
            if source.is_available():
                available.append(source)
        return available
