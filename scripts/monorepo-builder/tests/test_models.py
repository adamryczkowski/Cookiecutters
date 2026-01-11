"""Unit tests for monorepo_builder.core.models."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from monorepo_builder.core.models import (
    EnvironmentConfig,
    EnvironmentMetadata,
    MonorepoConfig,
    MonorepoMetadata,
    ProjectMetadata,
    SubprojectConfig,
    TemplateInfo,
    TemplateSourceConfig,
)


class TestTemplateInfo:
    """Tests for TemplateInfo model."""

    def test_valid_template_info(self, sample_template_info: TemplateInfo) -> None:
        """Test creating a valid TemplateInfo."""
        assert sample_template_info.name == "simple-python-1"
        assert sample_template_info.path == Path("templates/simple-python-1")
        assert sample_template_info.description == "Simple Python project with Poetry"
        assert "mcp-server-python" in sample_template_info.compatible_with
        assert sample_template_info.excluded_from_monorepo is False

    def test_template_info_minimal(self) -> None:
        """Test creating TemplateInfo with minimal required fields."""
        info = TemplateInfo(
            name="bash",
            path=Path("templates/bash"),
        )
        assert info.name == "bash"
        assert info.description == ""
        assert info.compatible_with == []
        assert info.excluded_from_monorepo is False

    def test_template_info_invalid_name_uppercase(self) -> None:
        """Test that uppercase names are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            TemplateInfo(
                name="Simple-Python",
                path=Path("templates/simple-python"),
            )
        assert "lowercase" in str(exc_info.value).lower()

    def test_template_info_invalid_name_starts_with_number(self) -> None:
        """Test that names starting with numbers are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            TemplateInfo(
                name="1-python",
                path=Path("templates/1-python"),
            )
        assert "start with a letter" in str(exc_info.value).lower()

    def test_template_info_invalid_name_special_chars(self) -> None:
        """Test that names with special characters are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            TemplateInfo(
                name="python_template",
                path=Path("templates/python_template"),
            )
        # Underscores are not allowed in template names
        assert (
            "lowercase" in str(exc_info.value).lower()
            or "letter" in str(exc_info.value).lower()
        )

    def test_template_info_is_frozen(self, sample_template_info: TemplateInfo) -> None:
        """Test that TemplateInfo is immutable."""
        with pytest.raises(ValidationError):
            sample_template_info.name = "new-name"  # type: ignore[misc]


class TestEnvironmentConfig:
    """Tests for EnvironmentConfig model."""

    def test_valid_environment_config(
        self, sample_environment_config: EnvironmentConfig
    ) -> None:
        """Test creating a valid EnvironmentConfig."""
        assert sample_environment_config.python_version == "3.12"
        assert sample_environment_config.use_spack is False
        assert sample_environment_config.use_mise is True

    def test_environment_config_defaults(self) -> None:
        """Test EnvironmentConfig default values."""
        config = EnvironmentConfig()
        assert config.python_version == "3.12"
        assert config.use_spack is False
        assert config.use_mise is True

    def test_environment_config_invalid_python_version(self) -> None:
        """Test that invalid Python version format is rejected."""
        with pytest.raises(ValidationError):
            EnvironmentConfig(python_version="3.12.1")  # Should be "3.12"

    def test_environment_config_is_frozen(
        self, sample_environment_config: EnvironmentConfig
    ) -> None:
        """Test that EnvironmentConfig is immutable."""
        with pytest.raises(ValidationError):
            sample_environment_config.python_version = "3.13"  # type: ignore[misc]


