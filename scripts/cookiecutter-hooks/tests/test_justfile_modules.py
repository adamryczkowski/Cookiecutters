"""Tests for justfile_modules module."""

from __future__ import annotations

from pathlib import Path

import pytest
from cookiecutter_hooks.justfile_modules import (
    JustfileModuleManager,
    get_modules_for_template,
)


@pytest.fixture
def temp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory."""
    return tmp_path / "test-project"


@pytest.fixture
def temp_modules(tmp_path: Path) -> Path:
    """Create a temporary modules source directory with sample modules."""
    modules_dir = tmp_path / "modules"
    modules_dir.mkdir()

    # Create sample modules
    (modules_dir / "common.just").write_text("# Common module\ninstall-pipx:\n    echo 'test'\n")
    (modules_dir / "prek-hooks.just").write_text(
        "# Prek hooks module\ninstall-prek:\n    echo 'test'\n"
    )
    (modules_dir / "python-poetry.just").write_text(
        "# Python module\ninstall-poetry:\n    echo 'test'\n"
    )

    return modules_dir


class TestJustfileModuleManager:
    """Tests for JustfileModuleManager class."""

    def test_init_creates_manager(self, temp_project: Path, temp_modules: Path) -> None:
        """Test that manager initializes correctly."""
        manager = JustfileModuleManager(temp_project, temp_modules)
        assert manager.project_root == temp_project
        assert manager.copied_modules == []
        assert manager.errors == []

    def test_modules_dir_property(self, temp_project: Path, temp_modules: Path) -> None:
        """Test that modules_dir returns correct path."""
        manager = JustfileModuleManager(temp_project, temp_modules)
        assert manager.modules_dir == temp_project / ".justfile-modules"

    def test_module_exists(self, temp_project: Path, temp_modules: Path) -> None:
        """Test module_exists method."""
        manager = JustfileModuleManager(temp_project, temp_modules)
        assert manager.module_exists("common") is True
        assert manager.module_exists("nonexistent") is False

    def test_get_module_path(self, temp_project: Path, temp_modules: Path) -> None:
        """Test get_module_path method."""
        manager = JustfileModuleManager(temp_project, temp_modules)
        path = manager.get_module_path("common")
        assert path == temp_modules / "common.just"

    def test_copy_modules_creates_directory(self, temp_project: Path, temp_modules: Path) -> None:
        """Test that copy_modules creates the target directory."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        messages = manager.copy_modules(["common"])

        assert manager.modules_dir.exists()
        assert any("Created directory" in msg for msg in messages)

    def test_copy_modules_copies_files(self, temp_project: Path, temp_modules: Path) -> None:
        """Test that copy_modules copies module files."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        messages = manager.copy_modules(["common", "prek-hooks"])

        assert (manager.modules_dir / "common.just").exists()
        assert (manager.modules_dir / "prek-hooks.just").exists()
        assert manager.copied_modules == ["common", "prek-hooks"]
        assert any("Copied module: common.just" in msg for msg in messages)

    def test_copy_modules_handles_missing_module(
        self, temp_project: Path, temp_modules: Path
    ) -> None:
        """Test that copy_modules handles missing modules gracefully."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        _messages = manager.copy_modules(["nonexistent"])

        assert "nonexistent" not in manager.copied_modules
        assert len(manager.errors) == 1
        assert "Module not found" in manager.errors[0]

    def test_generate_imports_required(self, temp_project: Path, temp_modules: Path) -> None:
        """Test generate_imports with required modules."""
        manager = JustfileModuleManager(temp_project, temp_modules)

        imports = manager.generate_imports(["common", "prek-hooks"])

        assert "import '.justfile-modules/common.just'" in imports
        assert "import '.justfile-modules/prek-hooks.just'" in imports
        assert "import?" not in imports

    def test_generate_imports_optional(self, temp_project: Path, temp_modules: Path) -> None:
        """Test generate_imports with optional modules."""
        manager = JustfileModuleManager(temp_project, temp_modules)

        imports = manager.generate_imports(
            ["common"],
            optional=["spack-env"],
        )

        assert "import '.justfile-modules/common.just'" in imports
        assert "import? '.justfile-modules/spack-env.just'" in imports

    def test_generate_imports_mixed(self, temp_project: Path, temp_modules: Path) -> None:
        """Test generate_imports with mixed required and optional."""
        manager = JustfileModuleManager(temp_project, temp_modules)

        imports = manager.generate_imports(
            ["common", "spack-env"],
            optional=["spack-env"],
        )

        assert "import '.justfile-modules/common.just'" in imports
        assert "import? '.justfile-modules/spack-env.just'" in imports

    def test_inline_module(self, temp_project: Path, temp_modules: Path) -> None:
        """Test inline_module reads module content."""
        manager = JustfileModuleManager(temp_project, temp_modules)

        content = manager.inline_module("common")

        assert content is not None
        assert "# Common module" in content

    def test_inline_module_missing(self, temp_project: Path, temp_modules: Path) -> None:
        """Test inline_module returns None for missing module."""
        manager = JustfileModuleManager(temp_project, temp_modules)

        content = manager.inline_module("nonexistent")

        assert content is None

    def test_get_summary_empty(self, temp_project: Path, temp_modules: Path) -> None:
        """Test get_summary with no operations."""
        manager = JustfileModuleManager(temp_project, temp_modules)

        summary = manager.get_summary()

        assert summary == []

    def test_get_summary_with_operations(self, temp_project: Path, temp_modules: Path) -> None:
        """Test get_summary after operations."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)
        manager.copy_modules(["common", "nonexistent"])

        summary = manager.get_summary()

        assert any("1 module" in msg for msg in summary)
        assert any("1 error" in msg for msg in summary)


class TestGetModulesForTemplate:
    """Tests for get_modules_for_template function."""

    def test_python_template(self) -> None:
        """Test modules for Python template."""
        required, optional = get_modules_for_template("python")

        assert "common" in required
        assert "prek-hooks" in required
        assert "python-poetry" in required
        assert "spack-env" in optional
        assert "mamba-env" in optional

    def test_cpp_template(self) -> None:
        """Test modules for C++ template."""
        required, optional = get_modules_for_template("cpp")

        assert "common" in required
        assert "prek-hooks" in required
        assert "cpp-cmake" in required
        assert "spack-env" in required

    def test_rust_template(self) -> None:
        """Test modules for Rust template."""
        required, optional = get_modules_for_template("rust")

        assert "common" in required
        assert "prek-hooks" in required
        assert "rust-cargo" in required
        assert "spack-env" in optional
        assert "mise-env" in optional

    def test_bash_template(self) -> None:
        """Test modules for Bash template."""
        required, optional = get_modules_for_template("bash")

        assert "common" in required
        assert "prek-hooks" in required
        assert len(optional) == 0

    def test_unknown_template(self) -> None:
        """Test modules for unknown template type."""
        required, optional = get_modules_for_template("unknown")

        assert "common" in required
        assert "prek-hooks" in required
        assert len(optional) == 0


class TestJustfileModuleManagerSharedFileManagerIntegration:
    """Tests for SharedFileManager integration."""

    def test_extends_shared_file_manager(self, temp_project: Path, temp_modules: Path) -> None:
        """Test that JustfileModuleManager extends SharedFileManager."""
        from cookiecutter_hooks.shared_file_manager import SharedFileManager

        manager = JustfileModuleManager(temp_project, temp_modules)
        assert isinstance(manager, SharedFileManager)

    def test_get_default_source_dir(self, temp_project: Path) -> None:
        """Test get_default_source_dir returns the bundled modules directory."""
        manager = JustfileModuleManager(temp_project)
        # Should return a path ending with justfile-modules
        assert manager.get_default_source_dir().name == "justfile-modules"

    def test_get_available_files(self, temp_project: Path, temp_modules: Path) -> None:
        """Test get_available_files returns AVAILABLE_MODULES."""
        manager = JustfileModuleManager(temp_project, temp_modules)
        available = manager.get_available_files()
        assert "common" in available
        assert "prek-hooks" in available
        assert "python-poetry" in available

    def test_copy_module_single(self, temp_project: Path, temp_modules: Path) -> None:
        """Test copy_module copies a single module."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        success = manager.copy_module("common")

        assert success is True
        assert (manager.modules_dir / "common.just").exists()
        assert "common" in manager.copied_modules

    def test_copy_module_missing(self, temp_project: Path, temp_modules: Path) -> None:
        """Test copy_module returns False for missing module."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        success = manager.copy_module("nonexistent")

        assert success is False
        assert "nonexistent" not in manager.copied_modules
        assert len(manager.errors) > 0


class TestCopyModulesWithResult:
    """Tests for copy_modules_with_result method."""

    def test_returns_copy_result(self, temp_project: Path, temp_modules: Path) -> None:
        """Test that copy_modules_with_result returns a CopyResult."""
        from cookiecutter_hooks.shared_file_manager import CopyResult

        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        result = manager.copy_modules_with_result(["common"])

        assert isinstance(result, CopyResult)

    def test_success_property(self, temp_project: Path, temp_modules: Path) -> None:
        """Test CopyResult.success is True when no errors."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        result = manager.copy_modules_with_result(["common", "prek-hooks"])

        assert result.success is True
        assert len(result.copied) == 2
        assert len(result.errors) == 0

    def test_copies_multiple_modules(self, temp_project: Path, temp_modules: Path) -> None:
        """Test copying multiple modules."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        result = manager.copy_modules_with_result(["common", "prek-hooks"])

        assert len(result.copied) == 2
        assert (manager.modules_dir / "common.just").exists()
        assert (manager.modules_dir / "prek-hooks.just").exists()

    def test_handles_missing_module(self, temp_project: Path, temp_modules: Path) -> None:
        """Test that missing modules are reported in errors."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        result = manager.copy_modules_with_result(["nonexistent"])

        assert result.success is False
        assert len(result.errors) == 1
        assert "Module not found" in result.errors[0]

    def test_partial_success(self, temp_project: Path, temp_modules: Path) -> None:
        """Test partial success when some modules exist and some don't."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        result = manager.copy_modules_with_result(["common", "nonexistent"])

        assert result.success is False  # Has errors
        assert len(result.copied) == 1  # One succeeded
        assert len(result.errors) == 1  # One failed

    def test_creates_target_directory(self, temp_project: Path, temp_modules: Path) -> None:
        """Test that target directory is created if it doesn't exist."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        assert not manager.modules_dir.exists()

        result = manager.copy_modules_with_result(["common"])

        assert manager.modules_dir.exists()
        assert result.success is True

    def test_tracks_copied_files(self, temp_project: Path, temp_modules: Path) -> None:
        """Test that copied_files property is updated."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        manager.copy_modules_with_result(["common", "prek-hooks"])

        assert len(manager.copied_files) == 2
        assert len(manager.copied_modules) == 2

    def test_tracks_errors(self, temp_project: Path, temp_modules: Path) -> None:
        """Test that errors property is updated."""
        temp_project.mkdir(parents=True)
        manager = JustfileModuleManager(temp_project, temp_modules)

        manager.copy_modules_with_result(["nonexistent"])

        assert len(manager.errors) == 1
