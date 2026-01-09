"""Tests for Gitignore processor."""

from pathlib import Path

import pytest

from monorepo_builder.config.gitignore_processor import GitignoreProcessor
from monorepo_builder.core.exceptions import InvalidConfigurationError


class TestGitignoreProcessorRead:
    """Tests for GitignoreProcessor.read method."""

    def test_read_valid_gitignore(self, tmp_path: Path) -> None:
        """Test reading a valid .gitignore file."""
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("*.pyc\n__pycache__/\n.venv/\n")

        processor = GitignoreProcessor()
        content = processor.read(gitignore)

        assert "*.pyc" in content
        assert "__pycache__/" in content

    def test_read_nonexistent_file(self, tmp_path: Path) -> None:
        """Test reading a nonexistent file raises error."""
        gitignore = tmp_path / ".gitignore"

        processor = GitignoreProcessor()

        with pytest.raises(InvalidConfigurationError) as exc_info:
            processor.read(gitignore)

        assert "not found" in str(exc_info.value)


class TestGitignoreProcessorWrite:
    """Tests for GitignoreProcessor.write method."""

    def test_write_creates_file(self, tmp_path: Path) -> None:
        """Test writing creates a new file."""
        gitignore = tmp_path / ".gitignore"
        content = "*.pyc\n__pycache__/\n"

        processor = GitignoreProcessor()
        processor.write(gitignore, content)

        assert gitignore.exists()
        assert gitignore.read_text() == content

    def test_write_creates_parent_directories(self, tmp_path: Path) -> None:
        """Test writing creates parent directories if needed."""
        gitignore = tmp_path / "nested" / "dir" / ".gitignore"
        content = "*.pyc\n"

        processor = GitignoreProcessor()
        processor.write(gitignore, content)

        assert gitignore.exists()


class TestGitignoreProcessorParseSections:
    """Tests for GitignoreProcessor.parse_sections method."""

    def test_parse_sections_with_headers(self) -> None:
        """Test parsing sections with comment headers."""
        content = """# Python
*.pyc
__pycache__/

# Virtual environments
.venv/
venv/
"""
        processor = GitignoreProcessor()
        sections = processor.parse_sections(content)

        assert len(sections) == 2
        assert sections[0].header == "# Python"
        assert "*.pyc" in sections[0].patterns
        assert "__pycache__/" in sections[0].patterns
        assert sections[1].header == "# Virtual environments"
        assert ".venv/" in sections[1].patterns

    def test_parse_sections_without_headers(self) -> None:
        """Test parsing content without section headers."""
        content = """*.pyc
__pycache__/
.venv/
"""
        processor = GitignoreProcessor()
        sections = processor.parse_sections(content)

        assert len(sections) == 1
        assert sections[0].header is None
        assert "*.pyc" in sections[0].patterns

    def test_parse_sections_empty(self) -> None:
        """Test parsing empty content."""
        processor = GitignoreProcessor()
        sections = processor.parse_sections("")

        assert len(sections) == 0


class TestGitignoreProcessorGetPatterns:
    """Tests for GitignoreProcessor.get_patterns method."""

    def test_get_patterns(self) -> None:
        """Test extracting patterns from content."""
        content = """# Python
*.pyc
__pycache__/

# Virtual environments
.venv/
"""
        processor = GitignoreProcessor()
        patterns = processor.get_patterns(content)

        assert patterns == {"*.pyc", "__pycache__/", ".venv/"}

    def test_get_patterns_excludes_comments(self) -> None:
        """Test that comments are excluded from patterns."""
        content = """# This is a comment
*.pyc
# Another comment
.venv/
"""
        processor = GitignoreProcessor()
        patterns = processor.get_patterns(content)

        assert "# This is a comment" not in patterns
        assert "*.pyc" in patterns

    def test_get_patterns_empty(self) -> None:
        """Test getting patterns from empty content."""
        processor = GitignoreProcessor()
        patterns = processor.get_patterns("")

        assert patterns == set()


class TestGitignoreProcessorAddPattern:
    """Tests for GitignoreProcessor.add_pattern method."""

    def test_add_pattern_to_existing(self, tmp_path: Path) -> None:
        """Test adding a pattern to an existing file."""
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("*.pyc\n")

        processor = GitignoreProcessor()
        processor.add_pattern(gitignore, ".venv/")

        content = gitignore.read_text()
        assert "*.pyc" in content
        assert ".venv/" in content

    def test_add_pattern_to_new_file(self, tmp_path: Path) -> None:
        """Test adding a pattern to a new file."""
        gitignore = tmp_path / ".gitignore"

        processor = GitignoreProcessor()
        processor.add_pattern(gitignore, "*.pyc")

        assert gitignore.exists()
        content = gitignore.read_text()
        assert "*.pyc" in content

    def test_add_pattern_idempotent(self, tmp_path: Path) -> None:
        """Test adding an existing pattern is idempotent."""
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("*.pyc\n")

        processor = GitignoreProcessor()
        processor.add_pattern(gitignore, "*.pyc")

        content = gitignore.read_text()
        assert content.count("*.pyc") == 1


