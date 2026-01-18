"""Tests for the service module."""

from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from spack_version_discovery.models import (
    TemplateMetadata,
    TemplateMetafile,
    ToolRequirement,
    VersionInfo,
    VersionSource,
)
from spack_version_discovery.service import VersionDiscoveryService
from spack_version_discovery.sources.base import VersionSourceBase


class MockSource(VersionSourceBase):
    """Mock version source for testing."""

    def __init__(
        self,
        source_type: VersionSource,
        priority: int,
        versions: list[VersionInfo] | None = None,
        available: bool = True,
    ) -> None:
        self._source_type = source_type
        self._priority = priority
        self._versions = versions or []
        self._available = available

    @property
    def source_type(self) -> VersionSource:
        return self._source_type

    @property
    def priority(self) -> int:
        return self._priority

    async def is_available(self) -> bool:
        return self._available

    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        return self._versions


class TestVersionDiscoveryService:
    """Tests for VersionDiscoveryService class."""

    @pytest.fixture
    def service(self) -> VersionDiscoveryService:
        """Create a VersionDiscoveryService instance with mock sources."""
        return VersionDiscoveryService(sources=[])

    @pytest.fixture
    def mock_sources(self) -> list[MockSource]:
        """Create mock sources for testing."""
        return [
            MockSource(
                VersionSource.SYSTEM_PATH,
                100,
                [
                    VersionInfo(
                        version="3.10.0",
                        source=VersionSource.SYSTEM_PATH,
                        path=Path("/usr/bin/python3"),
                        is_installed=True,
                        priority=100,
                    ),
                ],
            ),
            MockSource(
                VersionSource.SPACK_INSTALLED,
                90,
                [
                    VersionInfo(
                        version="3.11.0",
                        source=VersionSource.SPACK_INSTALLED,
                        is_installed=True,
                        priority=90,
                    ),
                ],
            ),
        ]

    @pytest.mark.asyncio
    async def test_discover_versions(
        self, service: VersionDiscoveryService, mock_sources: list[MockSource]
    ) -> None:
        """Test discovering versions from all sources."""
        service.sources = mock_sources
        requirement = ToolRequirement(name="python", version_constraint=">=3.10")

        versions = await service.discover_versions(requirement)

        assert len(versions) == 2
        assert any(v.version == "3.10.0" for v in versions)
        assert any(v.version == "3.11.0" for v in versions)

    @pytest.mark.asyncio
    async def test_discover_versions_filters_unavailable_sources(
        self, service: VersionDiscoveryService
    ) -> None:
        """Test that unavailable sources are skipped."""
        service.sources = [
            MockSource(
                VersionSource.SYSTEM_PATH,
                100,
                [
                    VersionInfo(
                        version="3.10.0",
                        source=VersionSource.SYSTEM_PATH,
                        is_installed=True,
                        priority=100,
                    )
                ],
                available=True,
            ),
            MockSource(
                VersionSource.SPACK_INSTALLED,
                90,
                [
                    VersionInfo(
                        version="3.11.0",
                        source=VersionSource.SPACK_INSTALLED,
                        is_installed=True,
                        priority=90,
                    )
                ],
                available=False,  # Not available
            ),
        ]
        requirement = ToolRequirement(name="python")

        versions = await service.discover_versions(requirement)

        assert len(versions) == 1
        assert versions[0].version == "3.10.0"

    @pytest.mark.asyncio
    async def test_select_version(
        self, service: VersionDiscoveryService, mock_sources: list[MockSource]
    ) -> None:
        """Test selecting best version based on requirement."""
        service.sources = mock_sources

        requirement = ToolRequirement(
            name="python",
            version_constraint=">=3.10",
            prefer_installed=True,
        )

        versions = await service.discover_versions(requirement)
        selected = service.select_version(versions, requirement)

        assert selected is not None
        # Both are installed, so highest priority wins (3.10.0 with priority 100)
        assert selected.version == "3.10.0"

    @pytest.mark.asyncio
    async def test_discover_and_select(
        self, service: VersionDiscoveryService, mock_sources: list[MockSource]
    ) -> None:
        """Test combined discover and select operation."""
        service.sources = mock_sources

        requirement = ToolRequirement(
            name="python",
            version_constraint=">=3.10",
        )

        result = await service.discover_and_select(requirement)

        assert result.requirement.name == "python"
        assert len(result.versions) == 2
        assert result.selected is not None

    @pytest.mark.asyncio
    async def test_discover_and_select_no_match(
        self, service: VersionDiscoveryService, mock_sources: list[MockSource]
    ) -> None:
        """Test discover and select when no versions match constraint."""
        service.sources = mock_sources

        requirement = ToolRequirement(
            name="python",
            version_constraint=">=4.0",  # No versions match
        )

        result = await service.discover_and_select(requirement)

        assert result.selected is None
        assert len(result.versions) == 2  # Versions still discovered

    @pytest.mark.asyncio
    async def test_process_metafile_object(
        self, service: VersionDiscoveryService, mock_sources: list[MockSource]
    ) -> None:
        """Test processing a complete metafile."""
        service.sources = mock_sources

        metafile = TemplateMetafile(
            template=TemplateMetadata(name="test-template"),
            tools={
                "python": ToolRequirement(
                    name="python",
                    version_constraint=">=3.10",
                ),
            },
        )

        report = await service.process_metafile_object(metafile)

        assert len(report.results) == 1
        assert "python" in report.results
        assert report.all_satisfied is True

    @pytest.mark.asyncio
    async def test_process_metafile_multiple_tools(self, service: VersionDiscoveryService) -> None:
        """Test processing metafile with multiple tools."""
        service.sources = [
            MockSource(
                VersionSource.SYSTEM_PATH,
                100,
                [
                    VersionInfo(
                        version="3.10.0",
                        source=VersionSource.SYSTEM_PATH,
                        is_installed=True,
                        priority=100,
                    ),
                ],
            ),
        ]

        metafile = TemplateMetafile(
            template=TemplateMetadata(name="test-template"),
            tools={
                "python": ToolRequirement(
                    name="python",
                    version_constraint=">=3.10",
                ),
                "cmake": ToolRequirement(
                    name="cmake",
                    version_constraint=">=3.20",
                    required=False,
                ),
            },
        )

        report = await service.process_metafile_object(metafile)

        assert len(report.results) == 2

    @pytest.mark.asyncio
    async def test_process_metafile_required_tool_missing(
        self, service: VersionDiscoveryService
    ) -> None:
        """Test that missing required tool causes failure."""
        service.sources = [
            MockSource(
                VersionSource.SYSTEM_PATH,
                100,
                [],  # No versions found
            ),
        ]

        metafile = TemplateMetafile(
            template=TemplateMetadata(name="test-template"),
            tools={
                "python": ToolRequirement(
                    name="python",
                    version_constraint=">=3.10",
                    required=True,
                ),
            },
        )

        report = await service.process_metafile_object(metafile)

        assert report.all_satisfied is False
        assert "python" in report.unsatisfied_requirements

    @pytest.mark.asyncio
    async def test_process_metafile_optional_tool_missing(
        self, service: VersionDiscoveryService
    ) -> None:
        """Test that missing optional tool does not cause failure."""
        service.sources = [
            MockSource(
                VersionSource.SYSTEM_PATH,
                100,
                [],  # No versions found
            ),
        ]

        metafile = TemplateMetafile(
            template=TemplateMetadata(name="test-template"),
            tools={
                "cmake": ToolRequirement(
                    name="cmake",
                    version_constraint=">=3.20",
                    required=False,  # Optional
                ),
            },
        )

        report = await service.process_metafile_object(metafile)

        assert report.all_satisfied is True  # Still succeeds

    @pytest.mark.asyncio
    async def test_get_available_sources(self, service: VersionDiscoveryService) -> None:
        """Test getting available sources."""
        service.sources = [
            MockSource(VersionSource.SYSTEM_PATH, 100, [], available=True),
            MockSource(VersionSource.SPACK_INSTALLED, 90, [], available=False),
            MockSource(VersionSource.SPACK_BUILDCACHE, 70, [], available=True),
        ]

        available = await service.get_available_sources()

        assert len(available) == 2
        assert any(s.source_type == VersionSource.SYSTEM_PATH for s in available)
        assert any(s.source_type == VersionSource.SPACK_BUILDCACHE for s in available)


