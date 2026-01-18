"""Version discovery service - main orchestrator."""

from __future__ import annotations

import asyncio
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
        6. VcpkgSource (80) - Installed via vcpkg
        7. MiseRemoteSource (75) - Available for download via mise
        8. MambaRemoteSource (75) - Available in conda-forge/channels
        9. SpackBuildcacheSource (70) - Pre-built Spack binaries
        10. VcpkgRemoteSource (70) - Available for download via vcpkg
        11. PyenvRemoteSource (70) - Available for download via pyenv
        12. SpackRepositorySource (50) - Requires compilation from source
        """
        return [
            # Installed sources (highest priority)
            SystemPathSource(),
            SpackInstalledSource(),
            MiseSource(),
            PyenvSource(),
            MambaSource(),
            VcpkgSource(),
            # Remote/available sources (lower priority - require download)
            MiseRemoteSource(),
            MambaRemoteSource(),
            SpackBuildcacheSource(),
            VcpkgRemoteSource(),
            PyenvRemoteSource(),
            SpackRepositorySource(),
        ]

    async def discover_versions(
        self,
        requirement: ToolRequirement,
    ) -> list[VersionInfo]:
        """Discover all available versions for a tool requirement.

        Args:
            requirement: The tool requirement

        Returns:
            List of discovered versions from all sources (deduplicated)
        """
        all_versions: list[VersionInfo] = []

        # Query all sources in parallel
        tasks = []
        for source in self.sources:
            tasks.append(self._discover_from_source(source, requirement))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in results:
            if isinstance(result, list):
                all_versions.extend(result)
            # Silently ignore exceptions from individual sources

        # Normalize versions for tools with multiple versioning schemes
        # (e.g., protobuf 3.29.3 -> 29.3)
        normalized_versions = self._normalize_versions(all_versions, requirement.name)

        # Deduplicate versions by (version, source) tuple
        # When duplicates exist, prefer the one with a valid path
        return self._deduplicate_versions(normalized_versions)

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

    async def _discover_from_source(
        self,
        source: VersionSourceBase,
        requirement: ToolRequirement,
    ) -> list[VersionInfo]:
        """Discover versions from a single source.

        Args:
            source: The version source
            requirement: The tool requirement

        Returns:
            List of discovered versions
        """
        if not await source.is_available():
            return []

        return await source.discover(requirement)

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

    async def discover_and_select(
        self,
        requirement: ToolRequirement,
    ) -> DiscoveryResult:
        """Discover versions and select the best one.

        Args:
            requirement: The tool requirement

        Returns:
            Discovery result with versions and selection
        """
        try:
            versions = await self.discover_versions(requirement)
            selected = self.select_version(versions, requirement)

            return DiscoveryResult(
                requirement=requirement,
                versions=versions,
                selected=selected,
            )
        except Exception as e:
            return DiscoveryResult(
                requirement=requirement,
                error=str(e),
            )

    async def process_metafile(
        self,
        metafile_path: Path,
    ) -> DiscoveryReport:
        """Process a template metafile and discover all tool versions.

        Args:
            metafile_path: Path to the template metafile

        Returns:
            Complete discovery report
        """
        metafile = self.parser.parse_file(metafile_path)
        return await self.process_metafile_object(metafile, metafile_path)

    async def process_metafile_object(
        self,
        metafile: TemplateMetafile,
        metafile_path: Path | None = None,
    ) -> DiscoveryReport:
        """Process a parsed metafile and discover all tool versions.

        Args:
            metafile: Parsed template metafile
            metafile_path: Optional path for reporting

        Returns:
            Complete discovery report
        """
        results: dict[str, DiscoveryResult] = {}

        # Process all tools in parallel
        tasks = []
        tool_names = []

        for name, requirement in metafile.tools.items():
            tasks.append(self.discover_and_select(requirement))
            tool_names.append(name)

        task_results = await asyncio.gather(*tasks)

        for name, result in zip(tool_names, task_results):
            results[name] = result

        return DiscoveryReport(
            metafile_path=metafile_path,
            results=results,
        )

    async def get_available_sources(self) -> list[VersionSourceBase]:
        """Get list of currently available sources.

        Returns:
            List of sources that are available
        """
        available = []
        for source in self.sources:
            if await source.is_available():
                available.append(source)
        return available
