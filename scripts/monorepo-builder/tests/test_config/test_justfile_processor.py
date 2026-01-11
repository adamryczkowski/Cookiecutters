"""Tests for Justfile processor."""

from pathlib import Path

import pytest

from monorepo_builder.config.justfile_processor import JustfileProcessor
from monorepo_builder.core.exceptions import InvalidConfigurationError
from monorepo_builder.core.models import (
    EnvironmentConfig,
    MonorepoConfig,
    SubprojectConfig,
)


class TestJustfileProcessorRead:
    """Tests for JustfileProcessor.read method."""

    def test_read_valid_justfile(self, tmp_path: Path) -> None:
        """Test reading a valid justfile."""
        justfile = tmp_path / "justfile"
        justfile.write_text('set shell := ["bash", "-c"]\n\nhelp:\n    just --list\n')

        processor = JustfileProcessor()
        content = processor.read(justfile)

        assert "set shell" in content
        assert "help:" in content

    def test_read_nonexistent_file(self, tmp_path: Path) -> None:
        """Test reading a nonexistent file raises error."""
        justfile = tmp_path / "justfile"

        processor = JustfileProcessor()

        with pytest.raises(InvalidConfigurationError) as exc_info:
            processor.read(justfile)

        assert "not found" in str(exc_info.value)


class TestJustfileProcessorWrite:
    """Tests for JustfileProcessor.write method."""

    def test_write_creates_file(self, tmp_path: Path) -> None:
        """Test writing creates a new file."""
        justfile = tmp_path / "justfile"
        content = "help:\n    just --list\n"

        processor = JustfileProcessor()
        processor.write(justfile, content)

        assert justfile.exists()
        assert justfile.read_text() == content

    def test_write_creates_parent_directories(self, tmp_path: Path) -> None:
        """Test writing creates parent directories if needed."""
        justfile = tmp_path / "nested" / "dir" / "justfile"
        content = "help:\n    just --list\n"

        processor = JustfileProcessor()
        processor.write(justfile, content)

        assert justfile.exists()


class TestJustfileProcessorGetModules:
    """Tests for JustfileProcessor.get_modules method."""

    def test_get_modules_simple(self) -> None:
        """Test getting simple module declarations."""
        content = """\
set shell := ["bash", "-c"]

mod lib-core
mod app-main
mod docs

help:
    just --list
"""
        processor = JustfileProcessor()
        modules = processor.get_modules(content)

        assert modules == ["lib-core", "app-main", "docs"]

    def test_get_modules_with_paths(self) -> None:
        """Test getting modules with explicit paths."""
        content = """
mod lib-core 'libs/core'
mod app-main

help:
    just --list
"""
        processor = JustfileProcessor()
        modules = processor.get_modules(content)

        assert modules == ["lib-core", "app-main"]

    def test_get_modules_empty(self) -> None:
        """Test getting modules from file with no modules."""
        content = """
help:
    just --list
"""
        processor = JustfileProcessor()
        modules = processor.get_modules(content)

        assert modules == []


class TestJustfileProcessorGetImports:
    """Tests for JustfileProcessor.get_imports method."""

    def test_get_imports(self) -> None:
        """Test getting import statements."""
        content = """
set shell := ["bash", "-c"]

import 'scripts/common.just'
import 'scripts/utils.just'

help:
    just --list
"""
        processor = JustfileProcessor()
        imports = processor.get_imports(content)

        assert imports == ["scripts/common.just", "scripts/utils.just"]

    def test_get_imports_double_quotes(self) -> None:
        """Test getting imports with double quotes."""
        content = """
import "scripts/common.just"

help:
    just --list
"""
        processor = JustfileProcessor()
        imports = processor.get_imports(content)

        assert imports == ["scripts/common.just"]

    def test_get_imports_empty(self) -> None:
        """Test getting imports from file with no imports."""
        content = """
help:
    just --list
"""
        processor = JustfileProcessor()
        imports = processor.get_imports(content)

        assert imports == []


class TestJustfileProcessorAddModule:
    """Tests for JustfileProcessor.add_module method."""

    def test_add_module_to_content(self) -> None:
        """Test adding a module to content."""
        content = """set shell := ["bash", "-c"]

mod existing

help:
    just --list
"""
        processor = JustfileProcessor()
        result = processor.add_module_to_content(content, "new-module")

        assert "mod new-module" in result
        assert "mod existing" in result

    def test_add_module_with_path(self) -> None:
        """Test adding a module with explicit path."""
        content = """set shell := ["bash", "-c"]

help:
    just --list
"""
        processor = JustfileProcessor()
        result = processor.add_module_to_content(content, "my-module", "path/to/module")

        assert "mod my-module 'path/to/module'" in result

    def test_add_module_idempotent(self) -> None:
        """Test adding an existing module is idempotent."""
        content = """set shell := ["bash", "-c"]

mod existing

help:
    just --list
"""
        processor = JustfileProcessor()
        result = processor.add_module_to_content(content, "existing")

        # Should only have one occurrence
        assert result.count("mod existing") == 1

    def test_add_module_to_file(self, tmp_path: Path) -> None:
        """Test adding a module to a file."""
        justfile = tmp_path / "justfile"
        justfile.write_text('set shell := ["bash", "-c"]\n\nhelp:\n    just --list\n')

        processor = JustfileProcessor()
        processor.add_module(justfile, "new-module")

        content = justfile.read_text()
        assert "mod new-module" in content