class TestVersionDiscoveryServiceIntegration:
    """Integration tests for VersionDiscoveryService."""

    @pytest.fixture
    def service(self) -> VersionDiscoveryService:
        """Create a service with default sources."""
        return VersionDiscoveryService()

    @pytest.mark.asyncio
    async def test_default_sources_registered(self, service: VersionDiscoveryService) -> None:
        """Test that default sources are registered."""
        # Service should have all twelve source types by default:
        # - 1 system source (SYSTEM_PATH)
        # - 4 installed sources (MISE, PYENV, MAMBA, VCPKG)
        # - 4 remote sources (MISE_REMOTE, PYENV_REMOTE, MAMBA_REMOTE, VCPKG_REMOTE)
        # - 3 spack sources (SPACK_INSTALLED, SPACK_BUILDCACHE, SPACK_REPOSITORY)
        source_types = {s.source_type for s in service.sources}

        # System source
        assert VersionSource.SYSTEM_PATH in source_types

        # Installed sources
        assert VersionSource.MISE in source_types
        assert VersionSource.PYENV in source_types
        assert VersionSource.MAMBA in source_types
        assert VersionSource.VCPKG in source_types

        # Remote sources
        assert VersionSource.MISE_REMOTE in source_types
        assert VersionSource.PYENV_REMOTE in source_types
        assert VersionSource.MAMBA_REMOTE in source_types
        assert VersionSource.VCPKG_REMOTE in source_types

        # Spack sources
        assert VersionSource.SPACK_INSTALLED in source_types
        assert VersionSource.SPACK_BUILDCACHE in source_types
        assert VersionSource.SPACK_REPOSITORY in source_types

        # Verify total count
        assert len(service.sources) == 12

    @pytest.mark.asyncio
    async def test_process_metafile_from_file(
        self, service: VersionDiscoveryService, sample_metafile: Path
    ) -> None:
        """Test processing metafile from file path."""
        # Mock all sources to return empty lists (we're testing the flow)
        for source in service.sources:
            source.discover = AsyncMock(return_value=[])

        report = await service.process_metafile(sample_metafile)

        assert report.metafile_path == sample_metafile


