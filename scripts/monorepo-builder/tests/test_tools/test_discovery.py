"""Tests for the ToolDiscovery class."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from monorepo_builder.tools.discovery import ToolDiscovery, ToolRequirement, ToolVersion


@pytest.fixture
def templates_dir(tmp_path: Path) -> Path:
    """Create a temporary templates directory with test templates."""
    templates = tmp_path / "templates"
    templates.mkdir()
    return templates


@pytest.fixture
def python_template(templates_dir: Path) -> Path:
    """Create a Python template with version requirements."""
    template = templates_dir / "simple-python"
    template.mkdir()

    cookiecutter_json = {
        "project_name": "My Project",
        "_python_version": "3.12",
    }

    with open(template / "cookiecutter.json", "w") as f:
        json.dump(cookiecutter_json, f)

    return template


@pytest.fixture
def cpp_template(templates_dir: Path) -> Path:
    """Create a C++ template with multiple tool requirements."""
    template = templates_dir / "simple-cpp"
    template.mkdir()

    cookiecutter_json = {
        "project_name": "My Project",
        "_gcc_version": "14",
        "_llvm_version": "18",
        "_cmake_version": "3.28",
        "_ninja_version": "1.11",
    }

    with open(template / "cookiecutter.json", "w") as f:
        json.dump(cookiecutter_json, f)

    template_meta = """
[template]
is_monorepo_template = false
dependency_format = "cmake"

[tools]
gcc = { version_constraint = ">=14" }
llvm = { version_constraint = ">=18" }
cmake = { version_constraint = ">=3.28" }
"""

    with open(template / "template-meta.toml", "w") as f:
        f.write(template_meta)

    return template


class TestToolRequirement:
    """Tests for ToolRequirement dataclass."""

    def test_creation_minimal(self) -> None:
        req = ToolRequirement(name="python")
        assert req.name == "python"
        assert req.version_constraint is None
        assert req.description == ""

    def test_creation_full(self) -> None:
        req = ToolRequirement(
            name="gcc",
            version_constraint=">=14",
            description="GCC compiler",
        )
        assert req.name == "gcc"
        assert req.version_constraint == ">=14"
        assert req.description == "GCC compiler"

    def test_frozen(self) -> None:
        req = ToolRequirement(name="python")
        with pytest.raises(AttributeError):
            req.name = "other"  # type: ignore[misc]


class TestToolVersion:
    """Tests for ToolVersion dataclass."""

    def test_creation_minimal(self) -> None:
        version = ToolVersion(version="3.12", source="system_path")
        assert version.version == "3.12"
        assert version.source == "system_path"
        assert version.path is None
        assert version.is_installed is False

    def test_creation_full(self) -> None:
        version = ToolVersion(
            version="3.12.5",
            source="spack_installed",
            path="/opt/spack/python/3.12.5/bin/python",
            is_installed=True,
        )
        assert version.version == "3.12.5"
        assert version.source == "spack_installed"
        assert version.path == "/opt/spack/python/3.12.5/bin/python"
        assert version.is_installed is True


class TestToolDiscovery:
    """Tests for ToolDiscovery class."""

    def test_get_template_tools_python(self, templates_dir: Path, python_template: Path) -> None:
        discovery = ToolDiscovery()
        tools = discovery.get_template_tools("simple-python", templates_dir)

        assert len(tools) == 1
        assert tools[0].name == "python"
        assert tools[0].version_constraint == ">=3.12"

    def test_get_template_tools_cpp(self, templates_dir: Path, cpp_template: Path) -> None:
        discovery = ToolDiscovery()
        tools = discovery.get_template_tools("simple-cpp", templates_dir)

        tool_names = [t.name for t in tools]
        assert "gcc" in tool_names
        assert "llvm" in tool_names
        assert "cmake" in tool_names
        assert "ninja" in tool_names

    def test_get_template_tools_with_meta_constraints(
        self, templates_dir: Path, cpp_template: Path
    ) -> None:
        discovery = ToolDiscovery()
        tools = discovery.get_template_tools("simple-cpp", templates_dir)

        # Find gcc tool - should have constraint from template-meta.toml
        gcc_tool = next(t for t in tools if t.name == "gcc")
        assert gcc_tool.version_constraint == ">=14"

    def test_get_template_tools_nonexistent(self, templates_dir: Path) -> None:
        discovery = ToolDiscovery()
        tools = discovery.get_template_tools("nonexistent", templates_dir)
        assert tools == []

    def test_get_available_versions_without_service(self) -> None:
        """Test that get_available_versions returns empty list when service unavailable."""
        # Create discovery with invalid path to ensure service is unavailable
        discovery = ToolDiscovery(version_discovery_path=Path("/nonexistent"))
        versions = discovery.get_available_versions("python", constraint=">=3.12")
        assert versions == []

    def test_resolve_version_without_service(self) -> None:
        """Test that resolve_version returns None when service unavailable."""
        discovery = ToolDiscovery(version_discovery_path=Path("/nonexistent"))
        version = discovery.resolve_version("python", "3.12")
        assert version is None


class TestToolDiscoveryIntegration:
    """Integration tests that require spack-version-discovery to be available.

    These tests are skipped if spack-version-discovery is not installed.
    """

    @pytest.fixture
    def discovery_with_service(self) -> ToolDiscovery | None:
        """Create a ToolDiscovery with the real service if available."""
        discovery = ToolDiscovery()
        # Try to get the service - if it fails, return None
        try:
            service = discovery._get_service()
            if service is None:
                return None
            return discovery
        except Exception:
            return None

    @pytest.mark.skipif(
        not Path(__file__)
        .resolve()
        .parent.parent.parent.parent.parent.parent.joinpath("version-discovery")
        .exists(),
        reason="spack-version-discovery not available",
    )
    def test_get_available_versions_python(
        self, discovery_with_service: ToolDiscovery | None
    ) -> None:
        """Test getting Python versions with real service."""
        if discovery_with_service is None:
            pytest.skip("spack-version-discovery service not available")

        versions = discovery_with_service.get_available_versions(
            "python",
            constraint=">=3.12",
            limit=5,
        )

        # Should find at least some Python versions
        # (this depends on the system having Python installed)
        # We just check the structure is correct
        for v in versions:
            assert isinstance(v.version, str)
            assert isinstance(v.source, str)
            assert isinstance(v.is_installed, bool)
