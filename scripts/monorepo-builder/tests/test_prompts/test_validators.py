"""Tests for input validators."""

from __future__ import annotations

from pathlib import Path


from monorepo_builder.prompts.validators import (
    validate_monorepo_name,
    validate_non_empty,
    validate_path_is_directory,
    validate_path_not_exists,
    validate_python_version,
    validate_subproject_name,
    validate_unique_name,
)


class TestValidateMonorepoName:
    """Tests for validate_monorepo_name."""

    def test_valid_simple_name(self) -> None:
        """Valid simple name returns True."""
        assert validate_monorepo_name("myproject") is True

    def test_valid_name_with_hyphens(self) -> None:
        """Valid name with hyphens returns True."""
        assert validate_monorepo_name("my-project") is True

    def test_valid_name_with_underscores(self) -> None:
        """Valid name with underscores returns True."""
        assert validate_monorepo_name("my_project") is True

    def test_valid_name_with_numbers(self) -> None:
        """Valid name with numbers returns True."""
        assert validate_monorepo_name("project123") is True

    def test_valid_mixed_name(self) -> None:
        """Valid name with mixed characters returns True."""
        assert validate_monorepo_name("my-project_v2") is True

    def test_empty_name_returns_error(self) -> None:
        """Empty name returns error message."""
        result = validate_monorepo_name("")
        assert isinstance(result, str)
        assert "empty" in result.lower()

    def test_uppercase_returns_error(self) -> None:
        """Uppercase letters return error message."""
        result = validate_monorepo_name("MyProject")
        assert isinstance(result, str)
        assert "lowercase" in result.lower()

    def test_starts_with_number_returns_error(self) -> None:
        """Name starting with number returns error message."""
        result = validate_monorepo_name("123project")
        assert isinstance(result, str)
        assert "letter" in result.lower()

    def test_starts_with_hyphen_returns_error(self) -> None:
        """Name starting with hyphen returns error message."""
        result = validate_monorepo_name("-project")
        assert isinstance(result, str)

    def test_special_characters_returns_error(self) -> None:
        """Name with special characters returns error message."""
        result = validate_monorepo_name("my.project")
        assert isinstance(result, str)


class TestValidateSubprojectName:
    """Tests for validate_subproject_name."""

    def test_valid_simple_name(self) -> None:
        """Valid simple name returns True."""
        assert validate_subproject_name("lib") is True

    def test_valid_name_with_hyphens(self) -> None:
        """Valid name with hyphens returns True."""
        assert validate_subproject_name("lib-core") is True

    def test_valid_name_with_underscores(self) -> None:
        """Valid name with underscores returns True."""
        assert validate_subproject_name("lib_core") is True

    def test_empty_name_returns_error(self) -> None:
        """Empty name returns error message."""
        result = validate_subproject_name("")
        assert isinstance(result, str)
        assert "empty" in result.lower()


class TestValidatePathNotExists:
    """Tests for validate_path_not_exists."""

    def test_nonexistent_path_returns_true(self, tmp_path: Path) -> None:
        """Non-existent path returns True."""
        path = tmp_path / "nonexistent"
        assert validate_path_not_exists(str(path)) is True

    def test_existing_file_returns_error(self, tmp_path: Path) -> None:
        """Existing file returns error message."""
        file_path = tmp_path / "existing.txt"
        file_path.touch()
        result = validate_path_not_exists(str(file_path))
        assert isinstance(result, str)
        assert "exists" in result.lower()

    def test_existing_directory_returns_error(self, tmp_path: Path) -> None:
        """Existing directory returns error message."""
        result = validate_path_not_exists(str(tmp_path))
        assert isinstance(result, str)
        assert "exists" in result.lower()

    def test_empty_path_returns_error(self) -> None:
        """Empty path returns error message."""
        result = validate_path_not_exists("")
        assert isinstance(result, str)
        assert "empty" in result.lower()


