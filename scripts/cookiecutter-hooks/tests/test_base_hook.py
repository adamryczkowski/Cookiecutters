"""Tests for BasePostGenHook abstract base class."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec


class ConcreteHook(BasePostGenHook):
    """Concrete implementation for testing."""

    def __init__(
        self,
        project_root: Path,
        cookiecutter_context: dict[str, Any],
        scripts: list[str] | None = None,
        configs: list[str] | None = None,
        templates: list[TemplateSpec] | None = None,
        justfile_modules: list[str] | None = None,
    ) -> None:
        super().__init__(project_root, cookiecutter_context)
        self._scripts = scripts or []
        self._configs = configs or []
        self._templates = templates or []
        self._justfile_modules = justfile_modules or []

    def get_shared_scripts(self) -> list[str]:
        return self._scripts

    def get_shared_configs(self) -> list[str]:
        return self._configs

    def get_shared_templates(self) -> list[TemplateSpec]:
        return self._templates

    def get_justfile_modules(self) -> list[str]:
        return self._justfile_modules


class TestTemplateSpec:
    """Tests for TemplateSpec dataclass."""

    def test_basic_creation(self) -> None:
        """TemplateSpec can be created with required fields."""
        spec = TemplateSpec("spack-ensure", "scripts/spack-ensure.sh")
        assert spec.template_name == "spack-ensure"
        assert spec.output_path == "scripts/spack-ensure.sh"
        assert spec.modules == []
        assert spec.extra_context == {}

    def test_with_modules(self) -> None:
        """TemplateSpec can include validation modules."""
        spec = TemplateSpec(
            "spack-ensure",
            "scripts/spack-ensure.sh",
            modules=["python", "cpp-toolchain"],
        )
        assert spec.modules == ["python", "cpp-toolchain"]

    def test_with_extra_context(self) -> None:
        """TemplateSpec can include extra context."""
        spec = TemplateSpec(
            "ensure-environment.sh.j2",
            "scripts/ensure-environment.sh",
            extra_context={"use_mamba": True},
        )
        assert spec.extra_context == {"use_mamba": True}

    def test_is_modular_property(self) -> None:
        """is_modular returns True when modules are specified."""
        spec_simple = TemplateSpec("simple.j2", "output.sh")
        spec_modular = TemplateSpec("modular", "output.sh", modules=["python"])

        assert spec_simple.is_modular is False
        assert spec_modular.is_modular is True


class TestBasePostGenHookInit:
    """Tests for BasePostGenHook initialization."""

    def test_init_creates_managers(self, tmp_path: Path) -> None:
        """Initialization creates all required managers."""
        hook = ConcreteHook(tmp_path, {"project_name": "test"})

        assert hook._root == tmp_path
        assert hook._cookiecutter_context == {"project_name": "test"}
        assert hook._logger is not None
        assert hook._script_manager is not None
        assert hook._config_manager is not None
        assert hook._template_manager is not None
        assert hook._justfile_manager is not None

    def test_init_with_empty_context(self, tmp_path: Path) -> None:
        """Initialization works with empty context."""
        hook = ConcreteHook(tmp_path, {})
        assert hook._cookiecutter_context == {}


class TestBasePostGenHookIsMonorepoContext:
    """Tests for _is_monorepo_context method."""

    def test_returns_false_when_env_not_set(self, tmp_path: Path) -> None:
        """Returns False when MONOREPO_BUILDER is not set."""
        hook = ConcreteHook(tmp_path, {})
        with patch.dict(os.environ, {}, clear=True):
            # Remove MONOREPO_BUILDER if present
            os.environ.pop("MONOREPO_BUILDER", None)
            assert hook._is_monorepo_context() is False

    def test_returns_true_when_env_set_to_1(self, tmp_path: Path) -> None:
        """Returns True when MONOREPO_BUILDER=1."""
        hook = ConcreteHook(tmp_path, {})
        with patch.dict(os.environ, {"MONOREPO_BUILDER": "1"}):
            assert hook._is_monorepo_context() is True

    def test_returns_false_when_env_set_to_other(self, tmp_path: Path) -> None:
        """Returns False when MONOREPO_BUILDER is set to something other than 1."""
        hook = ConcreteHook(tmp_path, {})
        with patch.dict(os.environ, {"MONOREPO_BUILDER": "0"}):
            assert hook._is_monorepo_context() is False


class TestBasePostGenHookGetToolchain:
    """Tests for get_toolchain method."""

    def test_returns_unknown_when_no_meta(self, tmp_path: Path) -> None:
        """Returns Toolchain with unknown language when no template-meta.toml."""
        hook = ConcreteHook(tmp_path, {})
        toolchain = hook.get_toolchain()
        assert toolchain.primary_language == "unknown"

    def test_reads_from_template_meta(self, tmp_path: Path) -> None:
        """Reads toolchain from template-meta.toml in parent directory."""
        # Create template-meta.toml in parent (simulating template structure)
        meta_content = """
[environment]
tools = ["spack"]

[environment.spack]
categories = ["python"]