class TestSubprojectConfig:
    """Tests for SubprojectConfig model."""

    def test_valid_subproject_config(
        self, sample_subproject_config: SubprojectConfig
    ) -> None:
        """Test creating a valid SubprojectConfig."""
        assert sample_subproject_config.name == "lib-core"
        assert sample_subproject_config.template == "simple-python-1"
        assert sample_subproject_config.path == Path("lib-core")
        assert sample_subproject_config.dependencies == []
        assert sample_subproject_config.template_context == {
            "project_description": "Core library"
        }

    def test_subproject_config_minimal(self) -> None:
        """Test creating SubprojectConfig with minimal required fields."""
        config = SubprojectConfig(
            name="mylib",
            template="simple-python-1",
            path=Path("mylib"),
        )
        assert config.name == "mylib"
        assert config.dependencies == []
        assert config.template_context == {}

    def test_subproject_config_with_dependencies(self) -> None:
        """Test creating SubprojectConfig with dependencies."""
        config = SubprojectConfig(
            name="app",
            template="mcp-server-python",
            path=Path("app"),
            dependencies=["lib-core", "lib-utils"],
        )
        assert config.dependencies == ["lib-core", "lib-utils"]

    def test_subproject_config_invalid_name_uppercase(self) -> None:
        """Test that uppercase names are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            SubprojectConfig(
                name="LibCore",
                template="simple-python-1",
                path=Path("lib-core"),
            )
        assert "lowercase" in str(exc_info.value).lower()

    def test_subproject_config_invalid_name_starts_with_number(self) -> None:
        """Test that names starting with numbers are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            SubprojectConfig(
                name="1lib",
                template="simple-python-1",
                path=Path("1lib"),
            )
        assert "start with a letter" in str(exc_info.value).lower()

    def test_subproject_config_name_with_underscore(self) -> None:
        """Test that names with underscores are allowed."""
        config = SubprojectConfig(
            name="lib_core",
            template="simple-python-1",
            path=Path("lib_core"),
        )
        assert config.name == "lib_core"

    def test_subproject_config_absolute_path_rejected(self) -> None:
        """Test that absolute paths are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            SubprojectConfig(
                name="mylib",
                template="simple-python-1",
                path=Path("/absolute/path"),
            )
        assert "relative" in str(exc_info.value).lower()

    def test_subproject_config_path_from_string(self) -> None:
        """Test that string paths are converted to Path objects."""
        config = SubprojectConfig(
            name="mylib",
            template="simple-python-1",
            path="mylib",  # type: ignore[arg-type]
        )
        assert isinstance(config.path, Path)
        assert config.path == Path("mylib")

    def test_subproject_config_is_frozen(
        self, sample_subproject_config: SubprojectConfig
    ) -> None:
        """Test that SubprojectConfig is immutable."""
        with pytest.raises(ValidationError):
            sample_subproject_config.name = "new-name"  # type: ignore[misc]


class TestMonorepoConfig:
    """Tests for MonorepoConfig model."""

    def test_valid_monorepo_config(
        self, sample_monorepo_config: MonorepoConfig
    ) -> None:
        """Test creating a valid MonorepoConfig."""
        assert sample_monorepo_config.name == "my-monorepo"
        assert sample_monorepo_config.path == Path("/tmp/my-monorepo")
        assert len(sample_monorepo_config.subprojects) == 2
        assert sample_monorepo_config.environment.python_version == "3.12"

    def test_monorepo_config_minimal(self) -> None:
        """Test creating MonorepoConfig with minimal required fields."""
        config = MonorepoConfig(
            name="minimal",
            path=Path("/tmp/minimal"),
        )
        assert config.name == "minimal"
        assert config.subprojects == []
        assert config.environment.python_version == "3.12"

    def test_monorepo_config_invalid_name(self) -> None:
        """Test that invalid names are rejected."""
        with pytest.raises(ValidationError):
            MonorepoConfig(
                name="My Monorepo",  # Spaces not allowed
                path=Path("/tmp/my-monorepo"),
            )

    def test_monorepo_config_duplicate_subproject_names(self) -> None:
        """Test that duplicate subproject names are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            MonorepoConfig(
                name="my-monorepo",
                path=Path("/tmp/my-monorepo"),
                subprojects=[
                    SubprojectConfig(
                        name="lib",
                        template="simple-python-1",
                        path=Path("lib1"),
                    ),
                    SubprojectConfig(
                        name="lib",  # Duplicate name
                        template="simple-python-1",
                        path=Path("lib2"),
                    ),
                ],
            )
        assert "duplicate" in str(exc_info.value).lower()

    def test_monorepo_config_duplicate_subproject_paths(self) -> None:
        """Test that duplicate subproject paths are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            MonorepoConfig(
                name="my-monorepo",
                path=Path("/tmp/my-monorepo"),
                subprojects=[
                    SubprojectConfig(
                        name="lib1",
                        template="simple-python-1",
                        path=Path("lib"),
                    ),
                    SubprojectConfig(
                        name="lib2",
                        template="simple-python-1",
                        path=Path("lib"),  # Duplicate path
                    ),
                ],
            )
        assert "duplicate" in str(exc_info.value).lower()

    def test_monorepo_config_invalid_dependency(self) -> None:
        """Test that dependencies on non-existent subprojects are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            MonorepoConfig(
                name="my-monorepo",
                path=Path("/tmp/my-monorepo"),
                subprojects=[
                    SubprojectConfig(
                        name="app",
                        template="mcp-server-python",
                        path=Path("app"),
                        dependencies=["nonexistent"],  # Invalid dependency
                    ),
                ],
            )
        assert "nonexistent" in str(exc_info.value).lower()

    def test_monorepo_config_get_subproject(
        self, sample_monorepo_config: MonorepoConfig
    ) -> None:
        """Test getting a subproject by name."""
        subproject = sample_monorepo_config.get_subproject("lib-core")
        assert subproject is not None
        assert subproject.name == "lib-core"

    def test_monorepo_config_get_subproject_not_found(
        self, sample_monorepo_config: MonorepoConfig
    ) -> None:
        """Test getting a non-existent subproject returns None."""
        subproject = sample_monorepo_config.get_subproject("nonexistent")
        assert subproject is None

    def test_monorepo_config_is_frozen(
        self, sample_monorepo_config: MonorepoConfig
    ) -> None:
        """Test that MonorepoConfig is immutable."""
        with pytest.raises(ValidationError):
            sample_monorepo_config.name = "new-name"  # type: ignore[misc]