class TestJustfileProcessorRemoveModule:
    """Tests for JustfileProcessor.remove_module method."""

    def test_remove_module_from_content(self) -> None:
        """Test removing a module from content."""
        content = """\
set shell := ["bash", "-c"]

mod to-remove
mod keep-this

help:
    just --list
"""
        processor = JustfileProcessor()
        result = processor.remove_module_from_content(content, "to-remove")

        assert "mod to-remove" not in result
        assert "mod keep-this" in result

    def test_remove_module_from_file(self, tmp_path: Path) -> None:
        """Test removing a module from a file."""
        justfile = tmp_path / "justfile"
        justfile.write_text("mod to-remove\nmod keep-this\n\nhelp:\n    just --list\n")

        processor = JustfileProcessor()
        processor.remove_module(justfile, "to-remove")

        content = justfile.read_text()
        assert "mod to-remove" not in content
        assert "mod keep-this" in content


class TestJustfileProcessorAddImport:
    """Tests for JustfileProcessor.add_import method."""

    def test_add_import_to_content(self) -> None:
        """Test adding an import to content."""
        content = """set shell := ["bash", "-c"]

import 'existing.just'

help:
    just --list
"""
        processor = JustfileProcessor()
        result = processor.add_import_to_content(content, "new.just")

        assert "import 'new.just'" in result
        assert "import 'existing.just'" in result

    def test_add_import_idempotent(self) -> None:
        """Test adding an existing import is idempotent."""
        content = """set shell := ["bash", "-c"]

import 'existing.just'

help:
    just --list
"""
        processor = JustfileProcessor()
        result = processor.add_import_to_content(content, "existing.just")

        # Should only have one occurrence
        assert result.count("import 'existing.just'") == 1

    def test_add_import_to_file(self, tmp_path: Path) -> None:
        """Test adding an import to a file."""
        justfile = tmp_path / "justfile"
        justfile.write_text('set shell := ["bash", "-c"]\n\nhelp:\n    just --list\n')

        processor = JustfileProcessor()
        processor.add_import(justfile, "scripts/common.just")

        content = justfile.read_text()
        assert "import 'scripts/common.just'" in content


class TestJustfileProcessorRemoveImport:
    """Tests for JustfileProcessor.remove_import method."""

    def test_remove_import_from_content(self) -> None:
        """Test removing an import from content."""
        content = """set shell := ["bash", "-c"]

import 'to-remove.just'
import 'keep-this.just'

help:
    just --list
"""
        processor = JustfileProcessor()
        result = processor.remove_import_from_content(content, "to-remove.just")

        assert "import 'to-remove.just'" not in result
        assert "import 'keep-this.just'" in result


