"""Tests for concrete hook implementations.

Milestone 2: Low-Complexity Templates
    SimpleCpp23Hook, SimpleRustHook, BashHook, McpServerPythonHook
Milestone 3: Medium-Complexity Templates
    AsciidocFrameworkHook, FlutterCppFfiHook, NanobindCpp23PoetryHook, SlidevPresentationHook
Milestone 4: High-Complexity Templates
    ComplexPython1Hook, StreamlitComponentHook
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from cookiecutter_hooks.hooks import (
    AsciidocFrameworkHook,
    BashHook,
    ComplexPython1Hook,
    FlutterCppFfiHook,
    McpServerPythonHook,
    NanobindCpp23PoetryHook,
    SimpleCpp23Hook,
    SimplePython1Hook,
    SimpleRustHook,
    SlidevPresentationHook,
    StreamlitComponentHook,
)


@pytest.fixture
def tmp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory with common files."""
    project = tmp_path / "test-project"
    project.mkdir()

    # Create common files that hooks expect
    (project / "justfile").write_text("# justfile\n")
    (project / "spack.yaml").write_text("spack:\n  specs: []\n")
    (project / ".pre-commit-config.yaml").write_text("repos: []\n")
    (project / "scripts").mkdir()

    return project


class TestSimpleCpp23Hook:
    """Tests for SimpleCpp23Hook."""

    def test_get_shared_scripts(self, tmp_project: Path) -> None:
        """SimpleCpp23Hook returns check-remote-ahead.sh."""
        context: dict[str, Any] = {}
        hook = SimpleCpp23Hook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert scripts == ["check-remote-ahead.sh"]

    def test_get_shared_configs_empty(self, tmp_project: Path) -> None:
        """SimpleCpp23Hook has no shared configs."""
        context: dict[str, Any] = {}
        hook = SimpleCpp23Hook(tmp_project, context)

        configs = hook.get_shared_configs()

        assert configs == []

    def test_get_shared_templates_empty(self, tmp_project: Path) -> None:
        """SimpleCpp23Hook has no shared templates."""
        context: dict[str, Any] = {}
        hook = SimpleCpp23Hook(tmp_project, context)

        templates = hook.get_shared_templates()

        assert templates == []

    def test_get_justfile_modules_empty(self, tmp_project: Path) -> None:
        """SimpleCpp23Hook has no justfile modules."""
        context: dict[str, Any] = {}
        hook = SimpleCpp23Hook(tmp_project, context)

        modules = hook.get_justfile_modules()

        assert modules == []

    def test_get_next_steps(self, tmp_project: Path) -> None:
        """SimpleCpp23Hook returns setup, build, test steps."""
        context: dict[str, Any] = {}
        hook = SimpleCpp23Hook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just build" in steps
        assert "just test" in steps

    def test_uses_default_executable_patterns(self, tmp_project: Path) -> None:
        """SimpleCpp23Hook uses default executable patterns."""
        context: dict[str, Any] = {}
        hook = SimpleCpp23Hook(tmp_project, context)

        patterns = hook.get_executable_patterns()

        assert patterns == ["scripts/*.sh"]


class TestSimpleRustHook:
    """Tests for SimpleRustHook."""

    def test_get_shared_scripts_with_spack(self, tmp_project: Path) -> None:
        """SimpleRustHook includes rust-ensure.sh when _use_spack is enabled."""
        context: dict[str, Any] = {"_use_spack": "true"}
        hook = SimpleRustHook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert "check-remote-ahead.sh" in scripts
        assert "rust-ensure.sh" in scripts

    def test_get_shared_scripts_without_spack(self, tmp_project: Path) -> None:
        """SimpleRustHook excludes rust-ensure.sh when _use_spack is disabled."""
        context: dict[str, Any] = {"_use_spack": "n"}
        hook = SimpleRustHook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert "check-remote-ahead.sh" in scripts
        assert "rust-ensure.sh" not in scripts

    def test_get_files_to_remove_without_spack(self, tmp_project: Path) -> None:
        """SimpleRustHook removes spack.yaml and mise.toml when _use_spack is disabled."""
        context: dict[str, Any] = {"_use_spack": "n"}
        hook = SimpleRustHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "spack.yaml" in files
        assert "mise.toml" in files

    def test_get_files_to_remove_with_spack(self, tmp_project: Path) -> None:
        """SimpleRustHook keeps spack.yaml and mise.toml when _use_spack is enabled."""
        context: dict[str, Any] = {"_use_spack": "true"}
        hook = SimpleRustHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert files == []

    def test_get_next_steps(self, tmp_project: Path) -> None:
        """SimpleRustHook returns setup, build, test steps."""
        context: dict[str, Any] = {}
        hook = SimpleRustHook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just build" in steps
        assert "just test" in steps

    @pytest.mark.parametrize(
        "value",
        ["y", "Y", "yes", "Yes", "YES", "true", "True", "TRUE", "1"],
    )
    def test_is_feature_enabled_truthy_values(self, tmp_project: Path, value: str) -> None:
        """_is_feature_enabled recognizes various truthy values."""
        context: dict[str, Any] = {"_use_spack": value}
        hook = SimpleRustHook(tmp_project, context)

        assert hook._is_feature_enabled("_use_spack") is True

    @pytest.mark.parametrize(
        "value",
        ["n", "N", "no", "No", "NO", "false", "False", "FALSE", "0", ""],
    )
    def test_is_feature_enabled_falsy_values(self, tmp_project: Path, value: str) -> None:
        """_is_feature_enabled recognizes various falsy values."""
        context: dict[str, Any] = {"_use_spack": value}
        hook = SimpleRustHook(tmp_project, context)

        assert hook._is_feature_enabled("_use_spack") is False


class TestBashHook:
    """Tests for BashHook."""

    def test_get_shared_scripts(self, tmp_project: Path) -> None:
        """BashHook returns check-remote-ahead.sh."""
        context: dict[str, Any] = {}
        hook = BashHook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert scripts == ["check-remote-ahead.sh"]

    def test_get_executable_patterns_custom(self, tmp_project: Path) -> None:
        """BashHook has custom executable patterns for bash project structure."""
        context: dict[str, Any] = {}
        hook = BashHook(tmp_project, context)

        patterns = hook.get_executable_patterns()

        assert "bin/*" in patterns
        assert "lib/*.sh" in patterns
        assert "lib/*.bash" in patterns
        assert "scripts/*.sh" in patterns
        assert "scripts/*.bash" in patterns
        assert "tests/*.bats" in patterns
        assert "tests/*.sh" in patterns
        assert "tests/*.bash" in patterns

    def test_get_next_steps(self, tmp_project: Path) -> None:
        """BashHook returns setup, test steps (no build)."""
        context: dict[str, Any] = {}
        hook = BashHook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just test" in steps
        # Bash projects don't have a build step
        assert "just build" not in steps


