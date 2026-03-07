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
        next_steps: list[str] | None = None,
        files_to_remove: list[str] | None = None,
        directories_to_remove: list[str] | None = None,
        directories_to_create: list[tuple[str, bool]] | None = None,
        symlinks: list[tuple[str, str]] | None = None,
        executable_patterns: list[str] | None = None,
        trailing_newline_files: list[str] | None = None,
    ) -> None:
        super().__init__(project_root, cookiecutter_context)
        self._scripts = scripts or []
        self._configs = configs or []
        self._templates = templates or []
        self._justfile_modules = justfile_modules or []
        self._next_steps = next_steps or ["just setup", "just test"]
        self._files_to_remove = files_to_remove or []
        self._directories_to_remove = directories_to_remove or []
        self._directories_to_create = directories_to_create or []
        self._symlinks = symlinks or []
        self._executable_patterns = executable_patterns
        self._trailing_newline_files = trailing_newline_files

    def get_shared_scripts(self) -> list[str]:
        return self._scripts

    def get_shared_configs(self) -> list[str]:
        return self._configs

    def get_shared_templates(self) -> list[TemplateSpec]:
        return self._templates

    def get_justfile_modules(self) -> list[str]:
        return self._justfile_modules

    def get_next_steps(self) -> list[str]:
        return self._next_steps

    def get_files_to_remove(self) -> list[str]:
        return self._files_to_remove

    def get_directories_to_remove(self) -> list[str]:
        return self._directories_to_remove

    def get_directories_to_create(self) -> list[tuple[str, bool]]:
        return self._directories_to_create

    def get_symlinks(self) -> list[tuple[str, str]]:
        return self._symlinks

    def get_executable_patterns(self) -> list[str]:
        if self._executable_patterns is not None:
            return self._executable_patterns
        return super().get_executable_patterns()

    def get_trailing_newline_files(self) -> list[str]:
        if self._trailing_newline_files is not None:
            return self._trailing_newline_files
        return super().get_trailing_newline_files()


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


class TestTemplateSpecForceModular:
    """Tests for TemplateSpec force_modular field."""

    def test_force_modular_default_false(self) -> None:
        """force_modular defaults to False."""
        spec = TemplateSpec("template.j2", "output.sh")
        assert spec.force_modular is False

    def test_force_modular_can_be_set(self) -> None:
        """force_modular can be set to True."""
        spec = TemplateSpec("template.j2", "output.sh", force_modular=True)
        assert spec.force_modular is True

    def test_is_modular_true_when_force_modular(self) -> None:
        """is_modular returns True when force_modular is True even without modules."""
        spec = TemplateSpec("template.j2", "output.sh", force_modular=True)
        assert spec.modules == []
        assert spec.is_modular is True

    def test_is_modular_true_when_has_modules(self) -> None:
        """is_modular returns True when modules are specified."""
        spec = TemplateSpec("template.j2", "output.sh", modules=["python"])
        assert spec.is_modular is True

    def test_is_modular_false_when_neither(self) -> None:
        """is_modular returns False when no modules and force_modular is False."""
        spec = TemplateSpec("template.j2", "output.sh")
        assert spec.is_modular is False


class TestBasePostGenHookIsFeatureEnabled:
    """Tests for _is_feature_enabled helper method."""

    def test_returns_true_for_y(self, tmp_path: Path) -> None:
        """Returns True for 'y' value."""
        hook = ConcreteHook(tmp_path, {"use_feature": "y"})
        assert hook._is_feature_enabled("use_feature") is True

    def test_returns_true_for_yes(self, tmp_path: Path) -> None:
        """Returns True for 'yes' value."""
        hook = ConcreteHook(tmp_path, {"use_feature": "yes"})
        assert hook._is_feature_enabled("use_feature") is True

    def test_returns_true_for_true(self, tmp_path: Path) -> None:
        """Returns True for 'true' value."""
        hook = ConcreteHook(tmp_path, {"use_feature": "true"})
        assert hook._is_feature_enabled("use_feature") is True

    def test_returns_true_for_1(self, tmp_path: Path) -> None:
        """Returns True for '1' value."""
        hook = ConcreteHook(tmp_path, {"use_feature": "1"})
        assert hook._is_feature_enabled("use_feature") is True

    def test_returns_false_for_n(self, tmp_path: Path) -> None:
        """Returns False for 'n' value."""
        hook = ConcreteHook(tmp_path, {"use_feature": "n"})
        assert hook._is_feature_enabled("use_feature") is False

    def test_returns_false_for_missing_key(self, tmp_path: Path) -> None:
        """Returns False for missing key."""
        hook = ConcreteHook(tmp_path, {})
        assert hook._is_feature_enabled("use_feature") is False

    def test_case_insensitive(self, tmp_path: Path) -> None:
        """Comparison is case-insensitive."""
        hook = ConcreteHook(tmp_path, {"use_feature": "YES"})
        assert hook._is_feature_enabled("use_feature") is True