class TestProjectMetadata:
    """Tests for ProjectMetadata model."""

    def test_valid_project_metadata(self) -> None:
        """Test creating a valid ProjectMetadata."""
        metadata = ProjectMetadata(
            template="simple-python-1",
            path="lib-core",
            dependencies=["lib-utils"],
        )
        assert metadata.template == "simple-python-1"
        assert metadata.path == "lib-core"
        assert metadata.dependencies == ["lib-utils"]

    def test_project_metadata_defaults(self) -> None:
        """Test ProjectMetadata default values."""
        metadata = ProjectMetadata(
            template="simple-python-1",
            path="lib-core",
        )
        assert metadata.dependencies == []


class TestEnvironmentMetadata:
    """Tests for EnvironmentMetadata model."""

    def test_valid_environment_metadata(self) -> None:
        """Test creating a valid EnvironmentMetadata."""
        metadata = EnvironmentMetadata(
            python_version="3.12",
            use_spack=True,
            use_mise=False,
        )
        assert metadata.python_version == "3.12"
        assert metadata.use_spack is True
        assert metadata.use_mise is False

    def test_environment_metadata_defaults(self) -> None:
        """Test EnvironmentMetadata default values."""
        metadata = EnvironmentMetadata()
        assert metadata.python_version == "3.12"
        assert metadata.use_spack is False
        assert metadata.use_mise is True