class TestMcpServerPythonHook:
    """Tests for McpServerPythonHook."""

    def test_get_shared_scripts_with_mamba(self, tmp_project: Path) -> None:
        """McpServerPythonHook includes mamba-ensure.sh when _use_mamba is enabled."""
        context: dict[str, Any] = {"_use_mamba": "y"}
        hook = McpServerPythonHook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert "check-remote-ahead.sh" in scripts
        assert "run-in-env.sh" in scripts
        assert "mamba-ensure.sh" in scripts

    def test_get_shared_scripts_without_mamba(self, tmp_project: Path) -> None:
        """McpServerPythonHook excludes mamba-ensure.sh when _use_mamba is disabled."""
        context: dict[str, Any] = {"_use_mamba": "n"}
        hook = McpServerPythonHook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert "check-remote-ahead.sh" in scripts
        assert "run-in-env.sh" in scripts
        assert "mamba-ensure.sh" not in scripts

    def test_get_files_to_remove_all_disabled(self, tmp_project: Path) -> None:
        """McpServerPythonHook removes all optional files when features are disabled."""
        context: dict[str, Any] = {
            "_use_mamba": "n",
            "_use_direnv": "n",
            "_use_spack": "n",
            "_use_brew": "n",
        }
        hook = McpServerPythonHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert ".envrc" in files
        assert "environment.yml" in files
        assert "spack.yaml" in files
        assert "scripts/spack-ensure.sh" in files
        assert "Brewfile" in files
        assert "scripts/brew-ensure.sh" in files

    def test_get_files_to_remove_spack_disabled_removes_ensure_script(
        self, tmp_project: Path
    ) -> None:
        """McpServerPythonHook removes spack-ensure.sh when _use_spack=n."""
        context: dict[str, Any] = {"_use_spack": "n"}
        hook = McpServerPythonHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "spack.yaml" in files
        assert "scripts/spack-ensure.sh" in files

    def test_get_files_to_remove_spack_enabled_keeps_ensure_script(self, tmp_project: Path) -> None:
        """McpServerPythonHook keeps spack-ensure.sh when _use_spack=y."""
        context: dict[str, Any] = {"_use_spack": "y"}
        hook = McpServerPythonHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "spack.yaml" not in files
        assert "scripts/spack-ensure.sh" not in files

    def test_get_files_to_remove_all_enabled(self, tmp_project: Path) -> None:
        """McpServerPythonHook keeps all optional files when features are enabled."""
        context: dict[str, Any] = {
            "_use_mamba": "y",
            "_use_direnv": "y",
            "_use_spack": "y",
            "_use_brew": "y",
        }
        hook = McpServerPythonHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert files == []

    def test_get_files_to_remove_partial(self, tmp_project: Path) -> None:
        """McpServerPythonHook handles partial feature enablement."""
        context: dict[str, Any] = {
            "_use_mamba": "y",
            "_use_direnv": "n",
            "_use_spack": "y",
            "_use_brew": "y",
        }
        hook = McpServerPythonHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert ".envrc" in files
        assert "environment.yml" not in files
        assert "spack.yaml" not in files
        assert "Brewfile" not in files
        assert "scripts/brew-ensure.sh" not in files

    def test_get_files_to_remove_brew_disabled(self, tmp_project: Path) -> None:
        """McpServerPythonHook removes brew files when _use_brew=n."""
        context: dict[str, Any] = {"_use_brew": "n"}
        hook = McpServerPythonHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "Brewfile" in files
        assert "scripts/brew-ensure.sh" in files

    def test_get_files_to_remove_brew_enabled(self, tmp_project: Path) -> None:
        """McpServerPythonHook keeps brew files when _use_brew=y."""
        context: dict[str, Any] = {"_use_brew": "y"}
        hook = McpServerPythonHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "Brewfile" not in files
        assert "scripts/brew-ensure.sh" not in files

    def test_get_next_steps(self, tmp_project: Path) -> None:
        """McpServerPythonHook returns setup, test steps."""
        context: dict[str, Any] = {}
        hook = McpServerPythonHook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just test" in steps


