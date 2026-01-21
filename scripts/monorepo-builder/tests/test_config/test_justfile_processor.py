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


class TestJustfileProcessorRecipeBlockHandling:
    """Tests for correct handling of multi-line recipe blocks.

    These tests verify that the processor correctly distinguishes between
    top-level justfile statements (mod, import, set) and similar-looking
    statements inside recipe blocks (e.g., Python's 'import yaml').
    """

    def test_add_module_ignores_python_imports_in_recipes(self) -> None:
        """Test that Python imports inside recipes are not confused with justfile imports."""
        content = """\
set shell := ["bash", "-c"]

import 'scripts/common.just'

mod existing

# Get ordered projects
_get-ordered-projects:
    #!/usr/bin/env python3
    import yaml
    from pathlib import Path

    config_path = Path('.monorepo.yaml')
    print('done')
"""
        processor = JustfileProcessor()
        result = processor.add_module_to_content(content, "new-module")

        # The new module should be added after 'mod existing', not after 'import yaml'
        lines = result.split("\n")
        mod_existing_idx = next(i for i, line in enumerate(lines) if line.strip() == "mod existing")
        mod_new_idx = next(i for i, line in enumerate(lines) if line.strip() == "mod new-module")

        # new-module should be right after existing
        assert mod_new_idx == mod_existing_idx + 1

        # And both should be before the recipe
        recipe_idx = next(i for i, line in enumerate(lines) if "_get-ordered-projects:" in line)
        assert mod_new_idx < recipe_idx

    def test_add_module_to_justfile_with_embedded_python_script(self) -> None:
        """Test adding module to a justfile that has Python script with imports."""
        # This is the exact scenario from the bug report
        content = """\
# Strict shell for all recipes
set shell := ["bash", "-euo", "pipefail", "-c"]

# Import shared recipes
import 'scripts/common.just'

# Declare subproject modules
mod lib-core

# Get projects in dependency order (topological sort)
[private]
_get-ordered-projects:
    #!/usr/bin/env python3
    import yaml
    from pathlib import Path

    config_path = Path('.monorepo.yaml')
    if not config_path.exists():
        print('')
        exit(0)

    with open(config_path) as f:
        config = yaml.safe_load(f)

    print(' '.join(config.get('projects', {}).keys()))
"""
        processor = JustfileProcessor()
        result = processor.add_module_to_content(content, "app-main")

        lines = result.split("\n")

        # Find the positions of key elements
        mod_lib_core_idx = next(i for i, line in enumerate(lines) if "mod lib-core" in line)
        mod_app_main_idx = next(i for i, line in enumerate(lines) if "mod app-main" in line)
        recipe_idx = next(i for i, line in enumerate(lines) if "_get-ordered-projects:" in line)
        python_import_idx = next(i for i, line in enumerate(lines) if "import yaml" in line)

        # app-main should be added right after lib-core
        assert mod_app_main_idx == mod_lib_core_idx + 1

        # Both modules should be before the recipe
        assert mod_app_main_idx < recipe_idx

        # The Python import should remain inside the recipe (after the recipe definition)
        assert python_import_idx > recipe_idx

    def test_add_import_ignores_python_imports_in_recipes(self) -> None:
        """Test that adding justfile imports doesn't get confused by Python imports."""
        content = """\
set shell := ["bash", "-c"]

import 'scripts/common.just'

run-script:
    #!/usr/bin/env python3
    import os
    import sys
    print(os.getcwd())
"""
        processor = JustfileProcessor()
        result = processor.add_import_to_content(content, "scripts/utils.just")

        lines = result.split("\n")

        # Find positions
        common_import_idx = next(
            i for i, line in enumerate(lines) if "import 'scripts/common.just'" in line
        )
        utils_import_idx = next(
            i for i, line in enumerate(lines) if "import 'scripts/utils.just'" in line
        )
        recipe_idx = next(i for i, line in enumerate(lines) if "run-script:" in line)

        # utils.just should be added right after common.just
        assert utils_import_idx == common_import_idx + 1

        # Both imports should be before the recipe
        assert utils_import_idx < recipe_idx

    def test_module_insert_position_with_complex_justfile(self) -> None:
        """Test module insertion in a complex justfile with multiple recipe types."""
        content = """\
# Header comment
set shell := ["bash", "-c"]
set positional-arguments := true

import 'scripts/common.just'

mod existing-mod

# Simple recipe
help:
    just --list

# Recipe with bash script
build:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "Building..."

# Recipe with Python script containing imports
analyze:
    #!/usr/bin/env python3
    import json
    import yaml
    from pathlib import Path
    print("Analyzing...")

# Another simple recipe
clean:
    rm -rf build/
"""
        processor = JustfileProcessor()
        result = processor.add_module_to_content(content, "new-mod")

        lines = result.split("\n")

        # Find positions
        existing_mod_idx = next(i for i, line in enumerate(lines) if "mod existing-mod" in line)
        new_mod_idx = next(i for i, line in enumerate(lines) if "mod new-mod" in line)
        help_recipe_idx = next(i for i, line in enumerate(lines) if line.strip() == "help:")

        # new-mod should be right after existing-mod
        assert new_mod_idx == existing_mod_idx + 1

        # Both should be before the first recipe
        assert new_mod_idx < help_recipe_idx
