"""Tests for shared_file_manager module."""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar

import pytest
from cookiecutter_hooks.shared_file_manager import (
    CopyResult,
    SharedFileManager,
)


class ConcreteFileManager(SharedFileManager):
    """Concrete implementation for testing the abstract base class."""

    AVAILABLE_FILES: ClassVar[dict[str, str]] = {
        "test-script.sh": "A test script",
        "another-file.txt": "Another test file",
    }

    def __init__(
        self,
        project_root: Path,
        source_dir: Path | None = None,
    ) -> None:
        # Set default source dir BEFORE calling super().__init__
        # because get_default_source_dir() is called during parent init
        self._project_root_for_default = project_root
        super().__init__(project_root, source_dir)

    def get_default_source_dir(self) -> Path:
        return self._project_root_for_default / "default-source"

    def get_available_files(self) -> dict[str, str]:
        return self.AVAILABLE_FILES


@pytest.fixture
def temp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory."""
    project = tmp_path / "test-project"
    project.mkdir()
    return project


@pytest.fixture
def temp_source(tmp_path: Path) -> Path:
    """Create a temporary source directory with sample files."""
    source_dir = tmp_path / "source"
    source_dir.mkdir()

    # Create sample files
    (source_dir / "test-script.sh").write_text("#!/bin/bash\necho 'test'\n")
    (source_dir / "another-file.txt").write_text("Some content\n")

    return source_dir


class TestCopyResult:
    """Tests for CopyResult dataclass."""

    def test_success_when_no_errors(self) -> None:
        """Test that success is True when no errors."""
        result = CopyResult(
            copied=[Path("/some/path")],
            skipped=[],
            errors=[],
        )
        assert result.success is True

    def test_not_success_when_errors(self) -> None:
        """Test that success is False when errors exist."""
        result = CopyResult(
            copied=[],
            skipped=[],
            errors=["Some error occurred"],
        )
        assert result.success is False

    def test_success_with_skipped_files(self) -> None:
        """Test that success is True even with skipped files."""
        result = CopyResult(
            copied=[Path("/some/path")],
            skipped=["skipped-file.txt"],
            errors=[],
        )
        assert result.success is True


class TestSharedFileManager:
    """Tests for SharedFileManager abstract base class."""

    def test_init_creates_manager(self, temp_project: Path, temp_source: Path) -> None:
        """Test that manager initializes correctly."""
        manager = ConcreteFileManager(temp_project, temp_source)
        assert manager._project_root == temp_project
        assert manager._source_dir == temp_source
        assert manager.copied_files == []
        assert manager.errors == []

    def test_init_uses_default_source_when_none(self, temp_project: Path) -> None:
        """Test that manager uses default source when none provided."""
        manager = ConcreteFileManager(temp_project)
        assert manager._source_dir == temp_project / "default-source"

    def test_copy_single_file(self, temp_project: Path, temp_source: Path) -> None:
        """Test copying a single file to correct location."""
        manager = ConcreteFileManager(temp_project, temp_source)

        result = manager.copy_file("test-script.sh", "scripts")

        assert result is True
        target_path = temp_project / "scripts" / "test-script.sh"
        assert target_path.exists()
        assert target_path.read_text() == "#!/bin/bash\necho 'test'\n"
        assert target_path in manager.copied_files

    def test_copy_multiple_files(self, temp_project: Path, temp_source: Path) -> None:
        """Test copying multiple files at once."""
        manager = ConcreteFileManager(temp_project, temp_source)

        result = manager.copy_files(
            ["test-script.sh", "another-file.txt"],
            "scripts",
        )

        assert result.success is True
        assert len(result.copied) == 2
        assert (temp_project / "scripts" / "test-script.sh").exists()
        assert (temp_project / "scripts" / "another-file.txt").exists()
        assert len(result.errors) == 0

    def test_missing_file_error(self, temp_project: Path, temp_source: Path) -> None:
        """Test graceful error handling for unknown file."""
        manager = ConcreteFileManager(temp_project, temp_source)

        result = manager.copy_file("nonexistent.sh", "scripts")

        assert result is False
        assert len(manager.errors) == 1
        assert "not found" in manager.errors[0].lower()

    def test_missing_file_in_batch(self, temp_project: Path, temp_source: Path) -> None:
        """Test that missing file in batch is recorded as error."""
        manager = ConcreteFileManager(temp_project, temp_source)

        result = manager.copy_files(
            ["test-script.sh", "nonexistent.sh"],
            "scripts",
        )

        assert result.success is False
        assert len(result.copied) == 1
        assert len(result.errors) == 1
        assert "nonexistent.sh" in result.errors[0]

    def test_permission_handling(self, temp_project: Path, temp_source: Path) -> None:
        """Test handling of permission errors."""
        manager = ConcreteFileManager(temp_project, temp_source)

        # Create a read-only directory to trigger permission error
        readonly_dir = temp_project / "readonly"
        readonly_dir.mkdir()
        readonly_dir.chmod(0o444)

        try:
            result = manager.copy_file("test-script.sh", "readonly/subdir")

            # Should fail gracefully
            assert result is False
            assert len(manager.errors) == 1
            assert (
                "permission" in manager.errors[0].lower() or "denied" in manager.errors[0].lower()
            )
        finally:
            # Restore permissions for cleanup
            readonly_dir.chmod(0o755)

    def test_custom_source_path(self, temp_project: Path, tmp_path: Path) -> None:
        """Test using a custom override source path."""
        # Create custom source with different content
        custom_source = tmp_path / "custom-source"
        custom_source.mkdir()
        (custom_source / "test-script.sh").write_text("#!/bin/bash\necho 'custom'\n")

        manager = ConcreteFileManager(temp_project, custom_source)

        result = manager.copy_file("test-script.sh", "scripts")

        assert result is True
        target_path = temp_project / "scripts" / "test-script.sh"
        assert target_path.read_text() == "#!/bin/bash\necho 'custom'\n"

    def test_creates_target_directory(self, temp_project: Path, temp_source: Path) -> None:
        """Test that target directory is created if it doesn't exist."""
        manager = ConcreteFileManager(temp_project, temp_source)

        # Nested directory that doesn't exist
        result = manager.copy_file("test-script.sh", "deep/nested/scripts")

        assert result is True
        assert (temp_project / "deep" / "nested" / "scripts" / "test-script.sh").exists()

    def test_copied_files_property_returns_copy(
        self, temp_project: Path, temp_source: Path
    ) -> None:
        """Test that copied_files returns a copy, not the internal list."""
        manager = ConcreteFileManager(temp_project, temp_source)
        manager.copy_file("test-script.sh", "scripts")

        files = manager.copied_files
        files.clear()  # Modify the returned list

        # Internal list should be unchanged
        assert len(manager.copied_files) == 1

    def test_errors_property_returns_copy(self, temp_project: Path, temp_source: Path) -> None:
        """Test that errors returns a copy, not the internal list."""
        manager = ConcreteFileManager(temp_project, temp_source)
        manager.copy_file("nonexistent.sh", "scripts")

        errors = manager.errors
        errors.clear()  # Modify the returned list

        # Internal list should be unchanged
        assert len(manager.errors) == 1

    def test_copy_files_returns_skipped_for_unavailable(
        self, temp_project: Path, temp_source: Path
    ) -> None:
        """Test that copy_files returns skipped list for unavailable files."""
        manager = ConcreteFileManager(temp_project, temp_source)

        # Request a file that's not in AVAILABLE_FILES
        result = manager.copy_files(["unknown-file.sh"], "scripts")

        assert result.success is False
        assert len(result.errors) == 1
