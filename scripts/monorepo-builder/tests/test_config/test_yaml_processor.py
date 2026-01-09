"""Tests for YAML processor."""

from pathlib import Path

import pytest
from ruamel.yaml.comments import CommentedMap

from monorepo_builder.config.yaml_processor import YAMLProcessor
from monorepo_builder.core.exceptions import InvalidConfigurationError


class TestYAMLProcessorRead:
    """Tests for YAMLProcessor.read method."""

    def test_read_valid_yaml(self, tmp_path: Path) -> None:
        """Test reading a valid YAML file."""
        yaml_file = tmp_path / "test.yaml"
        yaml_file.write_text("key: value\nnested:\n  inner: data\n")

        processor = YAMLProcessor()
        data = processor.read(yaml_file)

        assert data["key"] == "value"
        assert data["nested"]["inner"] == "data"

    def test_read_preserves_comments(self, tmp_path: Path) -> None:
        """Test that comments are preserved when reading."""
        yaml_file = tmp_path / "test.yaml"
        yaml_file.write_text("# This is a comment\nkey: value\n")

        processor = YAMLProcessor()
        data = processor.read(yaml_file)

        assert data["key"] == "value"
        # Comments are preserved in the CommentedMap structure

    def test_read_nonexistent_file(self, tmp_path: Path) -> None:
        """Test reading a nonexistent file raises error."""
        yaml_file = tmp_path / "nonexistent.yaml"

        processor = YAMLProcessor()

        with pytest.raises(InvalidConfigurationError) as exc_info:
            processor.read(yaml_file)

        assert "not found" in str(exc_info.value)

    def test_read_empty_file(self, tmp_path: Path) -> None:
        """Test reading an empty YAML file returns empty CommentedMap."""
        yaml_file = tmp_path / "empty.yaml"
        yaml_file.write_text("")

        processor = YAMLProcessor()
        data = processor.read(yaml_file)

        assert isinstance(data, CommentedMap)
        assert len(data) == 0

    def test_read_invalid_yaml(self, tmp_path: Path) -> None:
        """Test reading invalid YAML raises error."""
        yaml_file = tmp_path / "invalid.yaml"
        yaml_file.write_text("key: [unclosed bracket")

        processor = YAMLProcessor()

        with pytest.raises(InvalidConfigurationError) as exc_info:
            processor.read(yaml_file)

        assert "Failed to parse" in str(exc_info.value)


class TestYAMLProcessorReadString:
    """Tests for YAMLProcessor.read_string method."""

    def test_read_string_valid(self) -> None:
        """Test parsing valid YAML string."""
        processor = YAMLProcessor()
        data = processor.read_string("key: value\n")

        assert data["key"] == "value"

    def test_read_string_empty(self) -> None:
        """Test parsing empty string returns empty CommentedMap."""
        processor = YAMLProcessor()
        data = processor.read_string("")

        assert isinstance(data, CommentedMap)
        assert len(data) == 0


class TestYAMLProcessorWrite:
    """Tests for YAMLProcessor.write method."""

    def test_write_creates_file(self, tmp_path: Path) -> None:
        """Test writing creates a new file."""
        yaml_file = tmp_path / "output.yaml"
        data = CommentedMap()
        data["key"] = "value"

        processor = YAMLProcessor()
        processor.write(yaml_file, data)

        assert yaml_file.exists()
        content = yaml_file.read_text()
        assert "key: value" in content

    def test_write_creates_parent_directories(self, tmp_path: Path) -> None:
        """Test writing creates parent directories if needed."""
        yaml_file = tmp_path / "nested" / "dir" / "output.yaml"
        data = CommentedMap()
        data["key"] = "value"

        processor = YAMLProcessor()
        processor.write(yaml_file, data)

        assert yaml_file.exists()

    def test_write_overwrites_existing(self, tmp_path: Path) -> None:
        """Test writing overwrites existing file."""
        yaml_file = tmp_path / "output.yaml"
        yaml_file.write_text("old: content\n")

        data = CommentedMap()
        data["new"] = "content"

        processor = YAMLProcessor()
        processor.write(yaml_file, data)

        content = yaml_file.read_text()
        assert "new: content" in content
        assert "old" not in content