class TestBasePostGenHookDeclarativeMethods:
    """Tests for optional declarative methods with defaults."""

    def test_get_files_to_remove_default_empty(self, tmp_path: Path) -> None:
        """get_files_to_remove returns empty list by default."""
        hook = ConcreteHook(tmp_path, {})
        # ConcreteHook overrides, but we test the base behavior
        assert hook.get_files_to_remove() == []

    def test_get_directories_to_remove_default_empty(self, tmp_path: Path) -> None:
        """get_directories_to_remove returns empty list by default."""
        hook = ConcreteHook(tmp_path, {})
        assert hook.get_directories_to_remove() == []

    def test_get_directories_to_create_default_empty(self, tmp_path: Path) -> None:
        """get_directories_to_create returns empty list by default."""
        hook = ConcreteHook(tmp_path, {})
        assert hook.get_directories_to_create() == []

    def test_get_symlinks_default_empty(self, tmp_path: Path) -> None:
        """get_symlinks returns empty list by default."""
        hook = ConcreteHook(tmp_path, {})
        assert hook.get_symlinks() == []

    def test_get_executable_patterns_default(self, tmp_path: Path) -> None:
        """get_executable_patterns returns default patterns."""
        hook = ConcreteHook(tmp_path, {})
        assert hook.get_executable_patterns() == ["scripts/*.sh"]

    def test_get_trailing_newline_files_default(self, tmp_path: Path) -> None:
        """get_trailing_newline_files returns default files."""
        hook = ConcreteHook(tmp_path, {})
        expected = ["justfile", "spack.yaml", ".pre-commit-config.yaml", "pyproject.toml"]
        assert hook.get_trailing_newline_files() == expected


class TestBasePostGenHookRemoveFiles:
    """Tests for _remove_files method."""

    def test_removes_specified_files(self, tmp_path: Path) -> None:
        """Removes files specified by get_files_to_remove."""
        file1 = tmp_path / "file1.txt"
        file2 = tmp_path / "file2.txt"
        file1.write_text("content1")
        file2.write_text("content2")

        hook = ConcreteHook(
            tmp_path,
            {},
            files_to_remove=["file1.txt", "file2.txt"],
        )
        hook._remove_files()

        assert not file1.exists()
        assert not file2.exists()

    def test_handles_nonexistent_files(self, tmp_path: Path) -> None:
        """Handles nonexistent files gracefully."""
        hook = ConcreteHook(
            tmp_path,
            {},
            files_to_remove=["nonexistent.txt"],
        )
        # Should not raise
        hook._remove_files()


class TestBasePostGenHookRemoveDirectories:
    """Tests for _remove_directories method."""

    def test_removes_specified_directories(self, tmp_path: Path) -> None:
        """Removes directories specified by get_directories_to_remove."""
        dir1 = tmp_path / "dir1"
        dir1.mkdir()
        (dir1 / "file.txt").write_text("content")

        hook = ConcreteHook(
            tmp_path,
            {},
            directories_to_remove=["dir1"],
        )
        hook._remove_directories()

        assert not dir1.exists()


class TestBasePostGenHookCreateDirectories:
    """Tests for _create_directories method."""

    def test_creates_specified_directories(self, tmp_path: Path) -> None:
        """Creates directories specified by get_directories_to_create."""
        hook = ConcreteHook(
            tmp_path,
            {},
            directories_to_create=[("new_dir", False)],
        )
        hook._create_directories()

        assert (tmp_path / "new_dir").exists()
        assert not (tmp_path / "new_dir" / ".gitkeep").exists()

    def test_creates_directories_with_gitkeep(self, tmp_path: Path) -> None:
        """Creates directories with .gitkeep when specified."""
        hook = ConcreteHook(
            tmp_path,
            {},
            directories_to_create=[("empty_dir", True)],
        )
        hook._create_directories()

        assert (tmp_path / "empty_dir").exists()
        assert (tmp_path / "empty_dir" / ".gitkeep").exists()


