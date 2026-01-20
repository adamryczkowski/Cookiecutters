"""Tests for cookiecutter_hooks.justfile_integration module."""

from __future__ import annotations

from pathlib import Path

import pytest
from cookiecutter_hooks.justfile_integration import (
    ActivationStrategy,
    JustfileConfig,
    generate_format_recipe,
    generate_install_deps_recipe,
    generate_install_hooks_recipe,
    generate_private_ensure_env_recipe,
    generate_recipe_with_env,
    generate_source_env_fragment,
    generate_test_recipe,
    generate_validate_recipe,
    generate_wrapper_command,
    update_justfile_with_env_activation,
)


class TestActivationStrategy:
    """Tests for the ActivationStrategy enum."""

    def test_explicit_source_value(self) -> None:
        assert ActivationStrategy.EXPLICIT_SOURCE.value == "explicit_source"

    def test_wrapper_script_value(self) -> None:
        assert ActivationStrategy.WRAPPER_SCRIPT.value == "wrapper_script"


class TestJustfileConfig:
    """Tests for the JustfileConfig dataclass."""

    def test_default_values(self) -> None:
        config = JustfileConfig()
        assert config.activation_strategy == ActivationStrategy.EXPLICIT_SOURCE
        assert config.use_poetry is True
        assert config.use_spack is False
        assert config.use_mamba is False
        assert config.use_mise is False

    def test_custom_values(self) -> None:
        config = JustfileConfig(
            activation_strategy=ActivationStrategy.WRAPPER_SCRIPT,
            use_poetry=False,
            use_spack=True,
        )
        assert config.activation_strategy == ActivationStrategy.WRAPPER_SCRIPT
        assert config.use_poetry is False
        assert config.use_spack is True

    def test_frozen(self) -> None:
        config = JustfileConfig()
        with pytest.raises(AttributeError):
            config.use_spack = True  # type: ignore[misc]


class TestGenerateSourceEnvFragment:
    """Tests for generate_source_env_fragment function."""

    def test_default_indent(self) -> None:
        fragment = generate_source_env_fragment()
        lines = fragment.split("\n")
        # Check that lines are indented with 4 spaces
        assert all(line.startswith("    ") for line in lines)

    def test_custom_indent(self) -> None:
        fragment = generate_source_env_fragment(indent=2)
        lines = fragment.split("\n")
        # All lines should start with at least 2 spaces (base indent)
        assert all(line.startswith("  ") for line in lines)
        # First line should start with exactly 2 spaces (the comment)
        assert lines[0].startswith("  #")

    def test_contains_ensure_environment(self) -> None:
        fragment = generate_source_env_fragment()
        assert "ensure-environment.sh" in fragment

    def test_contains_shellcheck_disable(self) -> None:
        fragment = generate_source_env_fragment()
        assert "shellcheck disable" in fragment


class TestGenerateWrapperCommand:
    """Tests for generate_wrapper_command function."""

    def test_simple_command(self) -> None:
        result = generate_wrapper_command("pytest")
        assert result == "./scripts/run-in-env.sh pytest"

    def test_command_with_args(self) -> None:
        result = generate_wrapper_command("pytest -v --cov")
        assert result == "./scripts/run-in-env.sh pytest -v --cov"


class TestGeneratePrivateEnsureEnvRecipe:
    """Tests for generate_private_ensure_env_recipe function."""

    def test_is_private(self) -> None:
        recipe = generate_private_ensure_env_recipe()
        assert "[private]" in recipe

    def test_recipe_name(self) -> None:
        recipe = generate_private_ensure_env_recipe()
        assert "ensure-env:" in recipe

    def test_sources_ensure_environment(self) -> None:
        recipe = generate_private_ensure_env_recipe()
        assert "ensure-environment.sh" in recipe

    def test_checks_env_loaded(self) -> None:
        recipe = generate_private_ensure_env_recipe()
        assert "_PROJECT_ENV_LOADED" in recipe


class TestGenerateRecipeWithEnv:
    """Tests for generate_recipe_with_env function."""

    def test_simple_recipe(self) -> None:
        recipe = generate_recipe_with_env(
            name="test",
            commands=["echo 'hello'"],
        )
        assert "test:" in recipe
        assert "echo 'hello'" in recipe

    def test_with_dependencies(self) -> None:
        recipe = generate_recipe_with_env(
            name="test",
            commands=["echo 'hello'"],
            dependencies=["install-deps", "setup"],
        )
        assert "test: install-deps setup" in recipe

    def test_private_recipe(self) -> None:
        recipe = generate_recipe_with_env(
            name="test",
            commands=["echo 'hello'"],
            private=True,
        )
        assert "[private]" in recipe

    def test_with_doc(self) -> None:
        recipe = generate_recipe_with_env(
            name="test",
            commands=["echo 'hello'"],
            doc="Run the tests",
        )
        assert "# Run the tests" in recipe

    def test_explicit_source_strategy(self) -> None:
        recipe = generate_recipe_with_env(
            name="test",
            commands=["pytest"],
            strategy=ActivationStrategy.EXPLICIT_SOURCE,
        )
        assert "ensure-environment.sh" in recipe
        assert "run-in-env.sh" not in recipe

    def test_wrapper_script_strategy(self) -> None:
        recipe = generate_recipe_with_env(
            name="test",
            commands=["pytest"],
            strategy=ActivationStrategy.WRAPPER_SCRIPT,
        )
        assert "run-in-env.sh pytest" in recipe
        # Should not have explicit sourcing
        assert "source ./scripts/ensure-environment.sh" not in recipe

    def test_shebang_present(self) -> None:
        recipe = generate_recipe_with_env(
            name="test",
            commands=["echo 'hello'"],
        )
        assert "#!/usr/bin/env bash" in recipe

    def test_set_options(self) -> None:
        recipe = generate_recipe_with_env(
            name="test",
            commands=["echo 'hello'"],
        )
        assert "set -euo pipefail" in recipe


