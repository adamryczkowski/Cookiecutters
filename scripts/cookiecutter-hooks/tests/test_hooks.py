"""Tests for concrete hook implementations (Milestone 2: Low-Complexity Templates)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from cookiecutter_hooks.hooks import (
    BashHook,
    McpServerPythonHook,
    SimpleCpp23Hook,
    SimpleRustHook,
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
        }
        hook = McpServerPythonHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert ".envrc" in files
        assert "environment.yml" in files
        assert "spack.yaml" in files

    def test_get_files_to_remove_all_enabled(self, tmp_project: Path) -> None:
        """McpServerPythonHook keeps all optional files when features are enabled."""
        context: dict[str, Any] = {
            "_use_mamba": "y",
            "_use_direnv": "y",
            "_use_spack": "y",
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
        }
        hook = McpServerPythonHook(tmp_project, context)

        files = hook.get_files_to_remove()

        assert ".envrc" in files
        assert "environment.yml" not in files
        assert "spack.yaml" not in files

    def test_get_next_steps(self, tmp_project: Path) -> None:
        """McpServerPythonHook returns setup, test steps."""
        context: dict[str, Any] = {}
        hook = McpServerPythonHook(tmp_project, context)

        steps = hook.get_next_steps()

        assert "just setup" in steps
        assert "just test" in steps


class TestHookImports:
    """Tests for hook module imports."""

    def test_all_hooks_importable_from_hooks_package(self) -> None:
        """All hook classes can be imported from cookiecutter_hooks.hooks."""
        from cookiecutter_hooks.hooks import (
            BashHook,
            McpServerPythonHook,
            SimpleCpp23Hook,
            SimplePython1Hook,
            SimpleRustHook,
        )

        # Verify they are the correct classes
        assert SimpleCpp23Hook.__name__ == "SimpleCpp23Hook"
        assert SimpleRustHook.__name__ == "SimpleRustHook"
        assert BashHook.__name__ == "BashHook"
        assert McpServerPythonHook.__name__ == "McpServerPythonHook"
        assert SimplePython1Hook.__name__ == "SimplePython1Hook"