class TestMonorepoMetadata:
    """Tests for MonorepoMetadata model."""

    def test_valid_monorepo_metadata(self) -> None:
        """Test creating a valid MonorepoMetadata."""
        metadata = MonorepoMetadata(
            name="my-monorepo",
            projects={
                "lib-core": ProjectMetadata(
                    template="simple-python-1",
                    path="lib-core",
                ),
            },
        )
        assert metadata.name == "my-monorepo"
        assert metadata.version == "1.0"
        assert metadata.created_with == "cookiecutters-monorepo-builder"
        assert "lib-core" in metadata.projects

    def test_monorepo_metadata_from_config(
        self, sample_monorepo_config: MonorepoConfig
    ) -> None:
        """Test creating MonorepoMetadata from MonorepoConfig."""
        metadata = MonorepoMetadata.from_config(sample_monorepo_config)

        assert metadata.name == "my-monorepo"
        assert len(metadata.projects) == 2
        assert "lib-core" in metadata.projects
        assert "app-main" in metadata.projects

        lib_core = metadata.projects["lib-core"]
        assert lib_core.template == "simple-python-1"
        assert lib_core.path == "lib-core"
        assert lib_core.dependencies == []

        app_main = metadata.projects["app-main"]
        assert app_main.template == "mcp-server-python"
        assert app_main.dependencies == ["lib-core"]

        assert metadata.environment.python_version == "3.12"
        assert metadata.environment.use_spack is False
        assert metadata.environment.use_mise is True

    def test_monorepo_metadata_with_template_source(self) -> None:
        """Test creating MonorepoMetadata with template_source field."""
        template_source = TemplateSourceConfig(
            type="local",
            path="/home/user/Cookiecutters/templates",
        )
        metadata = MonorepoMetadata(
            name="my-monorepo",
            template_source=template_source,
            projects={},
        )
        assert metadata.template_source is not None
        assert metadata.template_source.type == "local"
        assert metadata.template_source.path == "/home/user/Cookiecutters/templates"

    def test_monorepo_metadata_without_template_source(self) -> None:
        """Test creating MonorepoMetadata without template_source (backward compat)."""
        metadata = MonorepoMetadata(
            name="my-monorepo",
            projects={},
        )
        assert metadata.template_source is None

    def test_monorepo_metadata_version_1_1_with_template_source(self) -> None:
        """Test that version 1.1 is used when template_source is present."""
        template_source = TemplateSourceConfig(
            type="git",
            url="https://github.com/user/Cookiecutters.git",
        )
        metadata = MonorepoMetadata(
            version="1.1",
            name="my-monorepo",
            template_source=template_source,
            projects={},
        )
        assert metadata.version == "1.1"


class TestTemplateSourceConfig:
    """Tests for TemplateSourceConfig model."""

    def test_valid_local_source(self) -> None:
        """Test creating a valid local template source."""
        source = TemplateSourceConfig(
            type="local",
            path="/home/user/Cookiecutters/templates",
        )
        assert source.type == "local"
        assert source.path == "/home/user/Cookiecutters/templates"
        assert source.url is None
        assert source.checkout is None

    def test_valid_git_source(self) -> None:
        """Test creating a valid Git template source."""
        source = TemplateSourceConfig(
            type="git",
            url="https://github.com/user/Cookiecutters.git",
            checkout="main",
        )
        assert source.type == "git"
        assert source.url == "https://github.com/user/Cookiecutters.git"
        assert source.checkout == "main"
        assert source.path is None

    def test_valid_github_source(self) -> None:
        """Test creating a valid GitHub template source."""
        source = TemplateSourceConfig(
            type="github",
            url="https://github.com/user/Cookiecutters.git",
        )
        assert source.type == "github"
        assert source.url == "https://github.com/user/Cookiecutters.git"
        assert source.checkout is None

    def test_invalid_type(self) -> None:
        """Test that invalid source types are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            TemplateSourceConfig(
                type="invalid",  # type: ignore[arg-type]
                path="/some/path",
            )
        assert "type" in str(exc_info.value).lower()

    def test_local_source_without_path(self) -> None:
        """Test that local source without path is allowed (validation at use time)."""
        # The model allows None for path, validation happens at resolution time
        source = TemplateSourceConfig(
            type="local",
        )
        assert source.type == "local"
        assert source.path is None

    def test_git_source_without_url(self) -> None:
        """Test that git source without url is allowed (validation at use time)."""
        # The model allows None for url, validation happens at resolution time
        source = TemplateSourceConfig(
            type="git",
        )
        assert source.type == "git"
        assert source.url is None

    def test_template_source_is_frozen(self) -> None:
        """Test that TemplateSourceConfig is immutable."""
        source = TemplateSourceConfig(
            type="local",
            path="/home/user/templates",
        )
        with pytest.raises(ValidationError):
            source.type = "git"  # type: ignore[misc]

    def test_template_source_with_all_fields(self) -> None:
        """Test creating TemplateSourceConfig with all fields."""
        source = TemplateSourceConfig(
            type="git",
            path="/local/cache/path",
            url="https://github.com/user/Cookiecutters.git",
            checkout="v1.0.0",
        )
        assert source.type == "git"
        assert source.path == "/local/cache/path"
        assert source.url == "https://github.com/user/Cookiecutters.git"
        assert source.checkout == "v1.0.0"
