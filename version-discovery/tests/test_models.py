"""Tests for the models module."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from spack_version_discovery.models import (
    DiscoveryReport,
    DiscoveryResult,
    TemplateMetadata,
    TemplateMetafile,
    ToolRequirement,
    VersionInfo,
    VersionSource,
)


class TestVersionSource:
    """Tests for VersionSource enum."""

    def test_all_sources_defined(self) -> None:
        """Verify all expected sources are defined."""
        assert VersionSource.SYSTEM_PATH is not None
        assert VersionSource.SPACK_INSTALLED is not None
        assert VersionSource.SPACK_BUILDCACHE is not None
        assert VersionSource.SPACK_REPOSITORY is not None

    def test_source_values(self) -> None:
        """Verify source values are strings."""
        assert VersionSource.SYSTEM_PATH.value == "system_path"
        assert VersionSource.SPACK_INSTALLED.value == "spack_installed"
        assert VersionSource.SPACK_BUILDCACHE.value == "spack_buildcache"
        assert VersionSource.SPACK_REPOSITORY.value == "spack_repository"


class TestVersionInfo:
    """Tests for VersionInfo model."""

    def test_minimal_version_info(self) -> None:
        """Test creating VersionInfo with minimal required fields."""
        info = VersionInfo(
            version="3.10.0",
            source=VersionSource.SYSTEM_PATH,
        )
        assert info.version == "3.10.0"
        assert info.source == VersionSource.SYSTEM_PATH
        assert info.path is None
        assert info.spack_spec is None
        assert info.variants == {}
        assert info.is_installed is False  # Default is False
        assert info.priority == 0

    def test_full_version_info(self) -> None:
        """Test creating VersionInfo with all fields."""
        info = VersionInfo(
            version="3.10.0",
            source=VersionSource.SPACK_INSTALLED,
            path=Path("/opt/spack/python/3.10.0"),
            spack_spec="python@3.10.0%gcc@12.0",
            variants={"shared": True, "optimizations": True},
            is_installed=True,
            priority=10,
        )
        assert info.version == "3.10.0"
        assert info.source == VersionSource.SPACK_INSTALLED
        assert info.path == Path("/opt/spack/python/3.10.0")
        assert info.spack_spec == "python@3.10.0%gcc@12.0"
        assert info.variants == {"shared": True, "optimizations": True}
        assert info.is_installed is True
        assert info.priority == 10

    def test_version_info_from_buildcache(self) -> None:
        """Test VersionInfo for buildcache source (not installed)."""
        info = VersionInfo(
            version="3.11.0",
            source=VersionSource.SPACK_BUILDCACHE,
            is_installed=False,
        )
        assert info.is_installed is False

    def test_version_required(self) -> None:
        """Test that version is required."""
        with pytest.raises(ValidationError):
            VersionInfo(source=VersionSource.SYSTEM_PATH)  # type: ignore

    def test_source_required(self) -> None:
        """Test that source is required."""
        with pytest.raises(ValidationError):
            VersionInfo(version="3.10.0")  # type: ignore

    def test_version_cannot_be_empty(self) -> None:
        """Test that version cannot be empty."""
        with pytest.raises(ValidationError):
            VersionInfo(version="", source=VersionSource.SYSTEM_PATH)

    def test_version_info_comparison(self) -> None:
        """Test VersionInfo comparison operators."""
        v1 = VersionInfo(version="3.10.0", source=VersionSource.SYSTEM_PATH, priority=5)
        v2 = VersionInfo(version="3.11.0", source=VersionSource.SYSTEM_PATH, priority=5)
        v3 = VersionInfo(
            version="3.10.0", source=VersionSource.SYSTEM_PATH, priority=10
        )

        # Higher priority comes first
        assert v1 < v3
        # Same priority, compare by version string
        assert v1 < v2

    def test_version_info_equality(self) -> None:
        """Test VersionInfo equality."""
        v1 = VersionInfo(version="3.10.0", source=VersionSource.SYSTEM_PATH)
        v2 = VersionInfo(version="3.10.0", source=VersionSource.SYSTEM_PATH)
        v3 = VersionInfo(version="3.10.0", source=VersionSource.SPACK_INSTALLED)

        assert v1 == v2
        assert v1 != v3


class TestToolRequirement:
    """Tests for ToolRequirement model."""

    def test_minimal_tool_requirement(self) -> None:
        """Test creating ToolRequirement with minimal fields."""
        req = ToolRequirement(
            name="python",
            version_constraint=">=3.10",
        )
        assert req.name == "python"
        assert req.version_constraint == ">=3.10"
        assert req.required is True
        assert req.spack_package is None
        assert req.variants == {}
        assert req.prefer_installed is True
        assert req.prefer_buildcache is True

    def test_full_tool_requirement(self) -> None:
        """Test creating ToolRequirement with all fields."""
        req = ToolRequirement(
            name="cmake",
            version_constraint=">=3.20,<4.0",
            required=False,
            spack_package="cmake",
            variants={"ownlibs": True},
            prefer_installed=False,
            prefer_buildcache=False,
        )
        assert req.name == "cmake"
        assert req.version_constraint == ">=3.20,<4.0"
        assert req.required is False
        assert req.spack_package == "cmake"
        assert req.variants == {"ownlibs": True}
        assert req.prefer_installed is False
        assert req.prefer_buildcache is False

    def test_name_required(self) -> None:
        """Test that name is required."""
        with pytest.raises(ValidationError):
            ToolRequirement(version_constraint=">=3.10")  # type: ignore

    def test_version_constraint_has_default(self) -> None:
        """Test that version_constraint has empty string default."""
        req = ToolRequirement(name="python")
        assert req.version_constraint == ""

    def test_effective_spack_package(self) -> None:
        """Test effective_spack_package property."""
        req1 = ToolRequirement(name="python")
        assert req1.effective_spack_package == "python"

        req2 = ToolRequirement(name="python3", spack_package="python")
        assert req2.effective_spack_package == "python"

    def test_name_is_lowercased(self) -> None:
        """Test that tool name is lowercased."""
        req = ToolRequirement(name="Python")
        assert req.name == "python"


class TestTemplateMetadata:
    """Tests for TemplateMetadata model."""

    def test_minimal_metadata(self) -> None:
        """Test creating TemplateMetadata with minimal fields."""
        meta = TemplateMetadata(name="test-template")
        assert meta.name == "test-template"
        assert meta.version == "1.0.0"  # Default
        assert meta.description == ""  # Default

    def test_full_metadata(self) -> None:
        """Test creating TemplateMetadata with all fields."""
        meta = TemplateMetadata(
            name="test-template",
            version="2.0.0",
            description="A test template",
        )
        assert meta.name == "test-template"
        assert meta.version == "2.0.0"
        assert meta.description == "A test template"


class TestTemplateMetafile:
    """Tests for TemplateMetafile model."""

    def test_minimal_metafile(self) -> None:
        """Test creating TemplateMetafile with minimal fields."""
        metafile = TemplateMetafile(
            template=TemplateMetadata(name="test-template"),
            tools={},
        )
        assert metafile.template.name == "test-template"
        assert metafile.tools == {}

    def test_full_metafile(self) -> None:
        """Test creating TemplateMetafile with all fields."""
        python_req = ToolRequirement(
            name="python",
            version_constraint=">=3.10",
        )
        cmake_req = ToolRequirement(
            name="cmake",
            version_constraint=">=3.20",
            required=False,
        )
        metafile = TemplateMetafile(
            template=TemplateMetadata(
                name="test-template",
                version="1.0.0",
                description="A test template",
            ),
            tools={"python": python_req, "cmake": cmake_req},
        )
        assert metafile.template.name == "test-template"
        assert metafile.template.version == "1.0.0"
        assert metafile.template.description == "A test template"
        assert len(metafile.tools) == 2
        assert "python" in metafile.tools
        assert "cmake" in metafile.tools

    def test_template_required(self) -> None:
        """Test that template is required."""
        with pytest.raises(ValidationError):
            TemplateMetafile(tools={})  # type: ignore

    def test_from_dict(self) -> None:
        """Test creating TemplateMetafile from dictionary."""
        data = {
            "template": {
                "name": "dict-template",
                "version": "2.0.0",
            },
            "tools": {
                "python": {
                    "version": ">=3.11",
                    "required": True,
                },
            },
        }
        metafile = TemplateMetafile.from_dict(data)

        assert metafile.template.name == "dict-template"
        assert metafile.template.version == "2.0.0"
        assert "python" in metafile.tools
        assert metafile.tools["python"].version_constraint == ">=3.11"


class TestDiscoveryResult:
    """Tests for DiscoveryResult model."""

    def test_empty_discovery_result(self) -> None:
        """Test creating empty DiscoveryResult."""
        result = DiscoveryResult(
            requirement=ToolRequirement(
                name="python",
                version_constraint=">=3.10",
            ),
            versions=[],
        )
        assert result.requirement.name == "python"
        assert result.versions == []
        assert result.selected is None
        assert result.error is None
        assert result.has_versions is False

    def test_discovery_result_with_versions(self) -> None:
        """Test DiscoveryResult with discovered versions."""
        versions = [
            VersionInfo(version="3.10.0", source=VersionSource.SYSTEM_PATH),
            VersionInfo(version="3.11.0", source=VersionSource.SPACK_INSTALLED),
        ]
        result = DiscoveryResult(
            requirement=ToolRequirement(
                name="python",
                version_constraint=">=3.10",
            ),
            versions=versions,
            selected=versions[1],
        )
        assert len(result.versions) == 2
        assert result.selected == versions[1]
        assert result.has_versions is True
        assert result.is_satisfied is True

    def test_discovery_result_with_error(self) -> None:
        """Test DiscoveryResult with error."""
        result = DiscoveryResult(
            requirement=ToolRequirement(
                name="python",
                version_constraint=">=3.10",
            ),
            versions=[],
            error="Failed to discover versions",
        )
        assert result.error == "Failed to discover versions"

    def test_is_satisfied_required_tool(self) -> None:
        """Test is_satisfied for required tool."""
        req = ToolRequirement(name="python", required=True)

        # No selection = not satisfied
        result1 = DiscoveryResult(requirement=req, versions=[])
        assert result1.is_satisfied is False

        # With selection = satisfied
        version = VersionInfo(version="3.10.0", source=VersionSource.SYSTEM_PATH)
        result2 = DiscoveryResult(requirement=req, versions=[version], selected=version)
        assert result2.is_satisfied is True

    def test_is_satisfied_optional_tool(self) -> None:
        """Test is_satisfied for optional tool."""
        req = ToolRequirement(name="cmake", required=False)

        # No selection but optional = satisfied
        result = DiscoveryResult(requirement=req, versions=[])
        assert result.is_satisfied is True


class TestDiscoveryReport:
    """Tests for DiscoveryReport model."""

    def test_empty_report(self) -> None:
        """Test creating empty DiscoveryReport."""
        report = DiscoveryReport(
            results={},
        )
        assert report.metafile_path is None
        assert report.results == {}
        assert report.all_satisfied is True
        assert report.unsatisfied_requirements == []

    def test_report_with_results(self) -> None:
        """Test DiscoveryReport with results."""
        python_req = ToolRequirement(
            name="python",
            version_constraint=">=3.10",
        )
        version = VersionInfo(version="3.10.0", source=VersionSource.SYSTEM_PATH)
        result = DiscoveryResult(
            requirement=python_req,
            versions=[version],
            selected=version,
        )
        report = DiscoveryReport(
            metafile_path=Path("/tmp/test.toml"),
            results={"python": result},
        )
        assert len(report.results) == 1
        assert report.all_satisfied is True

    def test_report_with_unsatisfied(self) -> None:
        """Test DiscoveryReport with unsatisfied requirements."""
        python_req = ToolRequirement(name="python", required=True)
        result = DiscoveryResult(
            requirement=python_req,
            versions=[],
            selected=None,
        )
        report = DiscoveryReport(
            results={"python": result},
        )
        assert report.all_satisfied is False
        assert "python" in report.unsatisfied_requirements
