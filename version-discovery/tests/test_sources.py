"""Tests for the version sources module."""

from unittest.mock import patch

import pytest
from spack_version_discovery.models import ToolRequirement, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase
from spack_version_discovery.sources.brew import BrewSource
from spack_version_discovery.sources.mamba import MambaSource
from spack_version_discovery.sources.mise import MiseSource
from spack_version_discovery.sources.pyenv import PyenvSource
from spack_version_discovery.sources.spack_buildcache import SpackBuildcacheSource
from spack_version_discovery.sources.spack_installed import SpackInstalledSource
from spack_version_discovery.sources.spack_repository import SpackRepositorySource
from spack_version_discovery.sources.system_path import SystemPathSource
from spack_version_discovery.sync_subprocess import CommandResult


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

    def test_is_available(self, source: SystemPathSource) -> None:
        """Test is_available returns True (PATH always available)."""
        assert source.is_available() is True

    def test_discover_python(self, source: SystemPathSource) -> None:
        """Test discovering Python version from PATH."""
        requirement = ToolRequirement(name="python", version_constraint=">=3.10")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/python3"
            with patch("spack_version_discovery.sources.system_path.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout="Python 3.10.0\n",
                    stderr="",
                )

                versions = source.discover(requirement)

                assert len(versions) >= 1
                assert any(v.version == "3.10.0" for v in versions)
                assert all(v.source == VersionSource.SYSTEM_PATH for v in versions)

    def test_discover_not_found(self, source: SystemPathSource) -> None:
        """Test discovering tool not in PATH."""
        requirement = ToolRequirement(name="nonexistent-tool")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = None

            versions = source.discover(requirement)

            assert versions == []

    def test_discover_cmake(self, source: SystemPathSource) -> None:
        """Test discovering CMake version."""
        requirement = ToolRequirement(name="cmake", version_constraint=">=3.20")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/cmake"
            with patch("spack_version_discovery.sources.system_path.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout="cmake version 3.25.1\n\nCMake suite maintained...",
                    stderr="",
                )

                versions = source.discover(requirement)

                assert len(versions) >= 1
                assert any(v.version == "3.25.1" for v in versions)

    def test_discover_gcc(self, source: SystemPathSource) -> None:
        """Test discovering GCC version."""
        requirement = ToolRequirement(name="gcc", version_constraint=">=12.0")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/gcc"
            with patch("spack_version_discovery.sources.system_path.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout="gcc (Ubuntu 12.3.0-1ubuntu1~22.04) 12.3.0\n",
                    stderr="",
                )

                versions = source.discover(requirement)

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

    def test_is_available_with_spack(self, source: SpackInstalledSource) -> None:
        """Test is_available returns True when spack is available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/spack"
            assert source.is_available() is True

    def test_is_available_without_spack(self, source: SpackInstalledSource) -> None:
        """Test is_available returns False when spack is not available."""
        with patch(
            "spack_version_discovery.sources.spack_installed.find_spack_command"
        ) as mock_find:
            mock_find.return_value = None
            # Create a new source to pick up the mocked function
            new_source = SpackInstalledSource()
            assert new_source.is_available() is False

    def test_discover_installed_packages(self, source: SpackInstalledSource) -> None:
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
            with patch("spack_version_discovery.sources.spack_installed.run_command") as mock_run:
                # Track call count to return different responses
                call_count = [0]

                def create_mock_result(*args, **kwargs):
                    call_count[0] += 1

                    # First call is spack find --json
                    if call_count[0] == 1:
                        return CommandResult(
                            returncode=0,
                            stdout=spack_json_output,
                            stderr="",
                        )
                    # Subsequent calls are spack location -i
                    else:
                        # Return appropriate prefix based on call
                        if call_count[0] == 2:
                            prefix = "/opt/spack/linux-ubuntu22.04-x86_64/gcc-12.0.0/python-3.10.8"
                        else:
                            prefix = "/opt/spack/linux-ubuntu22.04-x86_64/gcc-12.0.0/python-3.11.0"
                        return CommandResult(
                            returncode=0,
                            stdout=prefix,
                            stderr="",
                        )

                mock_run.side_effect = create_mock_result

                versions = source.discover(requirement)

                assert len(versions) == 2
                assert any(v.version == "3.10.8" for v in versions)
                assert any(v.version == "3.11.0" for v in versions)
                assert all(v.is_installed is True for v in versions)
                assert all(v.source == VersionSource.SPACK_INSTALLED for v in versions)
                # Check that paths point to executables, not just prefixes
                for v in versions:
                    assert v.path is not None
                    assert "python" in str(v.path)

    def test_discover_no_installed_packages(self, source: SpackInstalledSource) -> None:
        """Test discovering when no packages are installed."""
        requirement = ToolRequirement(name="python")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/spack"
            with patch("spack_version_discovery.sources.spack_installed.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout="[]",
                    stderr="",
                )

                versions = source.discover(requirement)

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

    def test_is_available_with_spack(self, source: SpackBuildcacheSource) -> None:
        """Test is_available returns True when spack is available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/spack"
            assert source.is_available() is True

    def test_discover_buildcache_packages(self, source: SpackBuildcacheSource) -> None:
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
            with patch("spack_version_discovery.sources.spack_buildcache.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout=buildcache_output,
                    stderr="",
                )

                versions = source.discover(requirement)

                assert len(versions) == 2
                assert all(v.is_installed is False for v in versions)
                assert all(v.source == VersionSource.SPACK_BUILDCACHE for v in versions)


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

    def test_is_available_with_spack(self, source: SpackRepositorySource) -> None:
        """Test is_available returns True when spack is available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/spack"
            assert source.is_available() is True

    def test_discover_repository_versions(self, source: SpackRepositorySource) -> None:
        """Test discovering versions from spack repository."""
        requirement = ToolRequirement(name="python", version_constraint=">=3.10")
        versions_output = """Safe versions (already checksummed):
  3.12.0    https://www.python.org/ftp/python/3.12.0/Python-3.12.0.tgz
  3.11.0    https://www.python.org/ftp/python/3.11.0/Python-3.11.0.tgz
  3.10.8    https://www.python.org/ftp/python/3.10.8/Python-3.10.8.tgz
