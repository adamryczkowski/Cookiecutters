"""Tests for non-interactive configuration parser."""

from pathlib import Path

import pytest
from monorepo_builder.noninteractive import (
    ConfigParseError,
    ConfigParser,
    MonorepoFileConfig,
    SubprojectFileConfig,
)


class TestConfigParserMonorepoConfig:
    """Tests for parsing monorepo configuration files."""

    def test_parse_minimal_monorepo_config(self, tmp_path: Path) -> None:
        """Should parse a minimal monorepo configuration."""
        config_file = tmp_path / "monorepo.toml"
        config_file.write_text("""
[monorepo]
name = "my-monorepo"
output_directory = "/tmp/my-monorepo"
""")

        parser = ConfigParser()
        config = parser.parse_monorepo_config(config_file)

        assert config.name == "my-monorepo"
        assert config.output_directory == Path("/tmp/my-monorepo")
        assert config.templates_directory is None
        assert config.subprojects == []

    def test_parse_monorepo_config_with_environment(self, tmp_path: Path) -> None:
        """Should parse monorepo configuration with environment settings."""
        config_file = tmp_path / "monorepo.toml"
        config_file.write_text("""
[monorepo]
name = "my-monorepo"
output_directory = "/tmp/my-monorepo"

[environment]
python_version = "3.13"
use_spack = true
use_mise = false
""")

        parser = ConfigParser()
        config = parser.parse_monorepo_config(config_file)

        assert config.environment.python_version == "3.13"
        assert config.environment.use_spack is True
        assert config.environment.use_mise is False

    def test_parse_monorepo_config_with_subprojects(self, tmp_path: Path) -> None:
        """Should parse monorepo configuration with subprojects."""
        config_file = tmp_path / "monorepo.toml"
        config_file.write_text("""
[monorepo]
name = "my-monorepo"
output_directory = "/tmp/my-monorepo"

[[subproject]]
template = "simple-python-1"
name = "core-lib"
path = "libs/core"

[subproject.cookiecutter]
project_description = "Core library"
author_name = "Adam"

[[subproject]]
template = "simple-python-1"
name = "api-service"
path = "services/api"
dependencies = ["core-lib"]

[subproject.cookiecutter]
project_description = "API service"
""")

        parser = ConfigParser()
        config = parser.parse_monorepo_config(config_file)

        assert len(config.subprojects) == 2

        core_lib = config.get_subproject("core-lib")
        assert core_lib is not None
        assert core_lib.template == "simple-python-1"
        assert core_lib.path == "libs/core"
        assert core_lib.cookiecutter["project_description"] == "Core library"
        assert core_lib.dependencies == []

        api_service = config.get_subproject("api-service")
        assert api_service is not None
        assert api_service.dependencies == ["core-lib"]

    def test_parse_monorepo_config_with_tools(self, tmp_path: Path) -> None:
        """Should parse monorepo configuration with tool specifications."""
        config_file = tmp_path / "monorepo.toml"
        config_file.write_text("""
[monorepo]
name = "my-monorepo"
output_directory = "/tmp/my-monorepo"

[[subproject]]
template = "simple-cpp23"
name = "native-lib"

[subproject.tools]
python = "3.12"
gcc = { version = "14", source = "spack_installed" }
cmake = { version = "3.28" }
""")

        parser = ConfigParser()
        config = parser.parse_monorepo_config(config_file)

        native_lib = config.get_subproject("native-lib")
        assert native_lib is not None

        # Simple version string
        assert native_lib.get_tool_version("python") == "3.12"
        assert native_lib.get_tool_source("python") is None

        # Dict with version and source
        assert native_lib.get_tool_version("gcc") == "14"
        assert native_lib.get_tool_source("gcc") == "spack_installed"

        # Dict with version only
        assert native_lib.get_tool_version("cmake") == "3.28"
        assert native_lib.get_tool_source("cmake") is None

    def test_parse_monorepo_config_with_post_generation(self, tmp_path: Path) -> None:
        """Should parse monorepo configuration with post-generation settings."""
        config_file = tmp_path / "monorepo.toml"
        config_file.write_text("""
[monorepo]
name = "my-monorepo"
output_directory = "/tmp/my-monorepo"

[[subproject]]
template = "simple-python-1"
name = "my-lib"

[subproject.post_generation]
run_update_prek = true
run_validate = true
""")

        parser = ConfigParser()
        config = parser.parse_monorepo_config(config_file)

        my_lib = config.get_subproject("my-lib")
        assert my_lib is not None
        assert my_lib.post_generation.run_update_prek is True
        assert my_lib.post_generation.run_validate is True

    def test_parse_monorepo_config_expands_tilde(self, tmp_path: Path) -> None:
        """Should expand ~ in directory paths."""
        config_file = tmp_path / "monorepo.toml"
        config_file.write_text("""
[monorepo]
name = "my-monorepo"
output_directory = "~/projects/my-monorepo"
templates_directory = "~/.local/share/Cookiecutters/templates"
""")

        parser = ConfigParser()
        config = parser.parse_monorepo_config(config_file)

        assert "~" not in str(config.output_directory)
        assert "~" not in str(config.templates_directory)

    def test_parse_monorepo_config_missing_file(self, tmp_path: Path) -> None:
        """Should raise error for missing configuration file."""
        config_file = tmp_path / "nonexistent.toml"

        parser = ConfigParser()
        with pytest.raises(ConfigParseError) as exc_info:
            parser.parse_monorepo_config(config_file)

        assert "not found" in str(exc_info.value).lower()

    def test_parse_monorepo_config_invalid_toml(self, tmp_path: Path) -> None:
        """Should raise error for invalid TOML syntax."""
        config_file = tmp_path / "invalid.toml"
        config_file.write_text("""
[monorepo
name = "broken"
""")

        parser = ConfigParser()
        with pytest.raises(ConfigParseError) as exc_info:
            parser.parse_monorepo_config(config_file)

        assert "invalid toml" in str(exc_info.value).lower()

    def test_parse_monorepo_config_missing_section(self, tmp_path: Path) -> None:
        """Should raise error for missing [monorepo] section."""
        config_file = tmp_path / "missing_section.toml"
        config_file.write_text("""
name = "my-monorepo"
output_directory = "/tmp/my-monorepo"
""")

        parser = ConfigParser()
        with pytest.raises(ConfigParseError) as exc_info:
            parser.parse_monorepo_config(config_file)

        assert "[monorepo]" in str(exc_info.value)

    def test_parse_monorepo_config_duplicate_names(self, tmp_path: Path) -> None:
        """Should raise error for duplicate subproject names."""
        config_file = tmp_path / "duplicate_names.toml"
        config_file.write_text("""
[monorepo]
name = "my-monorepo"
output_directory = "/tmp/my-monorepo"

[[subproject]]
template = "simple-python-1"
name = "my-lib"

[[subproject]]
template = "simple-python-1"
name = "my-lib"
""")

        parser = ConfigParser()
        with pytest.raises(ConfigParseError) as exc_info:
            parser.parse_monorepo_config(config_file)

        assert "duplicate" in str(exc_info.value).lower()

    def test_parse_monorepo_config_invalid_dependency(self, tmp_path: Path) -> None:
        """Should raise error for dependencies on non-existent subprojects."""
        config_file = tmp_path / "invalid_dep.toml"
        config_file.write_text("""
[monorepo]
name = "my-monorepo"
output_directory = "/tmp/my-monorepo"

[[subproject]]
template = "simple-python-1"
name = "my-lib"
dependencies = ["nonexistent"]
""")

        parser = ConfigParser()
        with pytest.raises(ConfigParseError) as exc_info:
            parser.parse_monorepo_config(config_file)

        # Check that the error mentions the invalid dependency
        all_errors = " ".join(exc_info.value.errors).lower()
        assert "nonexistent" in all_errors


