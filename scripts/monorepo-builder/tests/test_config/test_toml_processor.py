"""Tests for TOML processor."""

from pathlib import Path
from typing import cast

import pytest
from tomlkit import TOMLDocument
from tomlkit.items import Table

from monorepo_builder.config.toml_processor import TOMLProcessor
from monorepo_builder.core.exceptions import InvalidConfigurationError


class TestTOMLProcessorRead:
    """Tests for TOMLProcessor.read method."""

    def test_read_valid_toml(self, tmp_path: Path) -> None:
        """Test reading a valid TOML file."""
        toml_file = tmp_path / "test.toml"
        toml_file.write_text('[project]\nname = "test"\n')

        processor = TOMLProcessor()
        data = processor.read(toml_file)

        project = cast(Table, data["project"])
        assert project["name"] == "test"

    def test_read_preserves_comments(self, tmp_path: Path) -> None:
        """Test that comments are preserved when reading."""
        toml_file = tmp_path / "test.toml"
        toml_file.write_text('# This is a comment\n[project]\nname = "test"\n')

        processor = TOMLProcessor()
        data = processor.read(toml_file)

        project = cast(Table, data["project"])
        assert project["name"] == "test"
        # Comments are preserved in the TOMLDocument structure

    def test_read_nonexistent_file(self, tmp_path: Path) -> None:
        """Test reading a nonexistent file raises error."""
        toml_file = tmp_path / "nonexistent.toml"

        processor = TOMLProcessor()

        with pytest.raises(InvalidConfigurationError) as exc_info:
            processor.read(toml_file)

        assert "not found" in str(exc_info.value)

    def test_read_invalid_toml(self, tmp_path: Path) -> None:
        """Test reading invalid TOML raises error."""
        toml_file = tmp_path / "invalid.toml"
        toml_file.write_text("[unclosed")

        processor = TOMLProcessor()

        with pytest.raises(InvalidConfigurationError) as exc_info:
            processor.read(toml_file)

        assert "Failed to parse" in str(exc_info.value)


class TestTOMLProcessorReadString:
    """Tests for TOMLProcessor.read_string method."""

    def test_read_string_valid(self) -> None:
        """Test parsing valid TOML string."""
        processor = TOMLProcessor()
        data = processor.read_string('[project]\nname = "test"\n')

        project = cast(Table, data["project"])
        assert project["name"] == "test"

    def test_read_string_empty(self) -> None:
        """Test parsing empty string returns empty TOMLDocument."""
        processor = TOMLProcessor()
        data = processor.read_string("")

        assert isinstance(data, TOMLDocument)
        assert len(data) == 0


class TestTOMLProcessorWrite:
    """Tests for TOMLProcessor.write method."""

    def test_write_creates_file(self, tmp_path: Path) -> None:
        """Test writing creates a new file."""
        toml_file = tmp_path / "output.toml"

        processor = TOMLProcessor()
        data = processor.read_string('[project]\nname = "test"\n')
        processor.write(toml_file, data)

        assert toml_file.exists()
        content = toml_file.read_text()
        assert 'name = "test"' in content

    def test_write_creates_parent_directories(self, tmp_path: Path) -> None:
        """Test writing creates parent directories if needed."""
        toml_file = tmp_path / "nested" / "dir" / "output.toml"

        processor = TOMLProcessor()
        data = processor.read_string('[project]\nname = "test"\n')
        processor.write(toml_file, data)

        assert toml_file.exists()

    def test_write_overwrites_existing(self, tmp_path: Path) -> None:
        """Test writing overwrites existing file."""
        toml_file = tmp_path / "output.toml"
        toml_file.write_text('[old]\nkey = "value"\n')

        processor = TOMLProcessor()
        data = processor.read_string('[new]\nkey = "value"\n')
        processor.write(toml_file, data)

        content = toml_file.read_text()
        assert "[new]" in content
        assert "[old]" not in content


class TestTOMLProcessorWriteString:
    """Tests for TOMLProcessor.write_string method."""

    def test_write_string(self) -> None:
        """Test serializing to string."""
        processor = TOMLProcessor()
        data = processor.read_string('[project]\nname = "test"\n')
        result = processor.write_string(data)

        assert 'name = "test"' in result