"""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/spack"
            with patch("spack_version_discovery.sources.spack_repository.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout=versions_output,
                    stderr="",
                )

                versions = source.discover(requirement)

                assert len(versions) >= 3
                assert any(v.version == "3.12.0" for v in versions)
                assert any(v.version == "3.11.0" for v in versions)
                assert any(v.version == "3.10.8" for v in versions)
                assert all(v.is_installed is False for v in versions)
                assert all(v.source == VersionSource.SPACK_REPOSITORY for v in versions)


class TestMiseSource:
    """Tests for MiseSource class."""

    @pytest.fixture
    def source(self) -> MiseSource:
        """Create a MiseSource instance."""
        return MiseSource()

    def test_source_type(self, source: MiseSource) -> None:
        """Test source type is MISE."""
        assert source.source_type == VersionSource.MISE

    def test_priority(self, source: MiseSource) -> None:
        """Test default priority (85)."""
        assert source.priority == 85

    def test_is_available_with_mise(self, source: MiseSource) -> None:
        """Test is_available returns True when mise is available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/mise"
            assert source.is_available() is True

    def test_is_available_without_mise(self, source: MiseSource) -> None:
        """Test is_available returns False when mise is not available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = None
            with patch("pathlib.Path.exists") as mock_exists:
                mock_exists.return_value = False
                assert source.is_available() is False

    def test_discover_installed_versions(self, source: MiseSource) -> None:
        """Test discovering installed versions from mise."""
        requirement = ToolRequirement(name="python", version_constraint=">=3.10")
        mise_json_output = """{
            "python": [
                {
                    "version": "3.10.8",
                    "install_path": "/home/user/.mise/installs/python/3.10.8",
                    "source": {"type": "mise.toml", "path": "/home/user/mise.toml"}
                },
                {
                    "version": "3.11.0",
                    "install_path": "/home/user/.mise/installs/python/3.11.0",
                    "source": {"type": "mise.toml", "path": "/home/user/mise.toml"}
                }
            ]
        }"""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/mise"
            with patch("spack_version_discovery.sources.mise.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout=mise_json_output,
                    stderr="",
                )

                versions = source.discover(requirement)

                assert len(versions) == 2
                assert any(v.version == "3.10.8" for v in versions)
                assert any(v.version == "3.11.0" for v in versions)
                assert all(v.is_installed is True for v in versions)
                assert all(v.source == VersionSource.MISE for v in versions)

    def test_discover_no_versions(self, source: MiseSource) -> None:
        """Test discovering when no versions are installed."""
        requirement = ToolRequirement(name="python")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/mise"
            with patch("spack_version_discovery.sources.mise.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout="{}",
                    stderr="",
                )

                versions = source.discover(requirement)

                assert versions == []


class TestPyenvSource:
    """Tests for PyenvSource class."""

    @pytest.fixture
    def source(self) -> PyenvSource:
        """Create a PyenvSource instance."""
        return PyenvSource()

    def test_source_type(self, source: PyenvSource) -> None:
        """Test source type is PYENV."""
        assert source.source_type == VersionSource.PYENV

    def test_priority(self, source: PyenvSource) -> None:
        """Test default priority (85)."""
        assert source.priority == 85

    def test_is_available_with_pyenv(self, source: PyenvSource) -> None:
        """Test is_available returns True when pyenv is available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/home/user/.pyenv/bin/pyenv"
            assert source.is_available() is True

    def test_is_available_without_pyenv(self, source: PyenvSource) -> None:
        """Test is_available returns False when pyenv is not available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = None
            with patch("pathlib.Path.exists") as mock_exists:
                mock_exists.return_value = False
                assert source.is_available() is False

    def test_discover_installed_versions(self, source: PyenvSource) -> None:
        """Test discovering installed Python versions from pyenv."""
        requirement = ToolRequirement(name="python", version_constraint=">=3.10")
        pyenv_output = """3.10.8