class TestGitignoreProcessorAddPatterns:
    """Tests for GitignoreProcessor.add_patterns method."""

    def test_add_patterns_with_header(self, tmp_path: Path) -> None:
        """Test adding multiple patterns with a section header."""
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("*.pyc\n")

        processor = GitignoreProcessor()
        processor.add_patterns(
            gitignore,
            [".venv/", "venv/"],
            section_header="# Virtual environments",
        )

        content = gitignore.read_text()
        assert "*.pyc" in content
        assert "# Virtual environments" in content
        assert ".venv/" in content
        assert "venv/" in content

    def test_add_patterns_skips_existing(self, tmp_path: Path) -> None:
        """Test that existing patterns are not duplicated."""
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("*.pyc\n.venv/\n")

        processor = GitignoreProcessor()
        processor.add_patterns(gitignore, [".venv/", "venv/"])

        content = gitignore.read_text()
        assert content.count(".venv/") == 1
        assert "venv/" in content

    def test_add_patterns_to_new_file(self, tmp_path: Path) -> None:
        """Test adding patterns to a new file."""
        gitignore = tmp_path / ".gitignore"

        processor = GitignoreProcessor()
        processor.add_patterns(
            gitignore,
            ["*.pyc", ".venv/"],
            section_header="# Python",
        )

        content = gitignore.read_text()
        assert "# Python" in content
        assert "*.pyc" in content
        assert ".venv/" in content


class TestGitignoreProcessorRemovePattern:
    """Tests for GitignoreProcessor.remove_pattern method."""

    def test_remove_pattern(self, tmp_path: Path) -> None:
        """Test removing a pattern from a file."""
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("*.pyc\n.venv/\n__pycache__/\n")

        processor = GitignoreProcessor()
        processor.remove_pattern(gitignore, ".venv/")

        content = gitignore.read_text()
        assert "*.pyc" in content
        assert ".venv/" not in content
        assert "__pycache__/" in content


class TestGitignoreProcessorMerge:
    """Tests for GitignoreProcessor.merge method."""

    def test_merge_adds_new_patterns(self) -> None:
        """Test merging adds new patterns."""
        base = """# Python
*.pyc
__pycache__/
"""
        additional = """# Virtual environments
.venv/
venv/
"""
        processor = GitignoreProcessor()
        result = processor.merge(base, additional)

        assert "*.pyc" in result
        assert "__pycache__/" in result
        assert ".venv/" in result
        assert "venv/" in result

    def test_merge_skips_duplicates(self) -> None:
        """Test merging skips duplicate patterns."""
        base = """*.pyc
.venv/
"""
        additional = """*.pyc
venv/
"""
        processor = GitignoreProcessor()
        result = processor.merge(base, additional)

        assert result.count("*.pyc") == 1
        assert ".venv/" in result
        assert "venv/" in result

    def test_merge_preserves_sections(self) -> None:
        """Test merging preserves section headers."""
        base = """# Python
*.pyc
"""
        additional = """# Virtual environments
.venv/
"""
        processor = GitignoreProcessor()
        result = processor.merge(base, additional)

        assert "# Python" in result
        assert "# Virtual environments" in result


class TestGitignoreProcessorMergeFiles:
    """Tests for GitignoreProcessor.merge_files method."""

    def test_merge_files(self, tmp_path: Path) -> None:
        """Test merging two files."""
        base_file = tmp_path / "base.gitignore"
        base_file.write_text("*.pyc\n")

        additional_file = tmp_path / "additional.gitignore"
        additional_file.write_text(".venv/\n")

        processor = GitignoreProcessor()
        result = processor.merge_files(base_file, additional_file)

        assert "*.pyc" in result
        assert ".venv/" in result


class TestGitignoreProcessorGenerateRootGitignore:
    """Tests for GitignoreProcessor.generate_root_gitignore method."""

    def test_generate_root_gitignore(self) -> None:
        """Test generating a root .gitignore."""
        processor = GitignoreProcessor()
        result = processor.generate_root_gitignore(["lib-core", "app-main"])

        # Check for expected content
        assert ".vscode/" in result
        assert ".idea/" in result
        assert ".DS_Store" in result
        assert "*.log" in result
        assert ".env" in result

    def test_generate_root_gitignore_empty_subprojects(self) -> None:
        """Test generating root .gitignore with no subprojects."""
        processor = GitignoreProcessor()
        result = processor.generate_root_gitignore([])

        # Should still have basic patterns
        assert ".vscode/" in result