class TestGenerateInstallDepsRecipe:
    """Tests for generate_install_deps_recipe function."""

    def test_is_private(self) -> None:
        config = JustfileConfig()
        recipe = generate_install_deps_recipe(config)
        assert "[private]" in recipe

    def test_depends_on_install_poetry(self) -> None:
        config = JustfileConfig()
        recipe = generate_install_deps_recipe(config)
        assert "install-deps: install-poetry" in recipe

    def test_sources_ensure_environment(self) -> None:
        config = JustfileConfig()
        recipe = generate_install_deps_recipe(config)
        assert "ensure-environment.sh" in recipe

    def test_poetry_install(self) -> None:
        config = JustfileConfig()
        recipe = generate_install_deps_recipe(config)
        assert "poetry install" in recipe


class TestGenerateInstallHooksRecipe:
    """Tests for generate_install_hooks_recipe function."""

    def test_depends_on_install_deps(self) -> None:
        recipe = generate_install_hooks_recipe()
        assert "install-hooks: install-deps" in recipe

    def test_sources_ensure_environment(self) -> None:
        recipe = generate_install_hooks_recipe()
        assert "ensure-environment.sh" in recipe

    def test_runs_prek_install(self) -> None:
        recipe = generate_install_hooks_recipe()
        assert "prek install" in recipe


class TestGenerateFormatRecipe:
    """Tests for generate_format_recipe function."""

    def test_depends_on_install_deps(self) -> None:
        recipe = generate_format_recipe()
        assert "format: install-deps" in recipe

    def test_sources_ensure_environment(self) -> None:
        recipe = generate_format_recipe()
        assert "ensure-environment.sh" in recipe

    def test_runs_formatters(self) -> None:
        recipe = generate_format_recipe()
        assert "ruff" in recipe
        assert "ruff-format" in recipe
        assert "shfmt" in recipe


class TestGenerateValidateRecipe:
    """Tests for generate_validate_recipe function."""

    def test_depends_on_format(self) -> None:
        recipe = generate_validate_recipe()
        assert "validate: format" in recipe

    def test_sources_ensure_environment(self) -> None:
        recipe = generate_validate_recipe()
        assert "ensure-environment.sh" in recipe

    def test_runs_prek(self) -> None:
        recipe = generate_validate_recipe()
        assert "prek run --all-files" in recipe


class TestGenerateTestRecipe:
    """Tests for generate_test_recipe function."""

    def test_recipe_name(self) -> None:
        recipe = generate_test_recipe()
        assert "test:" in recipe

    def test_sources_ensure_environment(self) -> None:
        recipe = generate_test_recipe()
        assert "ensure-environment.sh" in recipe

    def test_runs_pytest(self) -> None:
        recipe = generate_test_recipe()
        assert "pytest" in recipe

    def test_runs_coverage(self) -> None:
        recipe = generate_test_recipe()
        assert "coverage" in recipe


class TestUpdateJustfileWithEnvActivation:
    """Tests for update_justfile_with_env_activation function."""

    def test_adds_ensure_env_recipe(self, tmp_path: Path) -> None:
        justfile = tmp_path / "justfile"
        justfile.write_text("""\
set shell := ["bash", "-euo", "pipefail", "-c"]

test:
    echo "test"
""")
        config = JustfileConfig()
        result = update_justfile_with_env_activation(justfile, config)

        assert "ensure-env:" in result
        assert "[private]" in result

    def test_preserves_existing_content(self, tmp_path: Path) -> None:
        justfile = tmp_path / "justfile"
        original = """\
set shell := ["bash", "-euo", "pipefail", "-c"]

test:
    echo "test"
"""
        justfile.write_text(original)
        config = JustfileConfig()
        result = update_justfile_with_env_activation(justfile, config)

        assert 'set shell := ["bash", "-euo", "pipefail", "-c"]' in result
        assert 'echo "test"' in result

    def test_does_not_duplicate_ensure_env(self, tmp_path: Path) -> None:
        justfile = tmp_path / "justfile"
        justfile.write_text("""\
set shell := ["bash", "-euo", "pipefail", "-c"]

[private]
ensure-env:
    echo "already exists"

test:
    echo "test"
""")
        config = JustfileConfig()
        result = update_justfile_with_env_activation(justfile, config)

        # Should only have one ensure-env recipe
        assert result.count("ensure-env:") == 1