class TestBasePostGenHookCreateSymlinks:
    """Tests for _create_symlinks method."""

    def test_creates_specified_symlinks(self, tmp_path: Path) -> None:
        """Creates symlinks specified by get_symlinks."""
        target = tmp_path / "target.txt"
        target.write_text("content")

        hook = ConcreteHook(
            tmp_path,
            {},
            symlinks=[("link.txt", "target.txt")],
        )
        hook._create_symlinks()

        link = tmp_path / "link.txt"
        assert link.is_symlink()


class TestBasePostGenHookEnsureTrailingNewlines:
    """Tests for _ensure_trailing_newlines method."""

    def test_normalizes_trailing_newlines(self, tmp_path: Path) -> None:
        """Normalizes trailing newlines in specified files."""
        justfile = tmp_path / "justfile"
        justfile.write_text("default:\n  echo hello")

        hook = ConcreteHook(
            tmp_path,
            {},
            trailing_newline_files=["justfile"],
        )
        hook._ensure_trailing_newlines()

        assert justfile.read_text() == "default:\n  echo hello\n"


class TestBasePostGenHookEnsureExecutableScripts:
    """Tests for _ensure_executable_scripts method."""

    def test_makes_scripts_executable(self, tmp_path: Path) -> None:
        """Makes scripts matching patterns executable."""
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        script = scripts_dir / "test.sh"
        script.write_text("#!/bin/bash\necho hello")

        hook = ConcreteHook(
            tmp_path,
            {},
            executable_patterns=["scripts/*.sh"],
        )
        hook._ensure_executable_scripts()

        import stat

        mode = script.stat().st_mode
        assert mode & stat.S_IXUSR  # User execute bit set


class TestBasePostGenHookPostRun:
    """Tests for post_run hook method."""

    def test_post_run_called_during_run(self, tmp_path: Path) -> None:
        """post_run is called during run()."""
        hook = ConcreteHook(tmp_path, {})
        hook.post_run = MagicMock()

        hook.run()

        hook.post_run.assert_called_once()


class TestBasePostGenHookGitInit:
    """Tests for _git_init method."""

    def test_git_init_skipped_in_monorepo(self, tmp_path: Path) -> None:
        """Git init is skipped in monorepo context."""
        hook = ConcreteHook(tmp_path, {})

        with patch.dict(os.environ, {"MONOREPO_BUILDER": "1"}):
            hook.run()

        # .git directory should not exist
        assert not (tmp_path / ".git").exists()

    def test_git_init_runs_outside_monorepo(self, tmp_path: Path) -> None:
        """Git init runs outside monorepo context."""
        hook = ConcreteHook(tmp_path, {})

        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("MONOREPO_BUILDER", None)
            hook.run()

        # .git directory should exist
        assert (tmp_path / ".git").exists()


class TestBasePostGenHookAddNextSteps:
    """Tests for _add_next_steps method."""

    def test_next_steps_logged(self, tmp_path: Path) -> None:
        """Next steps are logged."""
        hook = ConcreteHook(
            tmp_path,
            {},
            next_steps=["just setup", "just test"],
        )
        hook.run()

        log_content = (tmp_path / ".cookiecutter_postgen.log").read_text()
        assert "just setup" in log_content or "Next steps" in log_content


class TestBasePostGenHookFileGroupConstants:
    """Tests for common file group constants."""

    def test_spack_files_contains_expected(self) -> None:
        """SPACK_FILES contains spack.yaml and spack-ensure.sh."""
        assert "spack.yaml" in BasePostGenHook.SPACK_FILES
        assert "scripts/spack-ensure.sh" in BasePostGenHook.SPACK_FILES

    def test_direnv_files_contains_expected(self) -> None:
        """DIRENV_FILES contains .envrc."""
        assert ".envrc" in BasePostGenHook.DIRENV_FILES

    def test_brew_files_contains_expected(self) -> None:
        """BREW_FILES contains Brewfile and brew-ensure.sh."""
        assert "Brewfile" in BasePostGenHook.BREW_FILES
        assert "scripts/brew-ensure.sh" in BasePostGenHook.BREW_FILES

    def test_mamba_files_contains_expected(self) -> None:
        """MAMBA_FILES contains environment.yml and mamba-ensure.sh."""
        assert "environment.yml" in BasePostGenHook.MAMBA_FILES
        assert "scripts/mamba-ensure.sh" in BasePostGenHook.MAMBA_FILES