class TestSimplePython1Hook:
    """Tests for SimplePython1Hook."""

    def test_get_shared_scripts_with_mamba(self, tmp_project: Path) -> None:
        """SimplePython1Hook includes mamba-ensure.sh when _use_mamba is enabled."""
        context: dict[str, Any] = {"_use_mamba": "y"}
        hook = SimplePython1Hook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert "check-remote-ahead.sh" in scripts
        assert "run-in-env.sh" in scripts
        assert "mamba-ensure.sh" in scripts

    def test_get_shared_scripts_without_mamba(self, tmp_project: Path) -> None:
        """SimplePython1Hook excludes mamba-ensure.sh when _use_mamba is disabled."""
        context: dict[str, Any] = {"_use_mamba": "n"}
        hook = SimplePython1Hook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert "check-remote-ahead.sh" in scripts
        assert "run-in-env.sh" in scripts
        assert "mamba-ensure.sh" not in scripts

    def test_get_shared_configs_empty(self, tmp_project: Path) -> None:
        """SimplePython1Hook has no shared configs."""
        context: dict[str, Any] = {}
        hook = SimplePython1Hook(tmp_project, context)

        configs = hook.get_shared_configs()

        assert configs == []

    def test_get_shared_templates_empty(self, tmp_project: Path) -> None:
        """SimplePython1Hook has no shared templates."""
        context: dict[str, Any] = {}
        hook = SimplePython1Hook(tmp_project, context)

        templates = hook.get_shared_templates()

        assert templates == []

    def test_get_justfile_modules_empty(self, tmp_project: Path) -> None:
        """SimplePython1Hook has no justfile modules."""
        context: dict[str, Any] = {}
        hook = SimplePython1Hook(tmp_project, context)

        modules = hook.get_justfile_modules()

        assert modules == []

    def test_get_next_steps(self, tmp_project: Path) -> None:
        """SimplePython1Hook returns setup, test steps."""
        context: dict[str, Any] = {}
        hook = SimplePython1Hook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just test" in steps

    def test_get_files_to_remove_all_disabled(self, tmp_project: Path) -> None:
        """SimplePython1Hook removes all optional files when features are disabled."""
        context: dict[str, Any] = {
            "_use_mamba": "n",
            "_use_direnv": "n",
            "_use_spack": "n",
            "_use_brew": "n",
        }
        hook = SimplePython1Hook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert ".envrc" in files
        assert "environment.yml" in files
        assert "scripts/mamba-ensure.sh" in files
        assert "spack.yaml" in files
        assert "scripts/spack-ensure.sh" in files
        assert "Brewfile" in files
        assert "scripts/brew-ensure.sh" in files

    def test_get_files_to_remove_all_enabled(self, tmp_project: Path) -> None:
        """SimplePython1Hook keeps all optional files when features are enabled."""
        context: dict[str, Any] = {
            "_use_mamba": "y",
            "_use_direnv": "y",
            "_use_spack": "y",
            "_use_brew": "y",
        }
        hook = SimplePython1Hook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert files == []

    def test_get_files_to_remove_partial(self, tmp_project: Path) -> None:
        """SimplePython1Hook handles partial feature enablement."""
        context: dict[str, Any] = {
            "_use_mamba": "y",
            "_use_direnv": "n",
            "_use_spack": "y",
            "_use_brew": "y",
        }
        hook = SimplePython1Hook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert ".envrc" in files
        assert "environment.yml" not in files
        assert "scripts/mamba-ensure.sh" not in files
        assert "spack.yaml" not in files
        assert "scripts/spack-ensure.sh" not in files
        assert "Brewfile" not in files
        assert "scripts/brew-ensure.sh" not in files

    # -- Brew file removal tests --

    def test_get_files_to_remove_brew_disabled(self, tmp_project: Path) -> None:
        """SimplePython1Hook removes Brewfile and brew-ensure.sh when _use_brew=n."""
        context: dict[str, Any] = {"_use_brew": "n"}
        hook = SimplePython1Hook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "Brewfile" in files
        assert "scripts/brew-ensure.sh" in files

    def test_get_files_to_remove_brew_enabled(self, tmp_project: Path) -> None:
        """SimplePython1Hook keeps brew files when _use_brew=y."""
        context: dict[str, Any] = {"_use_brew": "y"}
        hook = SimplePython1Hook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "Brewfile" not in files
        assert "scripts/brew-ensure.sh" not in files

    def test_get_files_to_remove_brew_and_spack_disabled(self, tmp_project: Path) -> None:
        """SimplePython1Hook removes both brew and spack files."""
        context: dict[str, Any] = {"_use_brew": "n", "_use_spack": "n"}
        hook = SimplePython1Hook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "Brewfile" in files
        assert "scripts/brew-ensure.sh" in files
        assert "spack.yaml" in files
        assert "scripts/spack-ensure.sh" in files

    def test_get_executable_patterns_includes_backends(self, tmp_project: Path) -> None:
        """SimplePython1Hook includes backends/*.sh in executable patterns."""
        context: dict[str, Any] = {}
        hook = SimplePython1Hook(tmp_project, context)

        patterns = hook.get_executable_patterns()

        assert "scripts/*.sh" in patterns
        assert "scripts/backends/*.sh" in patterns

    # -- post_run() tests --

    def test_post_run_filters_packages_toml_brew_only(self, tmp_project: Path) -> None:
        """post_run filters packages.toml to only brew backend when only brew enabled."""
        context: dict[str, Any] = {
            "_use_brew": "y",
            "_use_spack": "n",
            "_use_mamba": "n",
        }
        hook = SimplePython1Hook(tmp_project, context)

        packages_toml = tmp_project / "packages.toml"
        packages_toml.write_text('[tools.python]\nbackends = ["brew", "spack", "mamba"]\n')

        hook.post_run()

        content = packages_toml.read_text()
        assert '"brew"' in content
        assert '"spack"' not in content
        assert '"mamba"' not in content

    def test_post_run_filters_packages_toml_all_managers(self, tmp_project: Path) -> None:
        """post_run keeps all backends when all managers enabled."""
        context: dict[str, Any] = {
            "_use_brew": "y",
            "_use_spack": "y",
            "_use_mamba": "y",
        }
        hook = SimplePython1Hook(tmp_project, context)

        packages_toml = tmp_project / "packages.toml"
        packages_toml.write_text('[tools.python]\nbackends = ["brew", "spack", "mamba"]\n')

        hook.post_run()

        content = packages_toml.read_text()
        assert '"brew"' in content
        assert '"spack"' in content
        assert '"mamba"' in content

    def test_post_run_removes_unified_scripts_when_no_managers(self, tmp_project: Path) -> None:
        """post_run removes packages.toml, pkg-ensure.sh, backends/ when no managers."""
        context: dict[str, Any] = {
            "_use_brew": "n",
            "_use_spack": "n",
            "_use_mamba": "n",
        }
        hook = SimplePython1Hook(tmp_project, context)

        # Create the files
        packages_toml = tmp_project / "packages.toml"
        packages_toml.write_text("[meta]\n")
        pkg_ensure = tmp_project / "scripts" / "pkg-ensure.sh"
        pkg_ensure.write_text("#!/bin/bash\n")
        backends_dir = tmp_project / "scripts" / "backends"
        backends_dir.mkdir(parents=True)
        (backends_dir / "brew-backend.sh").write_text("#!/bin/bash\n")

        hook.post_run()

        assert not packages_toml.exists()
        assert not pkg_ensure.exists()
        assert not backends_dir.exists()

    def test_post_run_keeps_unified_scripts_when_managers_enabled(self, tmp_project: Path) -> None:
        """post_run keeps unified scripts when at least one manager is enabled."""
        context: dict[str, Any] = {
            "_use_brew": "y",
            "_use_spack": "n",
            "_use_mamba": "n",
        }
        hook = SimplePython1Hook(tmp_project, context)

        packages_toml = tmp_project / "packages.toml"
        packages_toml.write_text('[tools.python]\nbackends = ["brew", "spack", "mamba"]\n')
        pkg_ensure = tmp_project / "scripts" / "pkg-ensure.sh"
        pkg_ensure.write_text("#!/bin/bash\n")

        hook.post_run()

        assert packages_toml.exists()
        assert pkg_ensure.exists()

    def test_packages_toml_multiline_backends_unmodified(self, tmp_project: Path) -> None:
        """Backends array on multiple lines is not matched by regex (format assumption)."""
        context: dict[str, Any] = {
            "_use_brew": "y",
            "_use_spack": "n",
            "_use_mamba": "n",
        }
        hook = SimplePython1Hook(tmp_project, context)

        packages_toml = tmp_project / "packages.toml"
        # Multiline format - the regex won't match because ] is on a different line
        original = '[tools.python]\nbackends = [\n  "brew",\n  "spack"\n]\n'
        packages_toml.write_text(original)

        hook.post_run()

        # File should be unchanged since regex doesn't match multiline
        assert packages_toml.read_text() == original


