"""Tests for the parser module."""

from pathlib import Path

import pytest

from spack_version_discovery.parser import MetafileParser, MetafileParseError


class TestMetafileParser:
    """Tests for MetafileParser class."""

    def test_parse_string_minimal(self, minimal_metafile_content: str) -> None:
        """Test parsing minimal metafile content."""
        parser = MetafileParser()
        metafile = parser.parse_string(minimal_metafile_content)

        assert metafile.template.name == "minimal"
        assert "python" in metafile.tools
        assert metafile.tools["python"].version_constraint == ">=3.10"

    def test_parse_string_full(self, sample_metafile_content: str) -> None:
        """Test parsing full metafile content."""
        parser = MetafileParser()
        metafile = parser.parse_string(sample_metafile_content)

        assert metafile.template.name == "test-template"
        assert metafile.template.version == "1.0.0"
        assert metafile.template.description == "A test template"
        assert len(metafile.tools) == 3
        assert "python" in metafile.tools
        assert "cmake" in metafile.tools
        assert "ninja" in metafile.tools

    def test_parse_file(self, sample_metafile: Path) -> None:
        """Test parsing metafile from file."""
        parser = MetafileParser()
        metafile = parser.parse_file(sample_metafile)

        assert metafile.template.name == "test-template"
        assert metafile.template.version == "1.0.0"

    def test_parse_file_not_found(self, tmp_path: Path) -> None:
        """Test parsing non-existent file raises error."""
        parser = MetafileParser()
        non_existent = tmp_path / "non-existent.toml"

        with pytest.raises(FileNotFoundError):
            parser.parse_file(non_existent)

    def test_parse_dict(self) -> None:
        """Test parsing from dictionary."""
        parser = MetafileParser()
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
        metafile = parser.parse_dict(data)

        assert metafile.template.name == "dict-template"
        assert metafile.template.version == "2.0.0"
        assert "python" in metafile.tools
        assert metafile.tools["python"].version_constraint == ">=3.11"

    def test_parse_tool_required_default(self) -> None:
        """Test that tools are required by default."""
        parser = MetafileParser()
        content = """
[template]
name = "test"

[tools.python]
version = ">=3.10"
"""
        metafile = parser.parse_string(content)
        assert metafile.tools["python"].required is True

    def test_parse_tool_not_required(self) -> None:
        """Test parsing optional tool."""
        parser = MetafileParser()
        content = """
[template]
name = "test"

[tools.cmake]
version = ">=3.20"
required = false
"""
        metafile = parser.parse_string(content)
        assert metafile.tools["cmake"].required is False

    def test_parse_tool_with_spack_package(self) -> None:
        """Test parsing tool with custom spack package name."""
        parser = MetafileParser()
        content = """
[template]
name = "test"

[tools.python3]
version = ">=3.10"
spack_package = "python"
"""
        metafile = parser.parse_string(content)
        assert metafile.tools["python3"].spack_package == "python"

    def test_parse_tool_with_variants(self) -> None:
        """Test parsing tool with variants."""
        parser = MetafileParser()
        content = """
[template]
name = "test"

[tools.cmake]
version = ">=3.20"

[tools.cmake.variants]
ownlibs = true
qt = false
"""
        metafile = parser.parse_string(content)
        assert metafile.tools["cmake"].variants == {"ownlibs": True, "qt": False}

    def test_parse_tool_prefer_installed(self) -> None:
        """Test parsing prefer_installed option."""
        parser = MetafileParser()
        content = """
[template]
name = "test"

[tools.python]
version = ">=3.10"
prefer_installed = false
"""
        metafile = parser.parse_string(content)
        assert metafile.tools["python"].prefer_installed is False

    def test_parse_invalid_toml(self) -> None:
        """Test parsing invalid TOML raises error."""
        parser = MetafileParser()
        content = "invalid [ toml content"

        with pytest.raises(MetafileParseError):
            parser.parse_string(content)

    def test_parse_missing_template_section(self) -> None:
        """Test parsing without template section raises error."""
        parser = MetafileParser()
        content = """
[tools.python]
version = ">=3.10"
"""
        with pytest.raises(
            MetafileParseError, match="Missing required 'template' section"
        ):
            parser.parse_string(content)

    def test_parse_missing_template_name(self) -> None:
        """Test parsing without template name raises error."""
        parser = MetafileParser()
        content = """
[template]
version = "1.0.0"

[tools.python]
version = ">=3.10"
"""
        with pytest.raises(
            MetafileParseError, match="Missing required 'template.name' field"
        ):
            parser.parse_string(content)

    def test_parse_empty_tools(self) -> None:
        """Test parsing with no tools section."""
        parser = MetafileParser()
        content = """
[template]
name = "empty-tools"
"""
        metafile = parser.parse_string(content)
        assert metafile.tools == {}

    def test_parse_tool_without_version(self) -> None:
        """Test parsing tool without version uses empty constraint."""
        parser = MetafileParser()
        content = """
[template]
name = "test"

[tools.python]
required = true
"""
        # This should work - version_constraint has a default
        metafile = parser.parse_string(content)
        assert metafile.tools["python"].version_constraint == ""

    def test_parse_simple_version_string(self) -> None:
        """Test parsing tool with simple version string."""
        parser = MetafileParser()
        content = """
[template]
name = "test"

[tools]
python = ">=3.10"
cmake = ">=3.20"
"""
        metafile = parser.parse_string(content)
        assert metafile.tools["python"].version_constraint == ">=3.10"
        assert metafile.tools["cmake"].version_constraint == ">=3.20"
