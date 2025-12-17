"""Tests for the version sources module."""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from spack_version_discovery.models import ToolRequirement, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase
from spack_version_discovery.sources.spack_buildcache import SpackBuildcacheSource
from spack_version_discovery.sources.spack_installed import SpackInstalledSource
from spack_version_discovery.sources.spack_repository import SpackRepositorySource
from spack_version_discovery.sources.system_path import SystemPathSource


class TestVersionSourceBase:
    """Tests for VersionSourceBase abstract class."""

    def test_cannot_instantiate_directly(self) -> None:
        """Test that VersionSourceBase cannot be instantiated directly."""
        with pytest.raises(TypeError):
            VersionSourceBase()  # type: ignore


class TestSystemPathSource:
    """Tests for SystemPathSource class."""

    @pytest.fixture
    def source(self) -> SystemPathSource:
        """Create a SystemPathSource instance."""
        return SystemPathSource()

    def test_source_type(self, source: SystemPathSource) -> None:
        """Test source type is SYSTEM_PATH."""
        assert source.source_type == VersionSource.SYSTEM_PATH

    def test_priority(self, source: SystemPathSource) -> None:
        """Test default priority is highest (100)."""
        assert source.priority == 100

    @pytest.mark.asyncio
    async def test_is_available(self, source: SystemPathSource) -> None:
        """Test is_available returns True (PATH always available)."""
        assert await source.is_available() is True

    @pytest.mark.asyncio
    async def test_discover_python(self, source: SystemPathSource) -> None:
        """Test discovering Python version from PATH."""
        requirement = ToolRequirement(name="python", version_constraint=">=3.10")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/python3"
            with patch("asyncio.create_subprocess_exec") as mock_exec:
                mock_process = AsyncMock()
                mock_process.communicate.return_value = (b"Python 3.10.0\n", b"")
                mock_process.returncode = 0
                mock_exec.return_value = mock_process

                versions = await source.discover(requirement)

                assert len(versions) >= 1
                assert any(v.version == "3.10.0" for v in versions)
                assert all(v.source == VersionSource.SYSTEM_PATH for v in versions)

    @pytest.mark.asyncio
    async def test_discover_not_found(self, source: SystemPathSource) -> None:
        """Test discovering tool not in PATH."""
        requirement = ToolRequirement(name="nonexistent-tool")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = None

            versions = await source.discover(requirement)

            assert versions == []

    @pytest.mark.asyncio
    async def test_discover_cmake(self, source: SystemPathSource) -> None:
        """Test discovering CMake version."""
        requirement = ToolRequirement(name="cmake", version_constraint=">=3.20")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/cmake"
            with patch("asyncio.create_subprocess_exec") as mock_exec:
                mock_process = AsyncMock()
                mock_process.communicate.return_value = (
                    b"cmake version 3.25.1\n\nCMake suite maintained...",
                    b"",
                )
                mock_process.returncode = 0
                mock_exec.return_value = mock_process

                versions = await source.discover(requirement)

                assert len(versions) >= 1
                assert any(v.version == "3.25.1" for v in versions)

    @pytest.mark.asyncio
    async def test_discover_gcc(self, source: SystemPathSource) -> None:
        """Test discovering GCC version."""
        requirement = ToolRequirement(name="gcc", version_constraint=">=12.0")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/gcc"
            with patch("asyncio.create_subprocess_exec") as mock_exec:
                mock_process = AsyncMock()
                mock_process.communicate.return_value = (
                    b"gcc (Ubuntu 12.3.0-1ubuntu1~22.04) 12.3.0\n",
                    b"",
                )
                mock_process.returncode = 0
                mock_exec.return_value = mock_process

                versions = await source.discover(requirement)

                assert len(versions) >= 1
                assert any(v.version == "12.3.0" for v in versions)