class TestValidatePathIsDirectory:
    """Tests for validate_path_is_directory."""

    def test_existing_directory_returns_true(self, tmp_path: Path) -> None:
        """Existing directory returns True."""
        assert validate_path_is_directory(str(tmp_path)) is True

    def test_nonexistent_path_returns_error(self, tmp_path: Path) -> None:
        """Non-existent path returns error message."""
        path = tmp_path / "nonexistent"
        result = validate_path_is_directory(str(path))
        assert isinstance(result, str)
        assert "not exist" in result.lower()

    def test_file_returns_error(self, tmp_path: Path) -> None:
        """File path returns error message."""
        file_path = tmp_path / "file.txt"
        file_path.touch()
        result = validate_path_is_directory(str(file_path))
        assert isinstance(result, str)
        assert "not a directory" in result.lower()

    def test_empty_path_returns_error(self) -> None:
        """Empty path returns error message."""
        result = validate_path_is_directory("")
        assert isinstance(result, str)
        assert "empty" in result.lower()


class TestValidatePythonVersion:
    """Tests for validate_python_version."""

    def test_valid_version_312(self) -> None:
        """Valid Python 3.12 returns True."""
        assert validate_python_version("3.12") is True

    def test_valid_version_311(self) -> None:
        """Valid Python 3.11 returns True."""
        assert validate_python_version("3.11") is True

    def test_valid_version_310(self) -> None:
        """Valid Python 3.10 returns True."""
        assert validate_python_version("3.10") is True

    def test_empty_version_returns_error(self) -> None:
        """Empty version returns error message."""
        result = validate_python_version("")
        assert isinstance(result, str)
        assert "empty" in result.lower()

    def test_invalid_format_returns_error(self) -> None:
        """Invalid format returns error message."""
        result = validate_python_version("3.12.1")
        assert isinstance(result, str)
        assert "format" in result.lower()

    def test_old_version_returns_error(self) -> None:
        """Python version < 3.10 returns error message."""
        result = validate_python_version("3.9")
        assert isinstance(result, str)
        assert "3.10" in result

    def test_python2_returns_error(self) -> None:
        """Python 2.x returns error message."""
        result = validate_python_version("2.7")
        assert isinstance(result, str)


class TestValidateUniqueName:
    """Tests for validate_unique_name."""

    def test_unique_name_returns_true(self) -> None:
        """Unique name returns True."""
        existing = {"lib-core", "app-main"}
        validator = validate_unique_name(existing)
        assert validator("lib-utils") is True

    def test_duplicate_name_returns_error(self) -> None:
        """Duplicate name returns error message."""
        existing = {"lib-core", "app-main"}
        validator = validate_unique_name(existing)
        result = validator("lib-core")
        assert isinstance(result, str)
        assert "already used" in result.lower()

    def test_empty_existing_set(self) -> None:
        """Empty existing set allows any valid name."""
        validator = validate_unique_name(set())
        assert validator("myproject") is True

    def test_invalid_name_format_returns_error(self) -> None:
        """Invalid name format returns error before uniqueness check."""
        existing = {"lib-core"}
        validator = validate_unique_name(existing)
        result = validator("Invalid-Name")
        assert isinstance(result, str)
        assert "lowercase" in result.lower()


class TestValidateNonEmpty:
    """Tests for validate_non_empty."""

    def test_non_empty_string_returns_true(self) -> None:
        """Non-empty string returns True."""
        assert validate_non_empty("hello") is True

    def test_empty_string_returns_error(self) -> None:
        """Empty string returns error message."""
        result = validate_non_empty("")
        assert isinstance(result, str)
        assert "empty" in result.lower()

    def test_whitespace_only_returns_error(self) -> None:
        """Whitespace-only string returns error message."""
        result = validate_non_empty("   ")
        assert isinstance(result, str)
        assert "empty" in result.lower()

    def test_string_with_whitespace_returns_true(self) -> None:
        """String with leading/trailing whitespace returns True."""
        assert validate_non_empty("  hello  ") is True