class TestConfigParserSubprojectConfig:
    """Tests for parsing standalone subproject configuration files."""

    def test_parse_minimal_subproject_config(self, tmp_path: Path) -> None:
        """Should parse a minimal subproject configuration."""
        config_file = tmp_path / "subproject.toml"
        config_file.write_text("""
[subproject]
template = "simple-python-1"
name = "my-library"
""")

        parser = ConfigParser()
        config = parser.parse_subproject_config(config_file)

        assert config.template == "simple-python-1"
        assert config.name == "my-library"
        assert config.path is None
        assert config.effective_path == "my-library"

    def test_parse_subproject_config_with_path(self, tmp_path: Path) -> None:
        """Should parse subproject configuration with explicit path."""
        config_file = tmp_path / "subproject.toml"
        config_file.write_text("""
[subproject]
template = "simple-python-1"
name = "my-library"
path = "libs/my-library"
""")

        parser = ConfigParser()
        config = parser.parse_subproject_config(config_file)

        assert config.path == "libs/my-library"
        assert config.effective_path == "libs/my-library"

    def test_parse_subproject_config_full(self, tmp_path: Path) -> None:
        """Should parse a full subproject configuration."""
        config_file = tmp_path / "subproject.toml"
        config_file.write_text("""
[subproject]
template = "simple-python-1"
name = "my-library"
path = "libs/my-library"
dependencies = ["core-lib"]

[cookiecutter]
project_name = "My Library"
project_description = "A utility library"
author_name = "Adam"
author_email = "adam@example.com"

[tools]
python = { version = "3.12", source = "system_path" }

[tools.gcc]
version = "14"
source = "spack_installed"

[post_generation]
run_update_prek = true
run_validate = false
""")

        parser = ConfigParser()
        config = parser.parse_subproject_config(config_file)

        assert config.template == "simple-python-1"
        assert config.name == "my-library"
        assert config.path == "libs/my-library"
        assert config.dependencies == ["core-lib"]

        assert config.cookiecutter["project_name"] == "My Library"
        assert config.cookiecutter["author_email"] == "adam@example.com"

        assert config.get_tool_version("python") == "3.12"
        assert config.get_tool_source("python") == "system_path"
        assert config.get_tool_version("gcc") == "14"
        assert config.get_tool_source("gcc") == "spack_installed"

        assert config.post_generation.run_update_prek is True
        assert config.post_generation.run_validate is False

    def test_parse_subproject_config_missing_section(self, tmp_path: Path) -> None:
        """Should raise error for missing [subproject] section."""
        config_file = tmp_path / "missing_section.toml"
        config_file.write_text("""
template = "simple-python-1"
name = "my-library"
""")

        parser = ConfigParser()
        with pytest.raises(ConfigParseError) as exc_info:
            parser.parse_subproject_config(config_file)

        assert "[subproject]" in str(exc_info.value)