class TestHookImports:
    """Tests for hook module imports."""

    def test_all_hooks_importable_from_hooks_package(self) -> None:
        """All hook classes can be imported from cookiecutter_hooks.hooks."""
        from cookiecutter_hooks.hooks import (
            AsciidocFrameworkHook,
            BashHook,
            FlutterCppFfiHook,
            McpServerPythonHook,
            NanobindCpp23PoetryHook,
            SimpleCpp23Hook,
            SimplePython1Hook,
            SimpleRustHook,
            SlidevPresentationHook,
        )

        # Verify they are the correct classes
        assert SimpleCpp23Hook.__name__ == "SimpleCpp23Hook"
        assert SimpleRustHook.__name__ == "SimpleRustHook"
        assert BashHook.__name__ == "BashHook"
        assert McpServerPythonHook.__name__ == "McpServerPythonHook"
        assert SimplePython1Hook.__name__ == "SimplePython1Hook"
        # Milestone 3: Medium-Complexity Templates
        assert AsciidocFrameworkHook.__name__ == "AsciidocFrameworkHook"
        assert FlutterCppFfiHook.__name__ == "FlutterCppFfiHook"
        assert NanobindCpp23PoetryHook.__name__ == "NanobindCpp23PoetryHook"
        assert SlidevPresentationHook.__name__ == "SlidevPresentationHook"


# =============================================================================
# Milestone 3: Medium-Complexity Templates
# =============================================================================