[environment.validation]
modules = ["python"]
"""
        meta_path = tmp_path.parent / "template-meta.toml"
        meta_path.write_text(meta_content)

        try:
            hook = ConcreteHook(tmp_path, {})
            toolchain = hook.get_toolchain()
            assert toolchain.primary_language == "python"
            assert toolchain.validation_modules == ["python"]
        finally:
            meta_path.unlink(missing_ok=True)


class TestBasePostGenHookRun:
    """Tests for run method."""

    def test_run_returns_zero_on_success(self, tmp_path: Path) -> None:
        """run() returns 0 on successful execution."""
        hook = ConcreteHook(tmp_path, {})
        result = hook.run()
        assert result == 0

    def test_run_skips_scripts_when_flag_set(self, tmp_path: Path) -> None:
        """run(skip_shared_scripts=True) skips script copying."""
        hook = ConcreteHook(
            tmp_path,
            {},
            scripts=["check-remote-ahead.sh"],
        )
        # Mock the script manager to verify it's not called
        hook._script_manager = MagicMock()

        result = hook.run(skip_shared_scripts=True)

        assert result == 0
        hook._script_manager.copy_file.assert_not_called()

    def test_run_copies_scripts(self, tmp_path: Path) -> None:
        """run() copies shared scripts."""
        hook = ConcreteHook(
            tmp_path,
            {},
            scripts=["check-remote-ahead.sh"],
        )
        hook._script_manager = MagicMock()
        hook._script_manager.copy_file.return_value = True

        result = hook.run()

        assert result == 0
        hook._script_manager.copy_file.assert_called_once_with("check-remote-ahead.sh", "scripts")

    def test_run_copies_configs(self, tmp_path: Path) -> None:
        """run() copies shared configs."""
        hook = ConcreteHook(
            tmp_path,
            {},
            configs=["poetry.toml"],
        )
        hook._config_manager = MagicMock()
        hook._config_manager.copy_file.return_value = True

        result = hook.run()

        assert result == 0
        hook._config_manager.copy_file.assert_called_once_with("poetry.toml", ".")

    def test_run_copies_justfile_modules(self, tmp_path: Path) -> None:
        """run() copies justfile modules."""
        from cookiecutter_hooks.shared_file_manager import CopyResult

        hook = ConcreteHook(
            tmp_path,
            {},
            justfile_modules=["common", "prek-hooks"],
        )
        hook._justfile_manager = MagicMock()
        # Mock copy_modules_with_result to return a successful CopyResult
        hook._justfile_manager.copy_modules_with_result.return_value = CopyResult(
            copied=[tmp_path / ".justfile-modules" / "common.just"],
            skipped=[],
            errors=[],
        )

        result = hook.run()

        assert result == 0
        hook._justfile_manager.copy_modules_with_result.assert_called_once_with(
            ["common", "prek-hooks"]
        )

    def test_run_renders_simple_templates(self, tmp_path: Path) -> None:
        """run() renders non-modular templates."""
        spec = TemplateSpec(
            "ensure-environment.sh.j2",
            "scripts/ensure-environment.sh",
        )
        hook = ConcreteHook(
            tmp_path,
            {},
            templates=[spec],
        )
        hook._template_manager = MagicMock()
        mock_result = MagicMock()
        mock_result.success = True
        hook._template_manager.render_template.return_value = mock_result

        result = hook.run()

        assert result == 0
        hook._template_manager.render_template.assert_called_once()

    def test_run_renders_modular_templates(self, tmp_path: Path) -> None:
        """run() renders modular templates with validation modules."""
        spec = TemplateSpec(
            "spack-ensure",
            "scripts/spack-ensure.sh",
            modules=["python"],
        )
        hook = ConcreteHook(
            tmp_path,
            {},
            templates=[spec],
        )
        hook._template_manager = MagicMock()
        mock_result = MagicMock()
        mock_result.success = True
        hook._template_manager.render_modular_script.return_value = mock_result

        result = hook.run()

        assert result == 0
        hook._template_manager.render_modular_script.assert_called_once_with(
            "spack-ensure",
            ["python"],
            "scripts/spack-ensure.sh",
            extra_context={},
        )

    def test_run_writes_log(self, tmp_path: Path) -> None:
        """run() writes log file."""
        hook = ConcreteHook(tmp_path, {})

        result = hook.run()

        assert result == 0
        log_path = tmp_path / ".cookiecutter_postgen.log"
        assert log_path.exists()

    def test_run_returns_nonzero_on_script_error(self, tmp_path: Path) -> None:
        """run() returns non-zero when script copying fails."""
        hook = ConcreteHook(
            tmp_path,
            {},
            scripts=["nonexistent.sh"],
        )
        hook._script_manager = MagicMock()
        hook._script_manager.copy_file.return_value = False
        hook._script_manager.errors = ["File not found: nonexistent.sh"]

        result = hook.run()

        assert result == 1

    def test_run_returns_nonzero_on_template_error(self, tmp_path: Path) -> None:
        """run() returns non-zero when template rendering fails."""
        spec = TemplateSpec(
            "broken.j2",
            "output.sh",
        )
        hook = ConcreteHook(
            tmp_path,
            {},
            templates=[spec],
        )
        hook._template_manager = MagicMock()
        mock_result = MagicMock()
        mock_result.success = False
        mock_result.errors = ["Template syntax error"]
        hook._template_manager.render_template.return_value = mock_result

        result = hook.run()

        assert result == 1


class TestBasePostGenHookIntegration:
    """Integration tests with real file system."""

    def test_full_hook_execution(self, tmp_path: Path) -> None:
        """Full hook execution with real managers (no mocks)."""
        # Create a minimal hook that doesn't require external files
        hook = ConcreteHook(
            tmp_path,
            {"project_name": "test-project"},
        )

        result = hook.run()

        assert result == 0
        # Log file should be created
        assert (tmp_path / ".cookiecutter_postgen.log").exists()

    def test_hook_with_monorepo_context(self, tmp_path: Path) -> None:
        """Hook execution in monorepo context skips git init."""
        hook = ConcreteHook(
            tmp_path,
            {},
            scripts=["check-remote-ahead.sh"],
        )

        with patch.dict(os.environ, {"MONOREPO_BUILDER": "1"}):
            # Should not fail even if scripts don't exist
            # because skip_shared_scripts would typically be True
            result = hook.run(skip_shared_scripts=True)

        assert result == 0