class TestSpackInstalledSource:
    """Tests for SpackInstalledSource class."""

    @pytest.fixture
    def source(self) -> SpackInstalledSource:
        """Create a SpackInstalledSource instance."""
        return SpackInstalledSource()

    def test_source_type(self, source: SpackInstalledSource) -> None:
        """Test source type is SPACK_INSTALLED."""
        assert source.source_type == VersionSource.SPACK_INSTALLED

    def test_priority(self, source: SpackInstalledSource) -> None:
        """Test default priority (90 - second highest)."""
        assert source.priority == 90

    @pytest.mark.asyncio
    async def test_is_available_with_spack(
        self, source: SpackInstalledSource
    ) -> None:
        """Test is_available returns True when spack is available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/spack"
            assert await source.is_available() is True

    @pytest.mark.asyncio
    async def test_is_available_without_spack(
        self, source: SpackInstalledSource
    ) -> None:
        """Test is_available returns False when spack is not available."""
        with patch(
            "spack_version_discovery.sources.spack_installed.find_spack_command"
        ) as mock_find:
            mock_find.return_value = None
            # Create a new source to pick up the mocked function
            new_source = SpackInstalledSource()
            assert await new_source.is_available() is False

    @pytest.mark.asyncio
    async def test_discover_installed_packages(
        self, source: SpackInstalledSource
    ) -> None:
        """Test discovering installed spack packages."""
        requirement = ToolRequirement(name="python", version_constraint=">=3.10")
        spack_json_output = """[
            {
                "name": "python",
                "version": "3.10.8",
                "arch": {"platform": "linux", "platform_os": "ubuntu22.04"},
                "compiler": {"name": "gcc", "version": "12.0.0"},
                "prefix": "/opt/spack/linux-ubuntu22.04-x86_64/gcc-12.0.0/python-3.10.8"
            },
            {
                "name": "python",
                "version": "3.11.0",
                "arch": {"platform": "linux", "platform_os": "ubuntu22.04"},
                "compiler": {"name": "gcc", "version": "12.0.0"},
                "prefix": "/opt/spack/linux-ubuntu22.04-x86_64/gcc-12.0.0/python-3.11.0"
            }
        ]"""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/spack"
            with patch("asyncio.create_subprocess_exec") as mock_exec:
                # Track call count to return different responses
                call_count = [0]

                def create_mock_process(*args, **kwargs):
                    call_count[0] += 1
                    mock_process = AsyncMock()
                    mock_process.returncode = 0

                    # First call is spack find --json
                    if call_count[0] == 1:
                        mock_process.communicate.return_value = (
                            spack_json_output.encode(),
                            b"",
                        )
                    # Subsequent calls are spack location -i
                    else:
                        # Return appropriate prefix based on call
                        if call_count[0] == 2:
                            prefix = "/opt/spack/linux-ubuntu22.04-x86_64/gcc-12.0.0/python-3.10.8"
                        else:
                            prefix = "/opt/spack/linux-ubuntu22.04-x86_64/gcc-12.0.0/python-3.11.0"
                        mock_process.communicate.return_value = (
                            prefix.encode(),
                            b"",
                        )
                    return mock_process

                mock_exec.side_effect = create_mock_process

                versions = await source.discover(requirement)

                assert len(versions) == 2
                assert any(v.version == "3.10.8" for v in versions)
                assert any(v.version == "3.11.0" for v in versions)
                assert all(v.is_installed is True for v in versions)
                assert all(
                    v.source == VersionSource.SPACK_INSTALLED for v in versions
                )
                # Check that paths point to executables, not just prefixes
                for v in versions:
                    assert v.path is not None
                    assert "python" in str(v.path)

    @pytest.mark.asyncio
    async def test_discover_no_installed_packages(
        self, source: SpackInstalledSource
    ) -> None:
        """Test discovering when no packages are installed."""
        requirement = ToolRequirement(name="python")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/spack"
            with patch("asyncio.create_subprocess_exec") as mock_exec:
                mock_process = AsyncMock()
                mock_process.communicate.return_value = (b"[]", b"")
                mock_process.returncode = 0
                mock_exec.return_value = mock_process

                versions = await source.discover(requirement)

                assert versions == []


class TestSpackBuildcacheSource:
    """Tests for SpackBuildcacheSource class."""

    @pytest.fixture
    def source(self) -> SpackBuildcacheSource:
        """Create a SpackBuildcacheSource instance."""
        return SpackBuildcacheSource()

    def test_source_type(self, source: SpackBuildcacheSource) -> None:
        """Test source type is SPACK_BUILDCACHE."""
        assert source.source_type == VersionSource.SPACK_BUILDCACHE

    def test_priority(self, source: SpackBuildcacheSource) -> None:
        """Test default priority (70)."""
        assert source.priority == 70

    @pytest.mark.asyncio
    async def test_is_available_with_spack(
        self, source: SpackBuildcacheSource
    ) -> None:
        """Test is_available returns True when spack is available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/spack"
            assert await source.is_available() is True

    @pytest.mark.asyncio
    async def test_discover_buildcache_packages(
        self, source: SpackBuildcacheSource
    ) -> None:
        """Test discovering packages from buildcache."""
        requirement = ToolRequirement(name="python", version_constraint=">=3.10")
        buildcache_output = """[
            {
                "name": "python",
                "version": "3.10.8",
                "hash": "abc123"
            },
            {
                "name": "python",
                "version": "3.11.0",
                "hash": "def456"
            }
        ]"""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/spack"
            with patch("asyncio.create_subprocess_exec") as mock_exec:
                mock_process = AsyncMock()
                mock_process.communicate.return_value = (
                    buildcache_output.encode(),
                    b"",
                )
                mock_process.returncode = 0
                mock_exec.return_value = mock_process

                versions = await source.discover(requirement)

                assert len(versions) == 2
                assert all(v.is_installed is False for v in versions)
                assert all(
                    v.source == VersionSource.SPACK_BUILDCACHE for v in versions
                )


