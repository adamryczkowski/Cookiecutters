"""Unit tests for monorepo_builder.metadata.schema."""

from monorepo_builder.metadata.schema import (
    MONOREPO_METADATA_FILENAME,
    SCHEMA_VERSION,
    EnvironmentMetadata,
    MonorepoMetadata,
    ProjectMetadata,
    TemplateSourceConfig,
)


class TestSchemaConstants:
    """Tests for schema constants."""

    def test_schema_version(self) -> None:
        """Test that schema version is defined as 1.1 (includes template_source)."""
        assert SCHEMA_VERSION == "1.1"

    def test_metadata_filename(self) -> None:
        """Test that metadata filename is defined."""
        assert MONOREPO_METADATA_FILENAME == ".monorepo.yaml"


class TestSchemaReexports:
    """Tests for schema model re-exports."""

    def test_monorepo_metadata_reexported(self) -> None:
        """Test that MonorepoMetadata is re-exported."""
        metadata = MonorepoMetadata(name="test")
        assert metadata.name == "test"
        # Default version is still 1.0 for backward compatibility
        assert metadata.version == "1.0"

    def test_template_source_config_reexported(self) -> None:
        """Test that TemplateSourceConfig is re-exported."""
        source = TemplateSourceConfig(
            type="local",
            path="/home/user/templates",
        )
        assert source.type == "local"
        assert source.path == "/home/user/templates"

    def test_project_metadata_reexported(self) -> None:
        """Test that ProjectMetadata is re-exported."""
        project = ProjectMetadata(
            template="simple-python-1",
            path="lib",
        )
        assert project.template == "simple-python-1"
        assert project.path == "lib"

    def test_environment_metadata_reexported(self) -> None:
        """Test that EnvironmentMetadata is re-exported."""
        env = EnvironmentMetadata()
        assert env.python_version == "3.12"
        assert env.use_mise is True
