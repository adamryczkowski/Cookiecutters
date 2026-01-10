"""Tests for the environment detector module."""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent

import pytest

from monorepo_builder.environment.detector import (
    EnvironmentDetector,
    EnvironmentRequirements,
    EnvironmentTool,
)


# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def detector() -> EnvironmentDetector:
    """Create an EnvironmentDetector instance."""
    return EnvironmentDetector()


@pytest.fixture
def temp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory."""
    project_dir = tmp_path / "test-project"
    project_dir.mkdir()
    return project_dir


# =============================================================================
# EnvironmentTool Enum Tests
# =============================================================================


class TestEnvironmentTool:
    """Tests for EnvironmentTool enum."""

    def test_enum_values(self) -> None:
        """Test that all expected enum values exist."""
        assert EnvironmentTool.SPACK.value == "spack"
        assert EnvironmentTool.MISE.value == "mise"
        assert EnvironmentTool.MAMBA.value == "mamba"
        assert EnvironmentTool.NONE.value == "none"

    def test_enum_is_string(self) -> None:
        """Test that enum values can be used as strings."""
        # EnvironmentTool inherits from str, so .value gives the string
        assert EnvironmentTool.SPACK.value == "spack"
        assert EnvironmentTool.MISE.value == "mise"
        # Can compare directly with strings
        assert EnvironmentTool.SPACK == "spack"
        assert EnvironmentTool.MISE == "mise"


# =============================================================================
# EnvironmentRequirements Dataclass Tests
# =============================================================================


class TestEnvironmentRequirements:
    """Tests for EnvironmentRequirements dataclass."""

    def test_default_values(self) -> None:
        """Test default values for EnvironmentRequirements."""
        req = EnvironmentRequirements()
        assert req.tools == frozenset()
        assert req.spack_specs == ()
        assert req.mise_tools == ()
        assert req.mamba_packages == ()
        assert req.python_version is None
        assert req.node_version is None

    def test_has_spack_property(self) -> None:
        """Test has_spack property."""
        req_with = EnvironmentRequirements(tools=frozenset({EnvironmentTool.SPACK}))
        req_without = EnvironmentRequirements(tools=frozenset({EnvironmentTool.MISE}))

        assert req_with.has_spack is True
        assert req_without.has_spack is False

    def test_has_mise_property(self) -> None:
        """Test has_mise property."""
        req_with = EnvironmentRequirements(tools=frozenset({EnvironmentTool.MISE}))
        req_without = EnvironmentRequirements(tools=frozenset({EnvironmentTool.SPACK}))

        assert req_with.has_mise is True
        assert req_without.has_mise is False

    def test_has_mamba_property(self) -> None:
        """Test has_mamba property."""
        req_with = EnvironmentRequirements(tools=frozenset({EnvironmentTool.MAMBA}))
        req_without = EnvironmentRequirements(tools=frozenset({EnvironmentTool.SPACK}))

        assert req_with.has_mamba is True
        assert req_without.has_mamba is False

    def test_mise_tools_dict_property(self) -> None:
        """Test mise_tools_dict property converts tuple to dict."""
        req = EnvironmentRequirements(
            mise_tools=(("node", "22"), ("pnpm", "latest")),
        )
        assert req.mise_tools_dict == {"node": "22", "pnpm": "latest"}

    def test_frozen_dataclass(self) -> None:
        """Test that EnvironmentRequirements is immutable."""
        req = EnvironmentRequirements()
        with pytest.raises(AttributeError):
            req.python_version = "3.12"  # type: ignore[misc]


# =============================================================================
# Spack YAML Parsing Tests
# =============================================================================


class TestSpackYamlParsing:
    """Tests for spack.yaml parsing."""

    def test_parse_simple_spack_yaml(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing a simple spack.yaml file."""
        spack_yaml = temp_project / "spack.yaml"
        spack_yaml.write_text(
            dedent("""
            spack:
              specs:
                - python@3.12
                - numpy
            """)
        )

        specs = detector.parse_spack_yaml(spack_yaml)
        assert specs == ["python@3.12", "numpy"]

    def test_parse_spack_yaml_with_quotes(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing spack.yaml with quoted specs."""
        spack_yaml = temp_project / "spack.yaml"
        spack_yaml.write_text(
            dedent("""
            spack:
              specs:
                - "gcc@15"
                - "llvm@21"
                - "cmake@=3.31.6"
            """)
        )

        specs = detector.parse_spack_yaml(spack_yaml)
        assert specs == ["gcc@15", "llvm@21", "cmake@=3.31.6"]

    def test_parse_spack_yaml_empty_specs(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing spack.yaml with empty specs list."""
        spack_yaml = temp_project / "spack.yaml"
        spack_yaml.write_text(
            dedent("""
            spack:
              specs: []
            """)
        )

        specs = detector.parse_spack_yaml(spack_yaml)
        assert specs == []

    def test_parse_spack_yaml_no_specs_key(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing spack.yaml without specs key."""
        spack_yaml = temp_project / "spack.yaml"
        spack_yaml.write_text(
            dedent("""
            spack:
              view: true
            """)
        )

        specs = detector.parse_spack_yaml(spack_yaml)
        assert specs == []

    def test_parse_spack_yaml_empty_file(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing an empty spack.yaml file."""
        spack_yaml = temp_project / "spack.yaml"
        spack_yaml.write_text("")

        specs = detector.parse_spack_yaml(spack_yaml)
        assert specs == []

    def test_parse_spack_yaml_invalid_yaml(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing invalid YAML returns empty list."""
        spack_yaml = temp_project / "spack.yaml"
        spack_yaml.write_text("invalid: yaml: content:")

        specs = detector.parse_spack_yaml(spack_yaml)
        assert specs == []

    def test_parse_spack_yaml_nonexistent(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing nonexistent file returns empty list."""
        spack_yaml = temp_project / "nonexistent.yaml"

        specs = detector.parse_spack_yaml(spack_yaml)
        assert specs == []


# =============================================================================
# mise TOML Parsing Tests
# =============================================================================


class TestMiseTomlParsing:
    """Tests for mise.toml parsing."""

    def test_parse_simple_mise_toml(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing a simple mise.toml file."""
        mise_toml = temp_project / "mise.toml"
        mise_toml.write_text(
            dedent("""
            [tools]
            node = "22"
            pnpm = "latest"
            """)
        )

        tools = detector.parse_mise_toml(mise_toml)
        assert tools == {"node": "22", "pnpm": "latest"}

    def test_parse_mise_toml_with_numeric_version(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing mise.toml with numeric version values."""
        mise_toml = temp_project / "mise.toml"
        mise_toml.write_text(
            dedent("""
            [tools]
            node = 22
            python = 3.12
            """)
        )

        tools = detector.parse_mise_toml(mise_toml)
        assert tools == {"node": "22", "python": "3.12"}

    def test_parse_mise_toml_with_list_versions(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing mise.toml with list of versions (takes first)."""
        mise_toml = temp_project / "mise.toml"
        mise_toml.write_text(
            dedent("""
            [tools]
            python = ["3.12", "3.11"]
            """)
        )

        tools = detector.parse_mise_toml(mise_toml)
        assert tools == {"python": "3.12"}

    def test_parse_mise_toml_empty_tools(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing mise.toml with empty tools section."""
        mise_toml = temp_project / "mise.toml"
        mise_toml.write_text(
            dedent("""
            [tools]
            """)
        )

        tools = detector.parse_mise_toml(mise_toml)
        assert tools == {}

    def test_parse_mise_toml_no_tools_section(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing mise.toml without tools section."""
        mise_toml = temp_project / "mise.toml"
        mise_toml.write_text(
            dedent("""
            [settings]
            experimental = true
            """)
        )

        tools = detector.parse_mise_toml(mise_toml)
        assert tools == {}

    def test_parse_mise_toml_invalid_toml(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing invalid TOML returns empty dict."""
        mise_toml = temp_project / "mise.toml"
        mise_toml.write_text("invalid toml [[[")

        tools = detector.parse_mise_toml(mise_toml)
        assert tools == {}

    def test_parse_mise_toml_nonexistent(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing nonexistent file returns empty dict."""
        mise_toml = temp_project / "nonexistent.toml"

        tools = detector.parse_mise_toml(mise_toml)
        assert tools == {}


# =============================================================================
# environment.yml Parsing Tests
# =============================================================================


class TestEnvironmentYmlParsing:
    """Tests for environment.yml parsing."""

    def test_parse_simple_environment_yml(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing a simple environment.yml file."""
        env_yml = temp_project / "environment.yml"
        env_yml.write_text(
            dedent("""
            name: my-env
            dependencies:
              - python=3.12
              - numpy
              - pandas
            """)
        )

        packages = detector.parse_environment_yml(env_yml)
        assert packages == ["python=3.12", "numpy", "pandas"]

    def test_parse_environment_yml_with_pip(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing environment.yml with pip dependencies."""
        env_yml = temp_project / "environment.yml"
        env_yml.write_text(
            dedent("""
            name: my-env
            dependencies:
              - python=3.12
              - pip:
                  - requests
                  - flask
            """)
        )

        packages = detector.parse_environment_yml(env_yml)
        assert packages == ["python=3.12", "requests", "flask"]

    def test_parse_environment_yml_empty_dependencies(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing environment.yml with empty dependencies."""
        env_yml = temp_project / "environment.yml"
        env_yml.write_text(
            dedent("""
            name: my-env
            dependencies: []
            """)
        )

        packages = detector.parse_environment_yml(env_yml)
        assert packages == []

    def test_parse_environment_yml_no_dependencies(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing environment.yml without dependencies key."""
        env_yml = temp_project / "environment.yml"
        env_yml.write_text(
            dedent("""
            name: my-env
            channels:
              - conda-forge
            """)
        )

        packages = detector.parse_environment_yml(env_yml)
        assert packages == []

    def test_parse_environment_yml_empty_file(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing an empty environment.yml file."""
        env_yml = temp_project / "environment.yml"
        env_yml.write_text("")

        packages = detector.parse_environment_yml(env_yml)
        assert packages == []

    def test_parse_environment_yml_nonexistent(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test parsing nonexistent file returns empty list."""
        env_yml = temp_project / "nonexistent.yml"

        packages = detector.parse_environment_yml(env_yml)
        assert packages == []


# =============================================================================
# Python Version Extraction Tests
# =============================================================================


class TestPythonVersionExtraction:
    """Tests for Python version extraction from various sources."""

    def test_extract_python_from_spack_simple(
        self, detector: EnvironmentDetector
    ) -> None:
        """Test extracting Python version from simple Spack spec."""
        version = detector._extract_python_version_from_spack(["python@3.12"])
        assert version == "3.12"

    def test_extract_python_from_spack_exact(
        self, detector: EnvironmentDetector
    ) -> None:
        """Test extracting Python version from exact Spack spec."""
        version = detector._extract_python_version_from_spack(["python@=3.12.1"])
        assert version == "3.12"

    def test_extract_python_from_spack_major_only(
        self, detector: EnvironmentDetector
    ) -> None:
        """Test extracting Python version with major only."""
        version = detector._extract_python_version_from_spack(["python@3"])
        assert version == "3"

    def test_extract_python_from_spack_not_found(
        self, detector: EnvironmentDetector
    ) -> None:
        """Test when Python is not in Spack specs."""
        version = detector._extract_python_version_from_spack(["gcc@15", "cmake@3.31"])
        assert version is None

    def test_extract_python_from_mamba_equals(
        self, detector: EnvironmentDetector
    ) -> None:
        """Test extracting Python version from mamba with = separator."""
        version = detector._extract_python_version_from_mamba(["python=3.12"])
        assert version == "3.12"

    def test_extract_python_from_mamba_double_equals(
        self, detector: EnvironmentDetector
    ) -> None:
        """Test extracting Python version from mamba with == separator."""
        version = detector._extract_python_version_from_mamba(["python==3.12.1"])
        assert version == "3.12"

    def test_extract_python_from_mamba_gte(self, detector: EnvironmentDetector) -> None:
        """Test extracting Python version from mamba with >= separator."""
        version = detector._extract_python_version_from_mamba(["python>=3.11"])
        assert version == "3.11"

    def test_extract_python_from_mamba_not_found(
        self, detector: EnvironmentDetector
    ) -> None:
        """Test when Python is not in mamba packages."""
        version = detector._extract_python_version_from_mamba(["numpy", "pandas"])
        assert version is None


# =============================================================================
# Full Detection Tests
# =============================================================================


class TestEnvironmentDetection:
    """Tests for full environment detection from subprojects."""

    def test_detect_spack_only(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test detecting a project with only Spack."""
        spack_yaml = temp_project / "spack.yaml"
        spack_yaml.write_text(
            dedent("""
            spack:
              specs:
                - python@3.12
                - numpy
            """)
        )

        req = detector.detect(temp_project)

        assert req.has_spack is True
        assert req.has_mise is False
        assert req.has_mamba is False
        assert req.spack_specs == ("python@3.12", "numpy")
        assert req.python_version == "3.12"

    def test_detect_mise_only(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test detecting a project with only mise."""
        mise_toml = temp_project / "mise.toml"
        mise_toml.write_text(
            dedent("""
            [tools]
            node = "22"
            pnpm = "latest"
            """)
        )

        req = detector.detect(temp_project)

        assert req.has_spack is False
        assert req.has_mise is True
        assert req.has_mamba is False
        assert req.mise_tools_dict == {"node": "22", "pnpm": "latest"}
        assert req.node_version == "22"

    def test_detect_hidden_mise_toml(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test detecting a project with .mise.toml (hidden)."""
        mise_toml = temp_project / ".mise.toml"
        mise_toml.write_text(
            dedent("""
            [tools]
            node = "20"
            """)
        )

        req = detector.detect(temp_project)

        assert req.has_mise is True
        assert req.mise_tools_dict == {"node": "20"}

    def test_detect_mamba_only(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test detecting a project with only mamba/conda."""
        env_yml = temp_project / "environment.yml"
        env_yml.write_text(
            dedent("""
            name: my-env
            dependencies:
              - python=3.11
              - numpy
            """)
        )

        req = detector.detect(temp_project)

        assert req.has_spack is False
        assert req.has_mise is False
        assert req.has_mamba is True
        assert req.mamba_packages == ("python=3.11", "numpy")
        assert req.python_version == "3.11"

    def test_detect_spack_and_mise(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test detecting a project with both Spack and mise."""
        spack_yaml = temp_project / "spack.yaml"
        spack_yaml.write_text(
            dedent("""
            spack:
              specs:
                - "gcc@15"
                - "cmake@=3.31.6"
            """)
        )

        mise_toml = temp_project / "mise.toml"
        mise_toml.write_text(
            dedent("""
            [tools]
            flutter = "3.27.3"
            java = "temurin-21"
            """)
        )

        req = detector.detect(temp_project)

        assert req.has_spack is True
        assert req.has_mise is True
        assert req.has_mamba is False
        assert req.spack_specs == ("gcc@15", "cmake@=3.31.6")
        assert req.mise_tools_dict == {"flutter": "3.27.3", "java": "temurin-21"}

    def test_detect_no_environment_tools(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test detecting a project with no environment tools."""
        # Create a project with no environment files
        (temp_project / "README.md").write_text("# My Project")

        req = detector.detect(temp_project)

        assert EnvironmentTool.NONE in req.tools
        assert req.has_spack is False
        assert req.has_mise is False
        assert req.has_mamba is False

    def test_detect_python_version_priority(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test that Spack Python version takes priority over mise."""
        spack_yaml = temp_project / "spack.yaml"
        spack_yaml.write_text(
            dedent("""
            spack:
              specs:
                - python@3.12
            """)
        )

        mise_toml = temp_project / "mise.toml"
        mise_toml.write_text(
            dedent("""
            [tools]
            python = "3.11"
            """)
        )

        req = detector.detect(temp_project)

        # Spack version should take priority
        assert req.python_version == "3.12"

    def test_detect_mise_prefers_visible_over_hidden(
        self, detector: EnvironmentDetector, temp_project: Path
    ) -> None:
        """Test that mise.toml is preferred over .mise.toml."""
        mise_visible = temp_project / "mise.toml"
        mise_visible.write_text(
            dedent("""
            [tools]
            node = "22"
            """)
        )

        mise_hidden = temp_project / ".mise.toml"
        mise_hidden.write_text(
            dedent("""
            [tools]
            node = "20"
            """)
        )

        req = detector.detect(temp_project)

        # Visible mise.toml should be preferred
        assert req.mise_tools_dict == {"node": "22"}