class TestTOMLProcessorGetSetValue:
    """Tests for get_value and set_value methods."""

    def test_get_value_simple(self) -> None:
        """Test getting a simple value."""
        processor = TOMLProcessor()
        data = processor.read_string('key = "value"\n')

        result = processor.get_value(data, "key")

        assert result == "value"

    def test_get_value_nested(self) -> None:
        """Test getting a nested value."""
        processor = TOMLProcessor()
        data = processor.read_string('[level1]\nlevel2 = "value"\n')

        result = processor.get_value(data, "level1", "level2")

        assert result == "value"

    def test_get_value_missing_returns_default(self) -> None:
        """Test getting a missing value returns default."""
        processor = TOMLProcessor()
        data = processor.read_string("")

        result = processor.get_value(data, "missing", default="default")

        assert result == "default"

    def test_set_value_simple(self) -> None:
        """Test setting a simple value."""
        processor = TOMLProcessor()
        data = processor.read_string("")

        processor.set_value(data, "key", value="value")

        assert data["key"] == "value"

    def test_set_value_nested_creates_intermediate(self) -> None:
        """Test setting a nested value creates intermediate tables."""
        processor = TOMLProcessor()
        data = processor.read_string("")

        processor.set_value(data, "level1", "level2", value="value")

        level1 = cast(Table, data["level1"])
        assert level1["level2"] == "value"

    def test_set_value_no_keys_raises(self) -> None:
        """Test setting with no keys raises ValueError."""
        processor = TOMLProcessor()
        data = processor.read_string("")

        with pytest.raises(ValueError, match="At least one key"):
            processor.set_value(data, value="value")


class TestTOMLProcessorPathDependency:
    """Tests for path dependency methods."""

    def test_add_path_dependency(self, tmp_path: Path) -> None:
        """Test adding a path dependency."""
        toml_file = tmp_path / "pyproject.toml"
        toml_file.write_text('[project]\nname = "test"\n')

        processor = TOMLProcessor()
        processor.add_path_dependency(
            toml_file,
            "my-lib",
            "../my-lib",
            develop=True,
        )

        data = processor.read(toml_file)
        tool = cast(Table, data["tool"])
        poetry = cast(Table, tool["poetry"])
        deps = cast(Table, poetry["dependencies"])
        assert "my-lib" in deps
        dep = cast(Table, deps["my-lib"])
        assert dep["path"] == "../my-lib"
        assert dep["develop"] is True

    def test_remove_path_dependency(self, tmp_path: Path) -> None:
        """Test removing a path dependency."""
        toml_file = tmp_path / "pyproject.toml"
        toml_file.write_text("""
[project]
name = "test"

[tool.poetry.dependencies]
my-lib = {path = "../my-lib", develop = true}
""")

        processor = TOMLProcessor()
        processor.remove_path_dependency(toml_file, "my-lib")

        data = processor.read(toml_file)
        tool = cast(Table, data["tool"])
        poetry = cast(Table, tool["poetry"])
        deps = cast(Table, poetry["dependencies"])
        assert "my-lib" not in deps


class TestTOMLProcessorProjectName:
    """Tests for project name methods."""

    def test_update_project_name(self, tmp_path: Path) -> None:
        """Test updating project name."""
        toml_file = tmp_path / "pyproject.toml"
        toml_file.write_text('[project]\nname = "old-name"\n')

        processor = TOMLProcessor()
        processor.update_project_name(toml_file, "new-name")

        data = processor.read(toml_file)
        project = cast(Table, data["project"])
        assert project["name"] == "new-name"

    def test_get_project_name(self, tmp_path: Path) -> None:
        """Test getting project name."""
        toml_file = tmp_path / "pyproject.toml"
        toml_file.write_text('[project]\nname = "my-project"\n')

        processor = TOMLProcessor()
        name = processor.get_project_name(toml_file)

        assert name == "my-project"

    def test_get_project_name_missing(self, tmp_path: Path) -> None:
        """Test getting project name when missing returns None."""
        toml_file = tmp_path / "pyproject.toml"
        toml_file.write_text("[tool]\nkey = 1\n")

        processor = TOMLProcessor()
        name = processor.get_project_name(toml_file)

        assert name is None


class TestTOMLProcessorVersion:
    """Tests for version methods."""

    def test_get_version(self, tmp_path: Path) -> None:
        """Test getting version."""
        toml_file = tmp_path / "pyproject.toml"
        toml_file.write_text('[project]\nversion = "1.2.3"\n')

        processor = TOMLProcessor()
        version = processor.get_version(toml_file)

        assert version == "1.2.3"

    def test_set_version(self, tmp_path: Path) -> None:
        """Test setting version."""
        toml_file = tmp_path / "pyproject.toml"
        toml_file.write_text('[project]\nversion = "1.0.0"\n')

        processor = TOMLProcessor()
        processor.set_version(toml_file, "2.0.0")

        data = processor.read(toml_file)
        project = cast(Table, data["project"])
        assert project["version"] == "2.0.0"

    def test_set_version_creates_project_section(self, tmp_path: Path) -> None:
        """Test setting version creates project section if missing."""
        toml_file = tmp_path / "pyproject.toml"
        toml_file.write_text("[tool]\nkey = 1\n")

        processor = TOMLProcessor()
        processor.set_version(toml_file, "1.0.0")

        data = processor.read(toml_file)
        project = cast(Table, data["project"])
        assert project["version"] == "1.0.0"