class TestJustfileProcessorGenerateRootJustfile:
    """Tests for JustfileProcessor.generate_root_justfile method."""

    def test_generate_root_justfile(self) -> None:
        """Test generating a root justfile."""
        config = MonorepoConfig(
            name="my-monorepo",
            path=Path("/tmp/my-monorepo"),
            subprojects=[
                SubprojectConfig(
                    name="lib-core",
                    template="simple-python-1",
                    path=Path("lib-core"),
                ),
                SubprojectConfig(
                    name="app-main",
                    template="mcp-server-python",
                    path=Path("app-main"),
                    dependencies=["lib-core"],
                ),
            ],
            environment=EnvironmentConfig(),
        )

        processor = JustfileProcessor()
        result = processor.generate_root_justfile(config)

        # Check for expected content
        assert 'set shell := ["bash", "-euo", "pipefail", "-c"]' in result
        assert "import 'scripts/common.just'" in result
        assert "mod lib-core" in result
        assert "mod app-main" in result
        assert "setup:" in result
        assert "test:" in result
        assert "validate:" in result
        assert "clean:" in result
        assert "_get-ordered-projects:" in result

    def test_generate_root_justfile_empty_subprojects(self) -> None:
        """Test generating root justfile with no subprojects."""
        config = MonorepoConfig(
            name="empty-monorepo",
            path=Path("/tmp/empty-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(),
        )

        processor = JustfileProcessor()
        result = processor.generate_root_justfile(config)

        # Should still have basic structure
        assert "set shell" in result
        assert "setup:" in result

    def test_generate_root_justfile_with_mise(self) -> None:
        """Test generating root justfile with mise enabled."""
        config = MonorepoConfig(
            name="mise-monorepo",
            path=Path("/tmp/mise-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(use_mise=True, use_spack=False),
        )

        processor = JustfileProcessor()
        result = processor.generate_root_justfile(config)

        # Should include mise setup recipe
        assert "setup-env:" in result
        assert "_setup-mise:" in result
        assert "mise install" in result
        # Should not include spack setup
        assert "_setup-spack:" not in result

    def test_generate_root_justfile_with_spack(self) -> None:
        """Test generating root justfile with Spack enabled."""
        config = MonorepoConfig(
            name="spack-monorepo",
            path=Path("/tmp/spack-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(use_mise=False, use_spack=True),
        )

        processor = JustfileProcessor()
        result = processor.generate_root_justfile(config)

        # Should include spack setup recipe
        assert "setup-env:" in result
        assert "_setup-spack:" in result
        assert "spack install" in result
        # Should not include mise setup
        assert "_setup-mise:" not in result

    def test_generate_root_justfile_with_both_tools(self) -> None:
        """Test generating root justfile with both Spack and mise enabled."""
        config = MonorepoConfig(
            name="full-monorepo",
            path=Path("/tmp/full-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(use_mise=True, use_spack=True),
        )

        processor = JustfileProcessor()
        result = processor.generate_root_justfile(config)

        # Should include both setup recipes
        assert "setup-env:" in result
        assert "_setup-spack:" in result
        assert "_setup-mise:" in result
        assert "spack install" in result
        assert "mise install" in result

    def test_generate_root_justfile_no_tools(self) -> None:
        """Test generating root justfile with no environment tools."""
        config = MonorepoConfig(
            name="no-tools-monorepo",
            path=Path("/tmp/no-tools-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(use_mise=False, use_spack=False),
        )

        processor = JustfileProcessor()
        result = processor.generate_root_justfile(config)

        # Should still have setup-env but with no-op message
        assert "setup-env:" in result
        assert "No environment tools configured" in result
        assert "_setup-spack:" not in result
        assert "_setup-mise:" not in result

    def test_setup_depends_on_setup_env(self) -> None:
        """Test that setup recipe depends on setup-env."""
        config = MonorepoConfig(
            name="test-monorepo",
            path=Path("/tmp/test-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(use_mise=True),
        )

        processor = JustfileProcessor()
        result = processor.generate_root_justfile(config)

        # setup should depend on setup-env
        assert "setup: setup-env" in result


class TestJustfileProcessorAddSubprojectRecipe:
    """Tests for add-subproject recipe in generated justfile."""

    def test_generate_root_justfile_includes_add_subproject_recipe(self) -> None:
        """Test that generated root justfile includes add-subproject recipe."""
        config = MonorepoConfig(
            name="my-monorepo",
            path=Path("/tmp/my-monorepo"),
            subprojects=[
                SubprojectConfig(
                    name="lib-core",
                    template="simple-python-1",
                    path=Path("lib-core"),
                ),
            ],
            environment=EnvironmentConfig(),
        )

        processor = JustfileProcessor()
        result = processor.generate_root_justfile(config)

        assert "add-subproject:" in result

    def test_add_subproject_recipe_invokes_monorepo_builder(self) -> None:
        """Test that add-subproject recipe invokes monorepo-builder add."""
        config = MonorepoConfig(
            name="my-monorepo",
            path=Path("/tmp/my-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(),
        )

        processor = JustfileProcessor()
        result = processor.generate_root_justfile(config)

        # Should invoke monorepo-builder add command
        assert "monorepo-builder add" in result

    def test_add_subproject_recipe_has_docstring(self) -> None:
        """Test that add-subproject recipe has a descriptive comment."""
        config = MonorepoConfig(
            name="my-monorepo",
            path=Path("/tmp/my-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(),
        )

        processor = JustfileProcessor()
        result = processor.generate_root_justfile(config)

        # Should have a comment describing the recipe
        assert "Add a new subproject" in result

    def test_add_subproject_recipe_handles_missing_monorepo_builder(self) -> None:
        """Test that add-subproject recipe handles missing monorepo-builder gracefully."""
        config = MonorepoConfig(
            name="my-monorepo",
            path=Path("/tmp/my-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(),
        )

        processor = JustfileProcessor()
        result = processor.generate_root_justfile(config)

        # Should check if monorepo-builder is available
        assert "command -v monorepo-builder" in result or "pipx run" in result


class TestJustfileProcessorGenerateCommonJust:
    """Tests for JustfileProcessor.generate_common_just method."""

    def test_generate_common_just(self) -> None:
        """Test generating common.just file."""
        processor = JustfileProcessor()
        result = processor.generate_common_just()

        # Check for expected content
        assert "command-exists" in result
        assert "section-header" in result