class TestAsciidocFrameworkHook:
    """Tests for AsciidocFrameworkHook."""

    def test_get_shared_scripts(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook returns check-remote-ahead.sh."""
        context: dict[str, Any] = {}
        hook = AsciidocFrameworkHook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert scripts == ["check-remote-ahead.sh"]

    def test_get_files_to_remove_math_disabled(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook removes math files when _enable_math=n."""
        context: dict[str, Any] = {"_enable_math": "n", "_enable_python_plots": "n"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "scripts/setup-math-fonts.sh" in files

    def test_get_files_to_remove_math_enabled(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook keeps math files when _enable_math=y."""
        context: dict[str, Any] = {"_enable_math": "y", "_enable_python_plots": "n"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "scripts/setup-math-fonts.sh" not in files

    def test_get_files_to_remove_plots_disabled(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook removes plots files when _enable_python_plots=n."""
        context: dict[str, Any] = {"_enable_math": "y", "_enable_python_plots": "n"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "pixi.toml" in files
        assert "dodo.py" in files
        assert "scripts/pixi-ensure.sh" in files

    def test_get_files_to_remove_plots_enabled(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook keeps plots files when _enable_python_plots=y."""
        context: dict[str, Any] = {"_enable_math": "y", "_enable_python_plots": "y"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "pixi.toml" not in files
        assert "dodo.py" not in files
        assert "scripts/pixi-ensure.sh" not in files

    def test_get_directories_to_remove_plots_disabled(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook removes plots directory when _enable_python_plots=n."""
        context: dict[str, Any] = {"_enable_python_plots": "n"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        dirs = hook.get_directories_to_remove()

        assert "plots" in dirs

    def test_get_directories_to_remove_plots_enabled(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook keeps plots directory when _enable_python_plots=y."""
        context: dict[str, Any] = {"_enable_python_plots": "y"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        dirs = hook.get_directories_to_remove()

        assert "plots" not in dirs

    def test_get_directories_to_create_plots_enabled(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook creates docs/images/plots with .gitkeep when plots enabled."""
        context: dict[str, Any] = {"_enable_python_plots": "y"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        dirs = hook.get_directories_to_create()

        assert ("docs/images/plots", True) in dirs

    def test_get_directories_to_create_plots_disabled(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook does not create plots output dir when plots disabled."""
        context: dict[str, Any] = {"_enable_python_plots": "n"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        dirs = hook.get_directories_to_create()

        assert dirs == []

    def test_get_trailing_newline_files(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook has custom trailing newline files."""
        context: dict[str, Any] = {}
        hook = AsciidocFrameworkHook(tmp_project, context)

        files = hook.get_trailing_newline_files()

        assert "Gemfile" in files
        assert "justfile" in files
        assert "mise.toml" in files

    def test_get_next_steps_with_plots(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook includes plots step when enabled."""
        context: dict[str, Any] = {"_enable_python_plots": "y"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just plots" in steps
        assert "just build-pdf" in steps
        assert "just build-html" in steps

    def test_get_next_steps_without_plots(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook excludes plots step when disabled."""
        context: dict[str, Any] = {"_enable_python_plots": "n"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just plots" not in steps
        assert "just build-pdf" in steps
        assert "just build-html" in steps

    # -- Spack/Mise file removal tests --

    def test_get_files_to_remove_spack_not_needed(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook removes spack files when _need_spack=n."""
        context: dict[str, Any] = {"_need_spack": "n", "_enable_math": "y"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "spack.yaml" in files
        assert "scripts/spack-ensure.sh" in files

    def test_get_files_to_remove_spack_needed(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook keeps spack files when _need_spack=y."""
        context: dict[str, Any] = {"_need_spack": "y", "_enable_math": "y"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "spack.yaml" not in files
        assert "scripts/spack-ensure.sh" not in files

    def test_get_files_to_remove_mise_not_needed(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook removes mise.toml when _need_mise=n."""
        context: dict[str, Any] = {"_need_mise": "n", "_enable_math": "y"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "mise.toml" in files

    def test_get_files_to_remove_mise_needed(self, tmp_project: Path) -> None:
        """AsciidocFrameworkHook keeps mise.toml when _need_mise=y."""
        context: dict[str, Any] = {"_need_mise": "y", "_enable_math": "y"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "mise.toml" not in files

    # -- post_run() tests --

    def test_post_run_strips_spack_markers(self, tmp_project: Path) -> None:
        """post_run strips SPACK marker blocks when _need_spack=n."""
        context: dict[str, Any] = {"_need_spack": "n", "_need_mise": "y"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        justfile = tmp_project / "justfile"
        justfile.write_text("before\n# __SPACK_START__\nspack stuff\n# __SPACK_END__\nafter\n")

        hook.post_run()

        content = justfile.read_text()
        assert "__SPACK_START__" not in content
        assert "spack stuff" not in content
        assert "before\n" in content
        assert "after\n" in content

    def test_post_run_strips_mise_markers(self, tmp_project: Path) -> None:
        """post_run strips MISE marker blocks when _need_mise=n."""
        context: dict[str, Any] = {"_need_spack": "y", "_need_mise": "n"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        justfile = tmp_project / "justfile"
        justfile.write_text("before\n# __MISE_START__\nmise stuff\n# __MISE_END__\nafter\n")

        hook.post_run()

        content = justfile.read_text()
        assert "__MISE_START__" not in content
        assert "mise stuff" not in content

    def test_post_run_collapses_blank_lines(self, tmp_project: Path) -> None:
        """post_run collapses excessive blank lines after marker stripping."""
        context: dict[str, Any] = {"_need_spack": "n", "_need_mise": "y"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        justfile = tmp_project / "justfile"
        justfile.write_text("before\n# __SPACK_START__\nspack\n# __SPACK_END__\n\n\n\n\nafter\n")

        hook.post_run()

        content = justfile.read_text()
        # Should not have more than 2 consecutive blank lines
        assert "\n\n\n\n" not in content

    def test_post_run_preserves_markers_when_spack_needed(self, tmp_project: Path) -> None:
        """post_run preserves SPACK markers when _need_spack=y."""
        context: dict[str, Any] = {"_need_spack": "y", "_need_mise": "y"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        justfile = tmp_project / "justfile"
        justfile.write_text("before\n# __SPACK_START__\nspack stuff\n# __SPACK_END__\nafter\n")

        hook.post_run()

        content = justfile.read_text()
        assert "__SPACK_START__" in content
        assert "spack stuff" in content

    def test_post_run_removes_spack_upgrade_reference(self, tmp_project: Path) -> None:
        """post_run removes upgrade-spack-dependencies reference from justfile."""
        context: dict[str, Any] = {"_need_spack": "n", "_need_mise": "y"}
        hook = AsciidocFrameworkHook(tmp_project, context)

        justfile = tmp_project / "justfile"
        justfile.write_text(
            "upgrade-dependencies: upgrade-spack-dependencies upgrade-prek-dependencies\n"
        )

        hook.post_run()

        content = justfile.read_text()
        assert "upgrade-spack-dependencies" not in content
        assert "upgrade-prek-dependencies" in content


class TestFlutterCppFfiHook:
    """Tests for FlutterCppFfiHook."""

    def test_get_shared_scripts(self, tmp_project: Path) -> None:
        """FlutterCppFfiHook returns check-remote-ahead.sh."""
        context: dict[str, Any] = {}
        hook = FlutterCppFfiHook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert scripts == ["check-remote-ahead.sh"]

    def test_get_files_to_remove_go_router_disabled(self, tmp_project: Path) -> None:
        """FlutterCppFfiHook removes go_router files when use_go_router=n."""
        context: dict[str, Any] = {"use_go_router": "n"}
        hook = FlutterCppFfiHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "lib/src/routing/app_router.dart" in files

    def test_get_files_to_remove_go_router_enabled(self, tmp_project: Path) -> None:
        """FlutterCppFfiHook keeps go_router files when use_go_router=y."""
        context: dict[str, Any] = {"use_go_router": "y"}
        hook = FlutterCppFfiHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert files == []

    def test_get_directories_to_remove_go_router_disabled(self, tmp_project: Path) -> None:
        """FlutterCppFfiHook removes routing directory when use_go_router=n."""
        context: dict[str, Any] = {"use_go_router": "n"}
        hook = FlutterCppFfiHook(tmp_project, context)

        dirs = hook.get_directories_to_remove()

        assert "lib/src/routing" in dirs

    def test_get_directories_to_remove_go_router_enabled(self, tmp_project: Path) -> None:
        """FlutterCppFfiHook keeps routing directory when use_go_router=y."""
        context: dict[str, Any] = {"use_go_router": "y"}
        hook = FlutterCppFfiHook(tmp_project, context)

        dirs = hook.get_directories_to_remove()

        assert dirs == []

    def test_get_directories_to_create(self, tmp_project: Path) -> None:
        """FlutterCppFfiHook creates asset and test directories with .gitkeep."""
        context: dict[str, Any] = {}
        hook = FlutterCppFfiHook(tmp_project, context)

        dirs = hook.get_directories_to_create()

        # Asset directories
        assert ("assets/images", True) in dirs
        assert ("assets/icons", True) in dirs
        assert ("assets/fonts", True) in dirs
        # Test directories
        assert ("test/unit", True) in dirs
        assert ("test/widget", True) in dirs
        assert ("golden_test", True) in dirs
        assert ("integration_test", True) in dirs

    def test_get_trailing_newline_files(self, tmp_project: Path) -> None:
        """FlutterCppFfiHook has custom trailing newline files for Flutter."""
        context: dict[str, Any] = {}
        hook = FlutterCppFfiHook(tmp_project, context)

        files = hook.get_trailing_newline_files()

        assert "pubspec.yaml" in files
        assert "CMakeLists.txt" in files
        assert "mise.toml" in files

    def test_get_next_steps(self, tmp_project: Path) -> None:
        """FlutterCppFfiHook returns setup, run, test steps."""
        context: dict[str, Any] = {}
        hook = FlutterCppFfiHook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just run" in steps
        assert "just test" in steps


class TestNanobindCpp23PoetryHook:
    """Tests for NanobindCpp23PoetryHook."""

    def test_get_shared_scripts(self, tmp_project: Path) -> None:
        """NanobindCpp23PoetryHook returns check-remote-ahead.sh and run-in-env.sh."""
        context: dict[str, Any] = {}
        hook = NanobindCpp23PoetryHook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert "check-remote-ahead.sh" in scripts
        assert "run-in-env.sh" in scripts

    def test_get_files_to_remove_direnv_disabled(self, tmp_project: Path) -> None:
        """NanobindCpp23PoetryHook removes .envrc when _use_direnv=n."""
        context: dict[str, Any] = {"_use_direnv": "n"}
        hook = NanobindCpp23PoetryHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert ".envrc" in files

    def test_get_files_to_remove_direnv_enabled(self, tmp_project: Path) -> None:
        """NanobindCpp23PoetryHook keeps .envrc when _use_direnv=y."""
        context: dict[str, Any] = {"_use_direnv": "y", "_use_spack": "y"}
        hook = NanobindCpp23PoetryHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert files == []

    def test_get_files_to_remove_spack_disabled(self, tmp_project: Path) -> None:
        """NanobindCpp23PoetryHook removes spack files when _use_spack=n."""
        context: dict[str, Any] = {"_use_spack": "n"}
        hook = NanobindCpp23PoetryHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "spack.yaml" in files
        assert "scripts/spack-ensure.sh" in files

    def test_get_files_to_remove_spack_enabled(self, tmp_project: Path) -> None:
        """NanobindCpp23PoetryHook keeps spack files when _use_spack=y."""
        context: dict[str, Any] = {"_use_spack": "y"}
        hook = NanobindCpp23PoetryHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "spack.yaml" not in files
        assert "scripts/spack-ensure.sh" not in files

    def test_get_trailing_newline_files(self, tmp_project: Path) -> None:
        """NanobindCpp23PoetryHook has custom trailing newline files for C++/Python."""
        context: dict[str, Any] = {}
        hook = NanobindCpp23PoetryHook(tmp_project, context)

        files = hook.get_trailing_newline_files()

        assert "CMakeLists.txt" in files
        assert "conanfile.txt" in files
        assert "pyproject.toml" in files

    def test_get_next_steps(self, tmp_project: Path) -> None:
        """NanobindCpp23PoetryHook returns setup, build, test steps."""
        context: dict[str, Any] = {}
        hook = NanobindCpp23PoetryHook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just build" in steps
        assert "just test" in steps


class TestSlidevPresentationHook:
    """Tests for SlidevPresentationHook."""

    def test_get_shared_scripts_with_spack(self, tmp_project: Path) -> None:
        """SlidevPresentationHook always returns check-remote-ahead.sh."""
        context: dict[str, Any] = {"_use_spack": "true"}
        hook = SlidevPresentationHook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert scripts == ["check-remote-ahead.sh"]

    def test_get_shared_scripts_without_spack(self, tmp_project: Path) -> None:
        """SlidevPresentationHook returns check-remote-ahead.sh even without spack."""
        context: dict[str, Any] = {"_use_spack": "false"}
        hook = SlidevPresentationHook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert scripts == ["check-remote-ahead.sh"]

    def test_get_files_to_remove_with_spack(self, tmp_project: Path) -> None:
        """SlidevPresentationHook removes mise.toml when _use_spack=true."""
        context: dict[str, Any] = {"_use_spack": "true"}
        hook = SlidevPresentationHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "mise.toml" in files
        assert "spack.yaml" not in files

    def test_get_files_to_remove_without_spack(self, tmp_project: Path) -> None:
        """SlidevPresentationHook removes spack files when _use_spack=false."""
        context: dict[str, Any] = {"_use_spack": "false"}
        hook = SlidevPresentationHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "spack.yaml" in files
        assert "scripts/spack-ensure.sh" in files
        assert "mise.toml" not in files

    def test_get_directories_to_remove_without_spack(self, tmp_project: Path) -> None:
        """SlidevPresentationHook removes scripts directory when _use_spack=false."""
        context: dict[str, Any] = {"_use_spack": "false"}
        hook = SlidevPresentationHook(tmp_project, context)

        dirs = hook.get_directories_to_remove()

        assert "scripts" in dirs

    def test_get_directories_to_remove_with_spack(self, tmp_project: Path) -> None:
        """SlidevPresentationHook keeps scripts directory when _use_spack=true."""
        context: dict[str, Any] = {"_use_spack": "true"}
        hook = SlidevPresentationHook(tmp_project, context)

        dirs = hook.get_directories_to_remove()

        assert dirs == []

    def test_get_trailing_newline_files(self, tmp_project: Path) -> None:
        """SlidevPresentationHook has custom trailing newline files for Node.js."""
        context: dict[str, Any] = {}
        hook = SlidevPresentationHook(tmp_project, context)

        files = hook.get_trailing_newline_files()

        assert "package.json" in files
        assert "justfile" in files
        # No spack.yaml since it might be removed
        assert "spack.yaml" not in files

    def test_get_next_steps(self, tmp_project: Path) -> None:
        """SlidevPresentationHook returns setup, dev, build steps."""
        context: dict[str, Any] = {}
        hook = SlidevPresentationHook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just dev" in steps
        assert "just build" in steps


# =============================================================================
# Milestone 4: High-Complexity Templates
# =============================================================================


class TestComplexPython1Hook:
    """Tests for ComplexPython1Hook."""

    def test_get_shared_scripts(self, tmp_project: Path) -> None:
        """ComplexPython1Hook returns check-remote-ahead.sh and run-in-env.sh."""
        context: dict[str, Any] = {}
        hook = ComplexPython1Hook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert "check-remote-ahead.sh" in scripts
        assert "run-in-env.sh" in scripts

    def test_get_shared_configs_empty(self, tmp_project: Path) -> None:
        """ComplexPython1Hook has no shared configs."""
        context: dict[str, Any] = {}
        hook = ComplexPython1Hook(tmp_project, context)

        configs = hook.get_shared_configs()

        assert configs == []

    def test_get_shared_templates_empty(self, tmp_project: Path) -> None:
        """ComplexPython1Hook has no shared templates."""
        context: dict[str, Any] = {}
        hook = ComplexPython1Hook(tmp_project, context)

        templates = hook.get_shared_templates()

        assert templates == []

    def test_get_justfile_modules_empty(self, tmp_project: Path) -> None:
        """ComplexPython1Hook has no justfile modules."""
        context: dict[str, Any] = {}
        hook = ComplexPython1Hook(tmp_project, context)

        modules = hook.get_justfile_modules()

        assert modules == []

    def test_get_files_to_remove_with_direnv(self, tmp_project: Path) -> None:
        """ComplexPython1Hook keeps .envrc when _use_direnv=true."""
        context: dict[str, Any] = {"_use_direnv": "true", "_use_spack": "y"}
        hook = ComplexPython1Hook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert files == []

    def test_get_files_to_remove_without_direnv(self, tmp_project: Path) -> None:
        """ComplexPython1Hook removes .envrc when _use_direnv=false."""
        context: dict[str, Any] = {"_use_direnv": "n"}
        hook = ComplexPython1Hook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert ".envrc" in files

    def test_get_files_to_remove_spack_disabled(self, tmp_project: Path) -> None:
        """ComplexPython1Hook removes spack files when _use_spack=n."""
        context: dict[str, Any] = {"_use_spack": "n"}
        hook = ComplexPython1Hook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "spack.yaml" in files
        assert "scripts/spack-ensure.sh" in files

    def test_get_files_to_remove_spack_enabled(self, tmp_project: Path) -> None:
        """ComplexPython1Hook keeps spack files when _use_spack=y."""
        context: dict[str, Any] = {"_use_spack": "y"}
        hook = ComplexPython1Hook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "spack.yaml" not in files
        assert "scripts/spack-ensure.sh" not in files

    def test_get_symlinks_default_subprojects(self, tmp_project: Path) -> None:
        """ComplexPython1Hook creates symlinks for default lib and app subprojects."""
        context: dict[str, Any] = {}
        hook = ComplexPython1Hook(tmp_project, context)

        symlinks = hook.get_symlinks()

        # Default subproject names
        assert ("project_lib/.env", "../.env") in symlinks
        assert (
            "project_lib/justfile-common-subproject.just",
            "../justfile-common-subproject.just",
        ) in symlinks
        assert ("project_app/.env", "../.env") in symlinks
        assert (
            "project_app/justfile-common-subproject.just",
            "../justfile-common-subproject.just",
        ) in symlinks

    def test_get_symlinks_custom_subprojects(self, tmp_project: Path) -> None:
        """ComplexPython1Hook creates symlinks for custom lib and app names."""
        context: dict[str, Any] = {
            "project_lib_name": "my_lib",
            "project_app_name": "my_app",
        }
        hook = ComplexPython1Hook(tmp_project, context)

        symlinks = hook.get_symlinks()

        assert ("my_lib/.env", "../.env") in symlinks
        assert (
            "my_lib/justfile-common-subproject.just",
            "../justfile-common-subproject.just",
        ) in symlinks
        assert ("my_app/.env", "../.env") in symlinks
        assert (
            "my_app/justfile-common-subproject.just",
            "../justfile-common-subproject.just",
        ) in symlinks

    def test_get_next_steps(self, tmp_project: Path) -> None:
        """ComplexPython1Hook returns setup, test steps."""
        context: dict[str, Any] = {}
        hook = ComplexPython1Hook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just test" in steps


class TestStreamlitComponentHook:
    """Tests for StreamlitComponentHook."""

    def test_get_shared_scripts_without_mamba(self, tmp_project: Path) -> None:
        """StreamlitComponentHook returns base scripts when _use_mamba=false."""
        context: dict[str, Any] = {"_use_mamba": "n"}
        hook = StreamlitComponentHook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert "check-remote-ahead.sh" in scripts
        assert "run-in-env.sh" in scripts
        assert "mamba-ensure.sh" not in scripts

    def test_get_shared_scripts_with_mamba(self, tmp_project: Path) -> None:
        """StreamlitComponentHook includes mamba-ensure.sh when _use_mamba=true."""
        context: dict[str, Any] = {"_use_mamba": "true"}
        hook = StreamlitComponentHook(tmp_project, context)

        scripts = hook.get_shared_scripts()

        assert "check-remote-ahead.sh" in scripts
        assert "run-in-env.sh" in scripts
        assert "mamba-ensure.sh" in scripts

    def test_get_shared_configs_empty(self, tmp_project: Path) -> None:
        """StreamlitComponentHook has no shared configs."""
        context: dict[str, Any] = {}
        hook = StreamlitComponentHook(tmp_project, context)

        configs = hook.get_shared_configs()

        assert configs == []

    def test_get_shared_templates_empty(self, tmp_project: Path) -> None:
        """StreamlitComponentHook has no shared templates."""
        context: dict[str, Any] = {}
        hook = StreamlitComponentHook(tmp_project, context)

        templates = hook.get_shared_templates()

        assert templates == []

    def test_get_justfile_modules_empty(self, tmp_project: Path) -> None:
        """StreamlitComponentHook has no justfile modules."""
        context: dict[str, Any] = {}
        hook = StreamlitComponentHook(tmp_project, context)

        modules = hook.get_justfile_modules()

        assert modules == []

    def test_get_files_to_remove_all_features_enabled(self, tmp_project: Path) -> None:
        """StreamlitComponentHook removes nothing when all features enabled."""
        context: dict[str, Any] = {
            "_use_direnv": "true",
            "_use_mamba": "true",
            "_use_mise": "true",
            "_use_spack": "true",
            "_use_brew": "true",
        }
        hook = StreamlitComponentHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert files == []

    def test_get_files_to_remove_all_features_disabled(self, tmp_project: Path) -> None:
        """StreamlitComponentHook removes all optional files when features disabled."""
        context: dict[str, Any] = {
            "_use_direnv": "n",
            "_use_mamba": "n",
            "_use_mise": "n",
            "_use_spack": "n",
            "_use_brew": "n",
        }
        hook = StreamlitComponentHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert ".envrc" in files
        assert "environment.yml" in files
        assert "mise.toml" in files
        assert "spack.yaml" in files
        assert "Brewfile" in files
        assert "scripts/brew-ensure.sh" in files

    def test_get_files_to_remove_partial_features(self, tmp_project: Path) -> None:
        """StreamlitComponentHook removes only disabled feature files."""
        context: dict[str, Any] = {
            "_use_direnv": "true",
            "_use_mamba": "n",
            "_use_mise": "true",
            "_use_spack": "n",
            "_use_brew": "true",
        }
        hook = StreamlitComponentHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert ".envrc" not in files
        assert "environment.yml" in files
        assert "mise.toml" not in files
        assert "spack.yaml" in files
        assert "Brewfile" not in files
        assert "scripts/brew-ensure.sh" not in files

    def test_get_files_to_remove_brew_disabled(self, tmp_project: Path) -> None:
        """StreamlitComponentHook removes brew files when _use_brew=n."""
        context: dict[str, Any] = {"_use_brew": "n"}
        hook = StreamlitComponentHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "Brewfile" in files
        assert "scripts/brew-ensure.sh" in files

    def test_get_files_to_remove_brew_enabled(self, tmp_project: Path) -> None:
        """StreamlitComponentHook keeps brew files when _use_brew=y."""
        context: dict[str, Any] = {"_use_brew": "y"}
        hook = StreamlitComponentHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert "Brewfile" not in files
        assert "scripts/brew-ensure.sh" not in files

    def test_get_directories_to_remove_all_tests_enabled(self, tmp_project: Path) -> None:
        """StreamlitComponentHook keeps test dirs when tests enabled."""
        context: dict[str, Any] = {
            "include_visual_tests": "true",
            "include_animation_tests": "true",
        }
        hook = StreamlitComponentHook(tmp_project, context)

        dirs = hook.get_directories_to_remove()

        assert dirs == []

    def test_get_directories_to_remove_all_tests_disabled(self, tmp_project: Path) -> None:
        """StreamlitComponentHook removes test dirs when tests disabled."""
        context: dict[str, Any] = {
            "include_visual_tests": "n",
            "include_animation_tests": "n",
        }
        hook = StreamlitComponentHook(tmp_project, context)

        dirs = hook.get_directories_to_remove()

        assert "visual_tests" in dirs
        assert "animation_tests" in dirs

    def test_get_directories_to_remove_partial_tests(self, tmp_project: Path) -> None:
        """StreamlitComponentHook removes only disabled test dirs."""
        context: dict[str, Any] = {
            "include_visual_tests": "true",
            "include_animation_tests": "n",
        }
        hook = StreamlitComponentHook(tmp_project, context)

        dirs = hook.get_directories_to_remove()

        assert "visual_tests" not in dirs
        assert "animation_tests" in dirs

    def test_get_trailing_newline_files(self, tmp_project: Path) -> None:
        """StreamlitComponentHook has custom trailing newline files."""
        context: dict[str, Any] = {}
        hook = StreamlitComponentHook(tmp_project, context)

        files = hook.get_trailing_newline_files()

        assert "justfile" in files
        assert "spack.yaml" in files
        assert ".pre-commit-config.yaml" in files
        assert "pyproject.toml" in files
        assert "mise.toml" in files
        assert "environment.yml" in files
        assert ".project-config" in files

    def test_get_next_steps(self, tmp_project: Path) -> None:
        """StreamlitComponentHook returns setup, dev, test steps."""
        context: dict[str, Any] = {}
        hook = StreamlitComponentHook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just dev" in steps
        assert "just test" in steps


# =============================================================================
# Integration Tests: Real Template Content Validation
# =============================================================================


class TestIntegrationRealTemplateContent:
    """Integration tests using real template content with markers.

    These tests verify that strip_marked_blocks works correctly on
    content that resembles actual template output with SPACK/MISE markers.
    """

    def test_strip_spack_markers_from_realistic_justfile(self, tmp_path: Path) -> None:
        """Strips SPACK markers from realistic justfile content."""
        from cookiecutter_hooks.utils import strip_marked_blocks

        # Realistic justfile content with SPACK markers
        content = """\
# justfile for test project
set shell := ["bash", "-eu", "-o", "pipefail", "-c"]

# Install dependencies
install-deps:
    #!/usr/bin/env bash
    set -euo pipefail
    # Load configuration
    if [ -f ".project-config" ]; then
      source ./.project-config
    fi
    # __SPACK_START__
    # Bootstrap Spack and install tools if spack.yaml exists
    if [ -f "spack.yaml" ]; then
      bash ./scripts/spack-ensure.sh
      if [ -f ".spack-activate.sh" ]; then
        source ./.spack-activate.sh
      fi
    fi
    # __SPACK_END__
    echo "Dependencies installed"

# Build the project
build:
    #!/usr/bin/env bash
    set -euo pipefail
    # __SPACK_START__
    if [ -f ".spack-activate.sh" ]; then
      source ./.spack-activate.sh
    fi
    # __SPACK_END__
    echo "Building..."
"""
        justfile = tmp_path / "justfile"
        justfile.write_text(content)

        messages = strip_marked_blocks(justfile, "SPACK")

        result = justfile.read_text()
        assert len(messages) == 1
        assert "2 SPACK block(s)" in messages[0]
        assert "__SPACK_START__" not in result
        assert "__SPACK_END__" not in result
        assert "spack-ensure.sh" not in result
        assert ".spack-activate.sh" not in result
        # Preserved content
        assert "Load configuration" in result
        assert "Dependencies installed" in result
        assert "Building..." in result
        assert ".project-config" in result

    def test_strip_mise_markers_from_realistic_justfile(self, tmp_path: Path) -> None:
        """Strips MISE markers from realistic justfile content."""
        from cookiecutter_hooks.utils import strip_marked_blocks

        content = """\
install-deps:
    #!/usr/bin/env bash
    set -euo pipefail
    # __MISE_START__
    # Install Ruby via mise
    if [ -f "mise.toml" ]; then
      if command -v mise >/dev/null 2>&1; then
        echo "Installing Ruby via mise..."
        mise trust -y . 2>/dev/null || true
        mise install
        eval "$(mise activate bash)"
      fi
    fi
    # __MISE_END__
    echo "Done"
"""
        justfile = tmp_path / "justfile"
        justfile.write_text(content)

        messages = strip_marked_blocks(justfile, "MISE")

        result = justfile.read_text()
        assert "1 MISE block(s)" in messages[0]
        assert "mise" not in result.lower() or "mise" not in result.split("Done")[0].lower()
        assert "__MISE_START__" not in result
        assert "__MISE_END__" not in result
        assert "Done" in result

    def test_asciidoc_hook_full_post_run_with_markers(self, tmp_path: Path) -> None:
        """Full integration test: AsciidocFrameworkHook.post_run() on realistic content."""
        project = tmp_path / "test-project"
        project.mkdir()
        (project / "scripts").mkdir()
        (project / "spack.yaml").write_text("spack:\n  specs: []\n")
        (project / ".pre-commit-config.yaml").write_text("repos: []\n")

        justfile = project / "justfile"
        justfile.write_text(
            "setup: install-deps\n"
            "install-deps:\n"
            "    #!/usr/bin/env bash\n"
            "    # __SPACK_START__\n"
            "    bash ./scripts/spack-ensure.sh\n"
            "    # __SPACK_END__\n"
            "    # __MISE_START__\n"
            "    mise install\n"
            "    # __MISE_END__\n"
            "\n\n\n\n\n"
            "upgrade-dependencies: upgrade-spack-dependencies upgrade-prek-dependencies\n"
        )

        context: dict[str, Any] = {"_need_spack": "n", "_need_mise": "n"}
        hook = AsciidocFrameworkHook(project, context)

        hook.post_run()

        result = justfile.read_text()
        # Both markers stripped
        assert "__SPACK_START__" not in result
        assert "__MISE_START__" not in result
        assert "spack-ensure.sh" not in result
        assert "mise install" not in result
        # Spack upgrade reference removed
        assert "upgrade-spack-dependencies" not in result
        assert "upgrade-prek-dependencies" in result
        # Blank lines collapsed
        assert "\n\n\n\n" not in result
