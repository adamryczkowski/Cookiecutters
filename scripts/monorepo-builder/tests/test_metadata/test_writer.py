"""Unit tests for monorepo_builder.metadata.writer."""

from datetime import datetime
from pathlib import Path

import pytest

from monorepo_builder.core.exceptions import InvalidConfigurationError
from monorepo_builder.core.models import (
    EnvironmentConfig,
    MonorepoConfig,
    SubprojectConfig,
    TemplateSourceConfig,
)
from monorepo_builder.metadata.reader import MetadataReader
from monorepo_builder.metadata.schema import (
    MONOREPO_METADATA_FILENAME,
    EnvironmentMetadata,
    MonorepoMetadata,
    ProjectMetadata,
)
from monorepo_builder.metadata.writer import MetadataWriter


class TestMetadataWriter:
    """Tests for MetadataWriter class."""

    @pytest.fixture
    def writer(self) -> MetadataWriter:
        """Create a MetadataWriter instance."""
        return MetadataWriter()

    @pytest.fixture
    def reader(self) -> MetadataReader:
        """Create a MetadataReader instance for verification."""
        return MetadataReader()

    @pytest.fixture
    def sample_metadata(self) -> MonorepoMetadata:
        """Create sample MonorepoMetadata for testing."""
        return MonorepoMetadata(
            name="test-monorepo",
            created_at=datetime(2025, 1, 8, 12, 0, 0),
            projects={
                "lib-core": ProjectMetadata(
                    template="simple-python-1",
                    path="lib-core",
                    dependencies=[],
                ),
                "app-main": ProjectMetadata(
                    template="mcp-server-python",
                    path="app-main",
                    dependencies=["lib-core"],
                ),
            },
            environment=EnvironmentMetadata(
                python_version="3.12",
                use_spack=False,
                use_mise=True,
            ),
        )

    @pytest.fixture
    def sample_config(self) -> MonorepoConfig:
        """Create sample MonorepoConfig for testing."""
        return MonorepoConfig(
            name="config-monorepo",
            path=Path("/tmp/config-monorepo"),
            subprojects=[
                SubprojectConfig(
                    name="lib",
                    template="simple-python-1",
                    path=Path("lib"),
                    dependencies=[],
                ),
            ],
            environment=EnvironmentConfig(
                python_version="3.12",
                use_spack=False,
                use_mise=True,
            ),
        )

    def test_write_metadata(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test writing metadata to a file."""
        result_path = writer.write(tmp_path, sample_metadata)

        assert result_path == tmp_path / MONOREPO_METADATA_FILENAME
        assert result_path.exists()

        # Verify content by reading back
        read_metadata = reader.read(tmp_path)
        assert read_metadata.name == sample_metadata.name
        assert len(read_metadata.projects) == 2

    def test_write_creates_parent_directories(
        self,
        writer: MetadataWriter,
        tmp_path: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test that write creates parent directories if needed."""
        nested_path = tmp_path / "nested" / "monorepo"
        result_path = writer.write(nested_path, sample_metadata)

        assert result_path.exists()
        assert nested_path.exists()

    def test_write_from_config(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test writing metadata from a MonorepoConfig."""
        # Update config path to use tmp_path
        config = MonorepoConfig(
            name=sample_config.name,
            path=tmp_path,
            subprojects=sample_config.subprojects,
            environment=sample_config.environment,
        )

        result_path = writer.write_from_config(config)

        assert result_path.exists()

        read_metadata = reader.read(tmp_path)
        assert read_metadata.name == "config-monorepo"
        assert "lib" in read_metadata.projects

    def test_write_preserves_project_data(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test that project data is correctly preserved."""
        writer.write(tmp_path, sample_metadata)
        read_metadata = reader.read(tmp_path)

        lib_core = read_metadata.projects["lib-core"]
        assert lib_core.template == "simple-python-1"
        assert lib_core.path == "lib-core"
        assert lib_core.dependencies == []

        app_main = read_metadata.projects["app-main"]
        assert app_main.template == "mcp-server-python"
        assert app_main.dependencies == ["lib-core"]

    def test_write_preserves_environment(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test that environment configuration is preserved."""
        writer.write(tmp_path, sample_metadata)
        read_metadata = reader.read(tmp_path)

        assert read_metadata.environment.python_version == "3.12"
        assert read_metadata.environment.use_spack is False
        assert read_metadata.environment.use_mise is True

    def test_add_project(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test adding a project to existing metadata."""
        # First write initial metadata
        writer.write(tmp_path, sample_metadata)

        # Add a new project
        new_project = ProjectMetadata(
            template="bash",
            path="scripts",
            dependencies=[],
        )
        writer.add_project(tmp_path, "scripts", new_project)

        # Verify
        read_metadata = reader.read(tmp_path)
        assert len(read_metadata.projects) == 3
        assert "scripts" in read_metadata.projects
        assert read_metadata.projects["scripts"].template == "bash"

    def test_add_project_to_nonexistent_file(
        self,
        writer: MetadataWriter,
        tmp_path: Path,
    ) -> None:
        """Test adding a project when file doesn't exist."""
        new_project = ProjectMetadata(
            template="bash",
            path="scripts",
            dependencies=[],
        )

        with pytest.raises(InvalidConfigurationError):
            writer.add_project(tmp_path, "scripts", new_project)

    def test_remove_project(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test removing a project from metadata."""
        writer.write(tmp_path, sample_metadata)

        result = writer.remove_project(tmp_path, "lib-core")

        assert result is True
        read_metadata = reader.read(tmp_path)
        assert len(read_metadata.projects) == 1
        assert "lib-core" not in read_metadata.projects
        assert "app-main" in read_metadata.projects

    def test_remove_nonexistent_project(
        self,
        writer: MetadataWriter,
        tmp_path: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test removing a project that doesn't exist."""
        writer.write(tmp_path, sample_metadata)

        result = writer.remove_project(tmp_path, "nonexistent")

        assert result is False

    def test_remove_project_from_nonexistent_file(
        self,
        writer: MetadataWriter,
        tmp_path: Path,
    ) -> None:
        """Test removing a project when file doesn't exist."""
        with pytest.raises(InvalidConfigurationError):
            writer.remove_project(tmp_path, "any-project")

    def test_update_project(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test updating an existing project."""
        writer.write(tmp_path, sample_metadata)

        updated_project = ProjectMetadata(
            template="simple-python-1",
            path="lib-core-v2",
            dependencies=["new-dep"],
        )
        writer.update_project(tmp_path, "lib-core", updated_project)

        read_metadata = reader.read(tmp_path)
        lib_core = read_metadata.projects["lib-core"]
        assert lib_core.path == "lib-core-v2"
        assert lib_core.dependencies == ["new-dep"]

    def test_update_nonexistent_project(
        self,
        writer: MetadataWriter,
        tmp_path: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test updating a project that doesn't exist."""
        writer.write(tmp_path, sample_metadata)

        updated_project = ProjectMetadata(
            template="bash",
            path="scripts",
            dependencies=[],
        )

        with pytest.raises(InvalidConfigurationError) as exc_info:
            writer.update_project(tmp_path, "nonexistent", updated_project)
        assert "nonexistent" in str(exc_info.value)

    def test_write_includes_header_comment(
        self,
        writer: MetadataWriter,
        tmp_path: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test that written file includes header comment."""
        writer.write(tmp_path, sample_metadata)

        content = (tmp_path / MONOREPO_METADATA_FILENAME).read_text()
        assert "Monorepo configuration" in content
        assert "cookiecutters-monorepo-builder" in content

    def test_write_empty_projects(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
    ) -> None:
        """Test writing metadata with no projects."""
        metadata = MonorepoMetadata(
            name="empty-monorepo",
            projects={},
        )

        writer.write(tmp_path, metadata)

        read_metadata = reader.read(tmp_path)
        assert read_metadata.name == "empty-monorepo"
        assert read_metadata.projects == {}

    def test_write_overwrites_existing(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
    ) -> None:
        """Test that write overwrites existing file."""
        # Write first version
        metadata1 = MonorepoMetadata(
            name="first-version",
            projects={},
        )
        writer.write(tmp_path, metadata1)

        # Write second version
        metadata2 = MonorepoMetadata(
            name="second-version",
            projects={
                "new-project": ProjectMetadata(
                    template="bash",
                    path="new-project",
                ),
            },
        )
        writer.write(tmp_path, metadata2)

        # Verify second version
        read_metadata = reader.read(tmp_path)
        assert read_metadata.name == "second-version"
        assert "new-project" in read_metadata.projects

    def test_add_project_preserves_existing(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test that add_project preserves existing projects."""
        writer.write(tmp_path, sample_metadata)

        new_project = ProjectMetadata(
            template="bash",
            path="scripts",
            dependencies=[],
        )
        writer.add_project(tmp_path, "scripts", new_project)

        read_metadata = reader.read(tmp_path)

        # Original projects should still exist
        assert "lib-core" in read_metadata.projects
        assert "app-main" in read_metadata.projects
        # New project should be added
        assert "scripts" in read_metadata.projects

    def test_write_metadata_with_local_template_source(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
    ) -> None:
        """Test writing metadata with local template source."""
        template_source = TemplateSourceConfig(
            type="local",
            path="/home/user/Cookiecutters/templates",
        )
        metadata = MonorepoMetadata(
            name="test-monorepo",
            template_source=template_source,
            projects={},
        )

        writer.write(tmp_path, metadata)

        # Verify the file contains template_source
        content = (tmp_path / MONOREPO_METADATA_FILENAME).read_text()
        assert "template_source:" in content
        assert "type: local" in content
        assert "/home/user/Cookiecutters/templates" in content

        # Verify it can be read back
        read_metadata = reader.read(tmp_path)
        assert read_metadata.template_source is not None
        assert read_metadata.template_source.type == "local"
        assert (
            read_metadata.template_source.path == "/home/user/Cookiecutters/templates"
        )

    def test_write_metadata_with_git_template_source(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
    ) -> None:
        """Test writing metadata with Git template source."""
        template_source = TemplateSourceConfig(
            type="git",
            url="https://github.com/user/Cookiecutters.git",
            checkout="main",
        )
        metadata = MonorepoMetadata(
            version="1.1",
            name="test-monorepo",
            template_source=template_source,
            projects={},
        )

        writer.write(tmp_path, metadata)

        # Verify the file contains template_source
        content = (tmp_path / MONOREPO_METADATA_FILENAME).read_text()
        assert "template_source:" in content
        assert "type: git" in content
        assert "https://github.com/user/Cookiecutters.git" in content
        assert "checkout: main" in content

        # Verify it can be read back
        read_metadata = reader.read(tmp_path)
        assert read_metadata.template_source is not None
        assert read_metadata.template_source.type == "git"
        assert (
            read_metadata.template_source.url
            == "https://github.com/user/Cookiecutters.git"
        )
        assert read_metadata.template_source.checkout == "main"

    def test_write_metadata_without_template_source(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
    ) -> None:
        """Test writing metadata without template source (backward compat)."""
        metadata = MonorepoMetadata(
            name="test-monorepo",
            projects={},
        )

        writer.write(tmp_path, metadata)

        # Verify the file does NOT contain template_source
        content = (tmp_path / MONOREPO_METADATA_FILENAME).read_text()
        assert "template_source:" not in content

        # Verify it can be read back with None template_source
        read_metadata = reader.read(tmp_path)
        assert read_metadata.template_source is None

    def test_write_preserves_template_source_on_add_project(
        self,
        writer: MetadataWriter,
        reader: MetadataReader,
        tmp_path: Path,
    ) -> None:
        """Test that add_project preserves template_source."""
        template_source = TemplateSourceConfig(
            type="local",
            path="/home/user/Cookiecutters/templates",
        )
        metadata = MonorepoMetadata(
            name="test-monorepo",
            template_source=template_source,
            projects={
                "lib-core": ProjectMetadata(
                    template="simple-python-1",
                    path="lib-core",
                ),
            },
        )

        writer.write(tmp_path, metadata)

        # Add a new project
        new_project = ProjectMetadata(
            template="bash",
            path="scripts",
            dependencies=[],
        )
        writer.add_project(tmp_path, "scripts", new_project)

        # Verify template_source is preserved
        read_metadata = reader.read(tmp_path)
        assert read_metadata.template_source is not None
        assert read_metadata.template_source.type == "local"
        assert (
            read_metadata.template_source.path == "/home/user/Cookiecutters/templates"
        )