class TestSpackRepositorySource:
    """Tests for SpackRepositorySource class."""

    @pytest.fixture
    def source(self) -> SpackRepositorySource:
        """Create a SpackRepositorySource instance."""
        return SpackRepositorySource()

    def test_source_type(self, source: SpackRepositorySource) -> None:
        """Test source type is SPACK_REPOSITORY."""
        assert source.source_type == VersionSource.SPACK_REPOSITORY

    def test_priority(self, source: SpackRepositorySource) -> None:
        """Test default priority (50 - lowest)."""
        assert source.priority == 50

    @pytest.mark.asyncio
    async def test_is_available_with_spack(
        self, source: SpackRepositorySource
    ) -> None:
        """Test is_available returns True when spack is available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/spack"
            assert await source.is_available() is True

    @pytest.mark.asyncio
    async def test_discover_repository_versions(
        self, source: SpackRepositorySource
    ) -> None:
        """Test discovering versions from spack repository."""
        requirement = ToolRequirement(name="python", version_constraint=">=3.10")
        versions_output = """Safe versions (already checksummed):
  3.12.0    https://www.python.org/ftp/python/3.12.0/Python-3.12.0.tgz
  3.11.0    https://www.python.org/ftp/python/3.11.0/Python-3.11.0.tgz
  3.10.8    https://www.python.org/ftp/python/3.10.8/Python-3.10.8.tgz
"""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/spack"
            with patch("asyncio.create_subprocess_exec") as mock_exec:
                mock_process = AsyncMock()
                mock_process.communicate.return_value = (
                    versions_output.encode(),
                    b"",
                )
                mock_process.returncode = 0
                mock_exec.return_value = mock_process

                versions = await source.discover(requirement)

                assert len(versions) >= 3
                assert any(v.version == "3.12.0" for v in versions)
                assert any(v.version == "3.11.0" for v in versions)
                assert any(v.version == "3.10.8" for v in versions)
                assert all(v.is_installed is False for v in versions)
                assert all(
                    v.source == VersionSource.SPACK_REPOSITORY for v in versions
                )