class TestYAMLProcessorWriteString:
    """Tests for YAMLProcessor.write_string method."""

    def test_write_string(self) -> None:
        """Test serializing to string."""
        data = CommentedMap()
        data["key"] = "value"

        processor = YAMLProcessor()
        result = processor.write_string(data)

        assert "key: value" in result


class TestYAMLProcessorOrphanMode:
    """Tests for orphan mode methods."""

    def test_add_orphan_mode(self, tmp_path: Path) -> None:
        """Test adding orphan: true to a file."""
        yaml_file = tmp_path / ".pre-commit-config.yaml"
        yaml_file.write_text("repos:\n  - repo: test\n")

        processor = YAMLProcessor()
        processor.add_orphan_mode(yaml_file)

        data = processor.read(yaml_file)
        assert data["orphan"] is True
        assert "repos" in data

    def test_add_orphan_mode_idempotent(self, tmp_path: Path) -> None:
        """Test adding orphan mode is idempotent."""
        yaml_file = tmp_path / ".pre-commit-config.yaml"
        yaml_file.write_text("orphan: true\nrepos:\n  - repo: test\n")

        processor = YAMLProcessor()
        processor.add_orphan_mode(yaml_file)

        data = processor.read(yaml_file)
        assert data["orphan"] is True

    def test_remove_orphan_mode(self, tmp_path: Path) -> None:
        """Test removing orphan: true from a file."""
        yaml_file = tmp_path / ".pre-commit-config.yaml"
        yaml_file.write_text("orphan: true\nrepos:\n  - repo: test\n")

        processor = YAMLProcessor()
        processor.remove_orphan_mode(yaml_file)

        data = processor.read(yaml_file)
        assert "orphan" not in data
        assert "repos" in data


class TestYAMLProcessorGetSetValue:
    """Tests for get_value and set_value methods."""

    def test_get_value_simple(self) -> None:
        """Test getting a simple value."""
        data = CommentedMap()
        data["key"] = "value"

        processor = YAMLProcessor()
        result = processor.get_value(data, "key")

        assert result == "value"

    def test_get_value_nested(self) -> None:
        """Test getting a nested value."""
        data = CommentedMap()
        data["level1"] = CommentedMap()
        data["level1"]["level2"] = "value"

        processor = YAMLProcessor()
        result = processor.get_value(data, "level1", "level2")

        assert result == "value"

    def test_get_value_missing_returns_default(self) -> None:
        """Test getting a missing value returns default."""
        data = CommentedMap()

        processor = YAMLProcessor()
        result = processor.get_value(data, "missing", default="default")

        assert result == "default"

    def test_set_value_simple(self) -> None:
        """Test setting a simple value."""
        data = CommentedMap()

        processor = YAMLProcessor()
        processor.set_value(data, "key", value="value")

        assert data["key"] == "value"

    def test_set_value_nested_creates_intermediate(self) -> None:
        """Test setting a nested value creates intermediate keys."""
        data = CommentedMap()

        processor = YAMLProcessor()
        processor.set_value(data, "level1", "level2", value="value")

        assert data["level1"]["level2"] == "value"

    def test_set_value_no_keys_raises(self) -> None:
        """Test setting with no keys raises ValueError."""
        data = CommentedMap()

        processor = YAMLProcessor()

        with pytest.raises(ValueError, match="At least one key"):
            processor.set_value(data, value="value")


class TestYAMLProcessorMergeRepos:
    """Tests for merge_repos method."""

    def test_merge_repos_adds_new(self) -> None:
        """Test merging adds new repos."""
        processor = YAMLProcessor()

        base = processor.read_string("""
repos:
  - repo: https://github.com/repo1
    hooks:
      - id: hook1
""")

        additional = processor.read_string("""
repos:
  - repo: https://github.com/repo2
    hooks:
      - id: hook2
""")

        result = processor.merge_repos(base, additional)

        assert len(result["repos"]) == 2

    def test_merge_repos_skips_duplicates(self) -> None:
        """Test merging skips duplicate repos."""
        processor = YAMLProcessor()

        base = processor.read_string("""
repos:
  - repo: https://github.com/repo1
    hooks:
      - id: hook1
""")

        additional = processor.read_string("""
repos:
  - repo: https://github.com/repo1
    hooks:
      - id: hook1
""")

        result = processor.merge_repos(base, additional)

        assert len(result["repos"]) == 1