3.11.0
3.12.0
"""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/home/user/.pyenv/bin/pyenv"
            with patch("spack_version_discovery.sources.pyenv.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout=pyenv_output,
                    stderr="",
                )

                versions = source.discover(requirement)

                assert len(versions) == 3
                assert any(v.version == "3.10.8" for v in versions)
                assert any(v.version == "3.11.0" for v in versions)
                assert any(v.version == "3.12.0" for v in versions)
                assert all(v.is_installed is True for v in versions)
                assert all(v.source == VersionSource.PYENV for v in versions)

    def test_discover_skips_non_python_tools(self, source: PyenvSource) -> None:
        """Test that pyenv source only works for Python."""
        requirement = ToolRequirement(name="cmake")

        versions = source.discover(requirement)

        assert versions == []

    def test_discover_skips_non_cpython_versions(self, source: PyenvSource) -> None:
        """Test that pyenv source skips non-CPython versions."""
        requirement = ToolRequirement(name="python")
        pyenv_output = """3.10.8
pypy3.9-7.3.9
anaconda3-2023.03
3.11.0
"""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/home/user/.pyenv/bin/pyenv"
            with patch("spack_version_discovery.sources.pyenv.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout=pyenv_output,
                    stderr="",
                )

                versions = source.discover(requirement)

                # Should only include CPython versions
                assert len(versions) == 2
                assert any(v.version == "3.10.8" for v in versions)
                assert any(v.version == "3.11.0" for v in versions)


class TestMambaSource:
    """Tests for MambaSource class."""

    @pytest.fixture
    def source(self) -> MambaSource:
        """Create a MambaSource instance."""
        return MambaSource()

    def test_source_type(self, source: MambaSource) -> None:
        """Test source type is MAMBA."""
        assert source.source_type == VersionSource.MAMBA

    def test_priority(self, source: MambaSource) -> None:
        """Test default priority (85)."""
        assert source.priority == 85

    def test_is_available_with_mamba(self, source: MambaSource) -> None:
        """Test is_available returns True when mamba is available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/home/user/miniforge3/bin/mamba"
            assert source.is_available() is True

    def test_is_available_with_conda(self, source: MambaSource) -> None:
        """Test is_available returns True when conda is available."""
        with patch("shutil.which") as mock_which:
            # mamba not found, but conda is
            mock_which.side_effect = lambda cmd: (
                "/home/user/miniconda3/bin/conda" if cmd == "conda" else None
            )
            assert source.is_available() is True

    def test_is_available_without_mamba_or_conda(self, source: MambaSource) -> None:
        """Test is_available returns False when neither mamba nor conda is available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = None
            with patch("pathlib.Path.exists") as mock_exists:
                mock_exists.return_value = False
                assert source.is_available() is False

    def test_discover_installed_packages(self, source: MambaSource) -> None:
        """Test discovering installed packages from mamba/conda environments."""
        requirement = ToolRequirement(name="python", version_constraint=">=3.10")
        env_list_output = '{"envs": ["/home/user/miniforge3", "/home/user/miniforge3/envs/myenv"]}'
        package_list_output = """[
            {"name": "python", "version": "3.11.0", "channel": "conda-forge"}
        ]"""

        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/home/user/miniforge3/bin/mamba"
            with patch("spack_version_discovery.sources.mamba.run_command") as mock_run:
                call_count = [0]

                def create_mock_result(*args, **kwargs):
                    call_count[0] += 1

                    # First call is env list
                    if call_count[0] == 1:
                        return CommandResult(
                            returncode=0,
                            stdout=env_list_output,
                            stderr="",
                        )
                    # Subsequent calls are package list for each env
                    else:
                        return CommandResult(
                            returncode=0,
                            stdout=package_list_output,
                            stderr="",
                        )

                mock_run.side_effect = create_mock_result

                versions = source.discover(requirement)

                # Should find at least one version (deduplicated)
                assert len(versions) >= 1
                assert any(v.version == "3.11.0" for v in versions)
                assert all(v.is_installed is True for v in versions)
                assert all(v.source == VersionSource.MAMBA for v in versions)

    def test_discover_no_environments(self, source: MambaSource) -> None:
        """Test discovering when no environments exist."""
        requirement = ToolRequirement(name="python")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/home/user/miniforge3/bin/mamba"
            with patch("spack_version_discovery.sources.mamba.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout='{"envs": []}',
                    stderr="",
                )

                versions = source.discover(requirement)

                assert versions == []


class TestBrewSource:
    """Tests for BrewSource class."""

    @pytest.fixture
    def source(self) -> BrewSource:
        """Create a BrewSource instance."""
        return BrewSource()

    def test_source_type(self, source: BrewSource) -> None:
        """Test source type is BREW."""
        assert source.source_type == VersionSource.BREW

    def test_priority(self, source: BrewSource) -> None:
        """Test default priority (82)."""
        assert source.priority == 82

    def test_is_available_with_brew(self, source: BrewSource) -> None:
        """Test is_available returns True when brew is available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/opt/homebrew/bin/brew"
            assert source.is_available() is True

    def test_is_available_without_brew(self, source: BrewSource) -> None:
        """Test is_available returns False when brew is not available."""
        with patch("shutil.which") as mock_which:
            mock_which.return_value = None
            with patch("pathlib.Path.exists") as mock_exists:
                mock_exists.return_value = False
                assert source.is_available() is False

    def test_discover_installed_versions(self, source: BrewSource) -> None:
        """Test discovering installed versions from brew."""
        requirement = ToolRequirement(name="python", version_constraint=">=3.10")
        brew_output = "python@3.12 3.12.7\npython@3.11 3.11.11\nnode 22.12.0\n"
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/opt/homebrew/bin/brew"
            with patch("spack_version_discovery.sources.brew.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout=brew_output,
                    stderr="",
                )

                versions = source.discover(requirement)

                assert len(versions) >= 1
                assert any(v.version == "3.12.7" for v in versions)
                assert all(v.is_installed is True for v in versions)
                assert all(v.source == VersionSource.BREW for v in versions)

    def test_discover_no_versions(self, source: BrewSource) -> None:
        """Test discovering when no versions are installed."""
        requirement = ToolRequirement(name="python")

        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/opt/homebrew/bin/brew"
            with patch("spack_version_discovery.sources.brew.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout="",
                    stderr="",
                )

                versions = source.discover(requirement)

                assert versions == []

    def test_normalize_tool_name_extended_map(self, source: BrewSource) -> None:
        """Test formula map covers all tools across all templates."""
        # Core tools already present
        assert source._normalize_tool_name("python") == "python@3"
        assert source._normalize_tool_name("python3") == "python@3"
        assert source._normalize_tool_name("node") == "node"
        assert source._normalize_tool_name("ruby") == "ruby"
        assert source._normalize_tool_name("gcc") == "gcc"
        assert source._normalize_tool_name("llvm") == "llvm"
        assert source._normalize_tool_name("cmake") == "cmake"
        assert source._normalize_tool_name("ninja") == "ninja"
        assert source._normalize_tool_name("java") == "openjdk"
        assert source._normalize_tool_name("openjdk") == "openjdk"
        assert source._normalize_tool_name("protobuf") == "protobuf"
        assert source._normalize_tool_name("graphviz") == "graphviz"

        # New tools added for full template coverage
        assert source._normalize_tool_name("plantuml") == "plantuml"
        assert source._normalize_tool_name("texlive") == "texlive"
        assert source._normalize_tool_name("pdf2svg") == "pdf2svg"
        assert source._normalize_tool_name("rust") == "rust"
        assert source._normalize_tool_name("rustc") == "rust"
        assert source._normalize_tool_name("bison") == "bison"
        assert source._normalize_tool_name("flex") == "flex"
        assert source._normalize_tool_name("protoc") == "protobuf"

        # Unknown tools pass through unchanged
        assert source._normalize_tool_name("unknown-tool") == "unknown-tool"

    def test_brew_formula_map_is_shared(self) -> None:
        """Test that BrewSource and BrewRemoteSource use the same formula map."""
        from spack_version_discovery.sources.brew import (
            BREW_FORMULA_MAP,
            BrewRemoteSource,
        )

        brew_source = BrewSource()
        brew_remote = BrewRemoteSource()

        # Both should use the same shared map
        for tool_name in BREW_FORMULA_MAP:
            assert brew_source._normalize_tool_name(tool_name) == brew_remote._normalize_tool_name(
                tool_name
            ), f"Formula map mismatch for {tool_name}"

    def test_brew_executable_map_covers_key_tools(self) -> None:
        """Test that the executable map covers tools where exe != tool name."""
        from spack_version_discovery.sources.brew import BREW_EXECUTABLE_MAP

        # graphviz -> dot
        assert "dot" in BREW_EXECUTABLE_MAP["graphviz"]
        # protobuf -> protoc
        assert "protoc" in BREW_EXECUTABLE_MAP["protobuf"]
        # rust -> rustc
        assert "rustc" in BREW_EXECUTABLE_MAP["rust"]
        # texlive -> pdflatex
        assert "pdflatex" in BREW_EXECUTABLE_MAP["texlive"]
        # python -> python3
        assert "python3" in BREW_EXECUTABLE_MAP["python"]

    def test_discover_graphviz_installed(self, source: BrewSource) -> None:
        """Test discovering graphviz (a newly-mapped tool) from brew."""
        requirement = ToolRequirement(name="graphviz", version_constraint=">=2.0")
        brew_output = "graphviz 12.2.1\n"
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/opt/homebrew/bin/brew"
            with patch("spack_version_discovery.sources.brew.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout=brew_output,
                    stderr="",
                )

                versions = source.discover(requirement)

                assert len(versions) >= 1
                assert any(v.version == "12.2.1" for v in versions)
                assert all(v.source == VersionSource.BREW for v in versions)

    def test_discover_plantuml_installed(self, source: BrewSource) -> None:
        """Test discovering plantuml (a newly-mapped tool) from brew."""
        requirement = ToolRequirement(name="plantuml")
        brew_output = "plantuml 1.2025.1\n"
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/opt/homebrew/bin/brew"
            with patch("spack_version_discovery.sources.brew.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout=brew_output,
                    stderr="",
                )

                versions = source.discover(requirement)

                assert len(versions) >= 1
                assert any(v.version == "1.2025.1" for v in versions)

    def test_discover_rust_installed(self, source: BrewSource) -> None:
        """Test discovering rust (a newly-mapped tool) from brew."""
        requirement = ToolRequirement(name="rust")
        brew_output = "rust 1.85.0\n"
        with patch("shutil.which") as mock_which:
            mock_which.return_value = "/opt/homebrew/bin/brew"
            with patch("spack_version_discovery.sources.brew.run_command") as mock_run:
                mock_run.return_value = CommandResult(
                    returncode=0,
                    stdout=brew_output,
                    stderr="",
                )

                versions = source.discover(requirement)

                assert len(versions) >= 1
                assert any(v.version == "1.85.0" for v in versions)
