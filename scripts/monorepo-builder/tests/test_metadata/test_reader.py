"""Unit tests for monorepo_builder.metadata.reader."""

from pathlib import Path

import pytest

from monorepo_builder.core.exceptions import (
    InvalidConfigurationError,
    MonorepoNotFoundError,
)
from monorepo_builder.metadata.reader import MetadataReader
from monorepo_builder.metadata.schema import MONOREPO_METADATA_FILENAME


class TestMetadataReader:
    """Tests for MetadataReader class."""

    @pytest.fixture
    def reader(self) -> MetadataReader:
        """Create a MetadataReader instance."""
        return MetadataReader()

    @pytest.fixture
    def valid_metadata_content(self) -> str:
        """Return valid .monorepo.yaml content."""
        return """\
# Monorepo configuration
version: "1.0"
name: my-monorepo
created_with: cookiecutters-monorepo-builder
created_at: "2025-01-08T12:00:00"

projects:
  lib-core:
    template: simple-python-1
    path: lib-core
    dependencies: []

  app-main:
    template: mcp-server-python
    path: app-main
    dependencies:
      - lib-core

environment:
  python_version: "3.12"
  use_spack: false
  use_mise: true
"""

    @pytest.fixture
    def monorepo_dir(self, tmp_path: Path, valid_metadata_content: str) -> Path:
        """Create a temporary monorepo directory with metadata."""
        metadata_path = tmp_path / MONOREPO_METADATA_FILENAME
        metadata_path.write_text(valid_metadata_content)
        return tmp_path

    def test_read_valid_metadata(
        self, reader: MetadataReader, monorepo_dir: Path
    ) -> None:
        """Test reading a valid .monorepo.yaml file."""
        metadata = reader.read(monorepo_dir)

        assert metadata.name == "my-monorepo"
        assert metadata.version == "1.0"
        assert metadata.created_with == "cookiecutters-monorepo-builder"
        assert len(metadata.projects) == 2
        assert "lib-core" in metadata.projects
        assert "app-main" in metadata.projects

    def test_read_project_details(
        self, reader: MetadataReader, monorepo_dir: Path
    ) -> None:
        """Test that project details are correctly parsed."""
        metadata = reader.read(monorepo_dir)

        lib_core = metadata.projects["lib-core"]
        assert lib_core.template == "simple-python-1"
        assert lib_core.path == "lib-core"
        assert lib_core.dependencies == []

        app_main = metadata.projects["app-main"]
        assert app_main.template == "mcp-server-python"
        assert app_main.path == "app-main"
        assert app_main.dependencies == ["lib-core"]

    def test_read_environment_config(
        self, reader: MetadataReader, monorepo_dir: Path
    ) -> None:
        """Test that environment configuration is correctly parsed."""
        metadata = reader.read(monorepo_dir)

        assert metadata.environment.python_version == "3.12"
        assert metadata.environment.use_spack is False
        assert metadata.environment.use_mise is True

    def test_read_nonexistent_file(
        self, reader: MetadataReader, tmp_path: Path
    ) -> None:
        """Test reading from a directory without .monorepo.yaml."""
        with pytest.raises(MonorepoNotFoundError) as exc_info:
            reader.read(tmp_path)
        assert str(tmp_path) in str(exc_info.value)

    def test_read_invalid_yaml(self, reader: MetadataReader, tmp_path: Path) -> None:
        """Test reading an invalid YAML file."""
        metadata_path = tmp_path / MONOREPO_METADATA_FILENAME
        metadata_path.write_text("invalid: yaml: content: [")

        with pytest.raises(InvalidConfigurationError):
            reader.read(tmp_path)

    def test_read_minimal_metadata(
        self, reader: MetadataReader, tmp_path: Path
    ) -> None:
        """Test reading minimal .monorepo.yaml with defaults."""
        metadata_path = tmp_path / MONOREPO_METADATA_FILENAME
        metadata_path.write_text("name: minimal-monorepo\n")

        metadata = reader.read(tmp_path)

        assert metadata.name == "minimal-monorepo"
        assert metadata.version == "1.0"
        assert metadata.projects == {}
        assert metadata.environment.python_version == "3.12"

    def test_exists_true(self, reader: MetadataReader, monorepo_dir: Path) -> None:
        """Test exists returns True when file exists."""
        assert reader.exists(monorepo_dir) is True

    def test_exists_false(self, reader: MetadataReader, tmp_path: Path) -> None:
        """Test exists returns False when file doesn't exist."""
        assert reader.exists(tmp_path) is False

    def test_get_project_names(
        self, reader: MetadataReader, monorepo_dir: Path
    ) -> None:
        """Test getting project names from metadata."""
        names = reader.get_project_names(monorepo_dir)

        assert len(names) == 2
        assert "lib-core" in names
        assert "app-main" in names

    def test_get_project_existing(
        self, reader: MetadataReader, monorepo_dir: Path
    ) -> None:
        """Test getting an existing project."""
        project = reader.get_project(monorepo_dir, "lib-core")

        assert project is not None
        assert project.template == "simple-python-1"
        assert project.path == "lib-core"

    def test_get_project_nonexistent(
        self, reader: MetadataReader, monorepo_dir: Path
    ) -> None:
        """Test getting a non-existent project returns None."""
        project = reader.get_project(monorepo_dir, "nonexistent")
        assert project is None

    def test_read_with_iso_datetime(
        self, reader: MetadataReader, tmp_path: Path
    ) -> None:
        """Test reading metadata with ISO datetime format."""
        content = """\
name: test-monorepo
created_at: "2025-01-08T12:30:45+00:00"
"""
        metadata_path = tmp_path / MONOREPO_METADATA_FILENAME
        metadata_path.write_text(content)

        metadata = reader.read(tmp_path)

        assert metadata.name == "test-monorepo"
        assert metadata.created_at.year == 2025
        assert metadata.created_at.month == 1
        assert metadata.created_at.day == 8

    def test_read_with_z_suffix_datetime(
        self, reader: MetadataReader, tmp_path: Path
    ) -> None:
        """Test reading metadata with Z suffix datetime."""
        content = """\
name: test-monorepo
created_at: "2025-01-08T12:30:45Z"
"""
        metadata_path = tmp_path / MONOREPO_METADATA_FILENAME
        metadata_path.write_text(content)

        metadata = reader.read(tmp_path)

        assert metadata.name == "test-monorepo"
        assert metadata.created_at.year == 2025

    def test_read_empty_projects(self, reader: MetadataReader, tmp_path: Path) -> None:
        """Test reading metadata with empty projects section."""
        content = """\
name: empty-monorepo
projects: {}
"""
        metadata_path = tmp_path / MONOREPO_METADATA_FILENAME
        metadata_path.write_text(content)

        metadata = reader.read(tmp_path)

        assert metadata.name == "empty-monorepo"
        assert metadata.projects == {}

    def test_read_preserves_dependency_order(
        self, reader: MetadataReader, tmp_path: Path
    ) -> None:
        """Test that dependency order is preserved."""
        content = """\
name: test-monorepo
projects:
  app:
    template: mcp-server-python
    path: app
    dependencies:
      - lib-a
      - lib-b
      - lib-c
"""
        metadata_path = tmp_path / MONOREPO_METADATA_FILENAME
        metadata_path.write_text(content)

        metadata = reader.read(tmp_path)

        assert metadata.projects["app"].dependencies == ["lib-a", "lib-b", "lib-c"]

    def test_read_with_local_template_source(
        self, reader: MetadataReader, tmp_path: Path
    ) -> None:
        """Test reading metadata with local template source."""
        content = """\
name: test-monorepo
template_source:
  type: local
  path: /home/user/Cookiecutters/templates
projects: {}
"""
        metadata_path = tmp_path / MONOREPO_METADATA_FILENAME
        metadata_path.write_text(content)

        metadata = reader.read(tmp_path)

        assert metadata.template_source is not None
        assert metadata.template_source.type == "local"
        assert metadata.template_source.path == "/home/user/Cookiecutters/templates"
        assert metadata.template_source.url is None
        assert metadata.template_source.checkout is None

    def test_read_with_git_template_source(
        self, reader: MetadataReader, tmp_path: Path
    ) -> None:
        """Test reading metadata with Git template source."""
        content = """\
version: "1.1"
name: test-monorepo
template_source:
  type: git
  url: https://github.com/user/Cookiecutters.git
  checkout: main
projects: {}
"""
        metadata_path = tmp_path / MONOREPO_METADATA_FILENAME
        metadata_path.write_text(content)

        metadata = reader.read(tmp_path)

        assert metadata.version == "1.1"
        assert metadata.template_source is not None
        assert metadata.template_source.type == "git"
        assert (
            metadata.template_source.url == "https://github.com/user/Cookiecutters.git"
        )
        assert metadata.template_source.checkout == "main"
        assert metadata.template_source.path is None

    def test_read_without_template_source(
        self, reader: MetadataReader, tmp_path: Path
    ) -> None:
        """Test reading metadata without template source (backward compat)."""
        content = """\
name: test-monorepo
projects: {}
"""
        metadata_path = tmp_path / MONOREPO_METADATA_FILENAME
        metadata_path.write_text(content)

        metadata = reader.read(tmp_path)

        assert metadata.template_source is None

    def test_read_with_github_template_source(
        self, reader: MetadataReader, tmp_path: Path
    ) -> None:
        """Test reading metadata with GitHub template source."""
        content = """\
name: test-monorepo
template_source:
  type: github
  url: https://github.com/user/Cookiecutters.git
projects: {}
"""
        metadata_path = tmp_path / MONOREPO_METADATA_FILENAME
        metadata_path.write_text(content)

        metadata = reader.read(tmp_path)

        assert metadata.template_source is not None
        assert metadata.template_source.type == "github"
        assert (
            metadata.template_source.url == "https://github.com/user/Cookiecutters.git"
        )