class TestConfigParserValidation:
    """Tests for configuration validation."""

    def test_validate_detects_circular_dependencies(self, tmp_path: Path) -> None:
        """Should detect circular dependencies."""
        config_file = tmp_path / "circular.toml"
        config_file.write_text("""
[monorepo]
name = "my-monorepo"
output_directory = "/tmp/my-monorepo"

[[subproject]]
template = "simple-python-1"
name = "lib-a"
dependencies = ["lib-b"]

[[subproject]]
template = "simple-python-1"
name = "lib-b"
dependencies = ["lib-c"]

[[subproject]]
template = "simple-python-1"
name = "lib-c"
dependencies = ["lib-a"]
""")

        parser = ConfigParser()
        config = parser.parse_monorepo_config(config_file)
        errors = parser.validate_monorepo_config(config)

        assert len(errors) == 1
        assert "circular" in errors[0].lower()

    def test_validate_no_circular_dependencies(self, tmp_path: Path) -> None:
        """Should pass validation for valid dependency graph."""
        config_file = tmp_path / "valid.toml"
        config_file.write_text("""
[monorepo]
name = "my-monorepo"
output_directory = "/tmp/my-monorepo"

[[subproject]]
template = "simple-python-1"
name = "lib-a"

[[subproject]]
template = "simple-python-1"
name = "lib-b"
dependencies = ["lib-a"]

[[subproject]]
template = "simple-python-1"
name = "lib-c"
dependencies = ["lib-a", "lib-b"]
""")

        parser = ConfigParser()
        config = parser.parse_monorepo_config(config_file)
        errors = parser.validate_monorepo_config(config)

        assert errors == []

    def test_validate_self_dependency(self, tmp_path: Path) -> None:
        """Should detect self-referential dependencies."""
        config_file = tmp_path / "self_dep.toml"
        config_file.write_text("""
[monorepo]
name = "my-monorepo"
output_directory = "/tmp/my-monorepo"

[[subproject]]
template = "simple-python-1"
name = "lib-a"
dependencies = ["lib-a"]
""")

        parser = ConfigParser()
        config = parser.parse_monorepo_config(config_file)
        errors = parser.validate_monorepo_config(config)

        assert len(errors) == 1
        assert "circular" in errors[0].lower()


class TestSubprojectFileConfigHelpers:
    """Tests for SubprojectFileConfig helper methods."""

    def test_effective_path_defaults_to_name(self) -> None:
        """Should use name as effective path when path is None."""
        config = SubprojectFileConfig(
            template="simple-python-1",
            name="my-lib",
        )
        assert config.effective_path == "my-lib"

    def test_effective_path_uses_explicit_path(self) -> None:
        """Should use explicit path when provided."""
        config = SubprojectFileConfig(
            template="simple-python-1",
            name="my-lib",
            path="libs/my-lib",
        )
        assert config.effective_path == "libs/my-lib"

    def test_get_tool_version_string(self) -> None:
        """Should get version from simple string tool spec."""
        config = SubprojectFileConfig(
            template="simple-python-1",
            name="my-lib",
            tools={"python": "3.12"},
        )
        assert config.get_tool_version("python") == "3.12"

    def test_get_tool_version_missing(self) -> None:
        """Should return None for missing tool."""
        config = SubprojectFileConfig(
            template="simple-python-1",
            name="my-lib",
        )
        assert config.get_tool_version("python") is None

    def test_get_tool_source_from_string(self) -> None:
        """Should return None for source when tool is simple string."""
        config = SubprojectFileConfig(
            template="simple-python-1",
            name="my-lib",
            tools={"python": "3.12"},
        )
        assert config.get_tool_source("python") is None


class TestMonorepoFileConfigHelpers:
    """Tests for MonorepoFileConfig helper methods."""

    def test_get_subproject_found(self) -> None:
        """Should find subproject by name."""
        config = MonorepoFileConfig(
            name="my-monorepo",
            output_directory=Path("/tmp/my-monorepo"),
            subprojects=[
                SubprojectFileConfig(template="simple-python-1", name="lib-a"),
                SubprojectFileConfig(template="simple-python-1", name="lib-b"),
            ],
        )
        result = config.get_subproject("lib-a")
        assert result is not None
        assert result.name == "lib-a"

    def test_get_subproject_not_found(self) -> None:
        """Should return None for non-existent subproject."""
        config = MonorepoFileConfig(
            name="my-monorepo",
            output_directory=Path("/tmp/my-monorepo"),
        )
        assert config.get_subproject("nonexistent") is None