class TestVersionDeduplication:
    """Tests for version deduplication in VersionDiscoveryService."""

    @pytest.fixture
    def service(self) -> VersionDiscoveryService:
        """Create a VersionDiscoveryService instance with mock sources."""
        return VersionDiscoveryService(sources=[])

    @pytest.mark.asyncio
    async def test_deduplicate_same_version_same_source(
        self, service: VersionDiscoveryService
    ) -> None:
        """Test that duplicate versions from the same source are deduplicated."""
        # Two sources returning the same version from the same source type
        service.sources = [
            MockSource(
                VersionSource.SPACK_INSTALLED,
                90,
                [
                    VersionInfo(
                        version="3.14.2",
                        source=VersionSource.SPACK_INSTALLED,
                        is_installed=True,
                        priority=90,
                    ),
                ],
            ),
            MockSource(
                VersionSource.SPACK_INSTALLED,
                90,
                [
                    VersionInfo(
                        version="3.14.2",
                        source=VersionSource.SPACK_INSTALLED,
                        is_installed=True,
                        priority=90,
                    ),
                ],
            ),
        ]
        requirement = ToolRequirement(name="cmake")

        versions = await service.discover_versions(requirement)

        # Should only have one entry for 3.14.2 from spack_installed
        spack_installed_versions = [
            v
            for v in versions
            if v.version == "3.14.2" and v.source == VersionSource.SPACK_INSTALLED
        ]
        assert len(spack_installed_versions) == 1

    @pytest.mark.asyncio
    async def test_deduplicate_prefers_version_with_path(
        self, service: VersionDiscoveryService
    ) -> None:
        """Test that when deduplicating, version with path is preferred."""
        service.sources = [
            MockSource(
                VersionSource.SPACK_INSTALLED,
                90,
                [
                    VersionInfo(
                        version="3.14.2",
                        source=VersionSource.SPACK_INSTALLED,
                        is_installed=True,
                        priority=90,
                        path=None,  # No path
                    ),
                ],
            ),
            MockSource(
                VersionSource.SPACK_INSTALLED,
                90,
                [
                    VersionInfo(
                        version="3.14.2",
                        source=VersionSource.SPACK_INSTALLED,
                        is_installed=True,
                        priority=90,
                        path=Path("/opt/spack/cmake/3.14.2/bin/cmake"),  # Has path
                    ),
                ],
            ),
        ]
        requirement = ToolRequirement(name="cmake")

        versions = await service.discover_versions(requirement)

        # Should have the version with the path
        cmake_versions = [
            v
            for v in versions
            if v.version == "3.14.2" and v.source == VersionSource.SPACK_INSTALLED
        ]
        assert len(cmake_versions) == 1
        assert cmake_versions[0].path == Path("/opt/spack/cmake/3.14.2/bin/cmake")

    @pytest.mark.asyncio
    async def test_deduplicate_keeps_different_sources(
        self, service: VersionDiscoveryService
    ) -> None:
        """Test that same version from different sources is kept."""
        service.sources = [
            MockSource(
                VersionSource.SYSTEM_PATH,
                100,
                [
                    VersionInfo(
                        version="3.14.2",
                        source=VersionSource.SYSTEM_PATH,
                        is_installed=True,
                        priority=100,
                        path=Path("/usr/bin/cmake"),
                    ),
                ],
            ),
            MockSource(
                VersionSource.SPACK_INSTALLED,
                90,
                [
                    VersionInfo(
                        version="3.14.2",
                        source=VersionSource.SPACK_INSTALLED,
                        is_installed=True,
                        priority=90,
                        path=Path("/opt/spack/cmake/3.14.2/bin/cmake"),
                    ),
                ],
            ),
        ]
        requirement = ToolRequirement(name="cmake")

        versions = await service.discover_versions(requirement)

        # Should have both versions (different sources)
        assert len(versions) == 2
        sources = {v.source for v in versions}
        assert VersionSource.SYSTEM_PATH in sources
        assert VersionSource.SPACK_INSTALLED in sources

    @pytest.mark.asyncio
    async def test_deduplicate_keeps_different_versions(
        self, service: VersionDiscoveryService
    ) -> None:
        """Test that different versions from the same source are kept."""
        service.sources = [
            MockSource(
                VersionSource.SPACK_INSTALLED,
                90,
                [
                    VersionInfo(
                        version="3.14.2",
                        source=VersionSource.SPACK_INSTALLED,
                        is_installed=True,
                        priority=90,
                    ),
                    VersionInfo(
                        version="3.20.0",
                        source=VersionSource.SPACK_INSTALLED,
                        is_installed=True,
                        priority=90,
                    ),
                ],
            ),
        ]
        requirement = ToolRequirement(name="cmake")

        versions = await service.discover_versions(requirement)

        # Should have both versions
        assert len(versions) == 2
        version_strings = {v.version for v in versions}
        assert "3.14.2" in version_strings
        assert "3.20.0" in version_strings

    @pytest.mark.asyncio
    async def test_deduplicate_multiple_duplicates(self, service: VersionDiscoveryService) -> None:
        """Test deduplication with multiple duplicate versions."""
        service.sources = [
            MockSource(
                VersionSource.SPACK_INSTALLED,
                90,
                [
                    VersionInfo(
                        version="3.14.2",
                        source=VersionSource.SPACK_INSTALLED,
                        is_installed=True,
                        priority=90,
                    ),
                    VersionInfo(
                        version="3.14.2",
                        source=VersionSource.SPACK_INSTALLED,
                        is_installed=True,
                        priority=90,
                    ),
                    VersionInfo(
                        version="3.14.2",
                        source=VersionSource.SPACK_INSTALLED,
                        is_installed=True,
                        priority=90,
                    ),
                ],
            ),
        ]
        requirement = ToolRequirement(name="cmake")

        versions = await service.discover_versions(requirement)

        # Should only have one entry
        assert len(versions) == 1
        assert versions[0].version == "3.14.2"
