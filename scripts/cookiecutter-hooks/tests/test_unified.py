"""Tests for cookiecutter_hooks.env_managers.unified module."""

from __future__ import annotations

from pathlib import Path

import pytest
from cookiecutter_hooks.env_managers.unified import (
    EnvManagerConfig,
    generate_ensure_environment_content,
    generate_ensure_environment_script,
    generate_run_in_env_content,
    generate_run_in_env_script,
    remove_unused_ensure_scripts,
)


class TestEnvManagerConfig:
    """Tests for the EnvManagerConfig dataclass."""

    def test_default_all_disabled(self) -> None:
        config = EnvManagerConfig()
        assert config.use_spack is False
        assert config.use_mise is False
        assert config.use_mamba is False
        assert config.use_pyenv is False
        assert config.use_vcpkg is False

    def test_any_enabled_when_none(self) -> None:
        config = EnvManagerConfig()
        assert config.any_enabled() is False

    def test_any_enabled_when_spack(self) -> None:
        config = EnvManagerConfig(use_spack=True)
        assert config.any_enabled() is True

    def test_any_enabled_when_multiple(self) -> None:
        config = EnvManagerConfig(use_spack=True, use_mise=True)
        assert config.any_enabled() is True

    def test_frozen(self) -> None:
        config = EnvManagerConfig()
        with pytest.raises(AttributeError):
            config.use_spack = True  # type: ignore[misc]


class TestGenerateEnsureEnvironmentContent:
    """Tests for generate_ensure_environment_content function."""

    def test_header_always_present(self) -> None:
        config = EnvManagerConfig()
        content = generate_ensure_environment_content(config)
        assert "ensure-environment.sh" in content
        assert "_PROJECT_ENV_LOADED" in content
        assert "PROJECT_ROOT" in content

    def test_footer_always_present(self) -> None:
        config = EnvManagerConfig()
        content = generate_ensure_environment_content(config)
        assert ".venv/bin" in content
        assert "VIRTUAL_ENV" in content

    def test_spack_fragment_when_enabled(self) -> None:
        config = EnvManagerConfig(use_spack=True)
        content = generate_ensure_environment_content(config)
        assert "_activate_spack" in content
        assert ".spack-activate.sh" in content
        assert "spack-ensure.sh" in content

    def test_spack_fragment_when_disabled(self) -> None:
        config = EnvManagerConfig(use_spack=False)
        content = generate_ensure_environment_content(config)
        assert "_activate_spack" not in content

    def test_mise_fragment_when_enabled(self) -> None:
        config = EnvManagerConfig(use_mise=True)
        content = generate_ensure_environment_content(config)
        assert "_activate_mise" in content
        assert "mise activate" in content
        assert "mise/shims" in content

    def test_mise_fragment_when_disabled(self) -> None:
        config = EnvManagerConfig(use_mise=False)
        content = generate_ensure_environment_content(config)
        assert "_activate_mise" not in content

    def test_mamba_fragment_when_enabled(self) -> None:
        config = EnvManagerConfig(use_mamba=True)
        content = generate_ensure_environment_content(config)
        assert "_activate_mamba" in content
        assert "mamba.sh" in content
        assert ".mamba-activate.sh" in content

    def test_mamba_fragment_when_disabled(self) -> None:
        config = EnvManagerConfig(use_mamba=False)
        content = generate_ensure_environment_content(config)
        assert "_activate_mamba" not in content

    def test_pyenv_fragment_when_enabled(self) -> None:
        config = EnvManagerConfig(use_pyenv=True)
        content = generate_ensure_environment_content(config)
        assert "_activate_pyenv" in content
        assert "PYENV_ROOT" in content
        assert "pyenv init" in content

    def test_pyenv_fragment_when_disabled(self) -> None:
        config = EnvManagerConfig(use_pyenv=False)
        content = generate_ensure_environment_content(config)
        assert "_activate_pyenv" not in content

    def test_vcpkg_fragment_when_enabled(self) -> None:
        config = EnvManagerConfig(use_vcpkg=True)
        content = generate_ensure_environment_content(config)
        assert "_activate_vcpkg" in content
        assert "VCPKG_ROOT" in content

    def test_vcpkg_fragment_when_disabled(self) -> None:
        config = EnvManagerConfig(use_vcpkg=False)
        content = generate_ensure_environment_content(config)
        assert "_activate_vcpkg" not in content

    def test_multiple_managers_enabled(self) -> None:
        config = EnvManagerConfig(use_spack=True, use_mise=True, use_mamba=True)
        content = generate_ensure_environment_content(config)
        assert "_activate_spack" in content
        assert "_activate_mise" in content
        assert "_activate_mamba" in content


class TestGenerateRunInEnvContent:
    """Tests for generate_run_in_env_content function."""

    def test_shebang_present(self) -> None:
        content = generate_run_in_env_content()
        assert content.startswith("#!/usr/bin/env bash")

    def test_sources_ensure_environment(self) -> None:
        content = generate_run_in_env_content()
        assert "ensure-environment.sh" in content

    def test_exec_command(self) -> None:
        content = generate_run_in_env_content()
        assert 'exec "$@"' in content


class TestGenerateEnsureEnvironmentScript:
    """Tests for generate_ensure_environment_script function."""

    def test_creates_script_file(self, tmp_path: Path) -> None:
        config = EnvManagerConfig(use_spack=True)
        script_path = generate_ensure_environment_script(tmp_path, config)

        assert script_path.exists()
        assert script_path.name == "ensure-environment.sh"
        assert script_path.parent.name == "scripts"

    def test_script_is_executable(self, tmp_path: Path) -> None:
        config = EnvManagerConfig()
        script_path = generate_ensure_environment_script(tmp_path, config)

        assert script_path.stat().st_mode & 0o755

    def test_creates_scripts_directory(self, tmp_path: Path) -> None:
        config = EnvManagerConfig()
        script_path = generate_ensure_environment_script(tmp_path, config)

        assert (tmp_path / "scripts").is_dir()
        assert script_path.parent == tmp_path / "scripts"

    def test_content_matches_config(self, tmp_path: Path) -> None:
        config = EnvManagerConfig(use_mise=True)
        script_path = generate_ensure_environment_script(tmp_path, config)

        content = script_path.read_text()
        assert "_activate_mise" in content
        assert "_activate_spack" not in content


class TestGenerateRunInEnvScript:
    """Tests for generate_run_in_env_script function."""

    def test_creates_script_file(self, tmp_path: Path) -> None:
        script_path = generate_run_in_env_script(tmp_path)

        assert script_path.exists()
        assert script_path.name == "run-in-env.sh"
        assert script_path.parent.name == "scripts"

    def test_script_is_executable(self, tmp_path: Path) -> None:
        script_path = generate_run_in_env_script(tmp_path)

        assert script_path.stat().st_mode & 0o755

    def test_creates_scripts_directory(self, tmp_path: Path) -> None:
        script_path = generate_run_in_env_script(tmp_path)

        assert (tmp_path / "scripts").is_dir()
        assert script_path.parent == tmp_path / "scripts"


class TestRemoveUnusedEnsureScripts:
    """Tests for remove_unused_ensure_scripts function."""

    def test_removes_spack_script_when_disabled(self, tmp_path: Path) -> None:
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        spack_script = scripts_dir / "spack-ensure.sh"
        spack_script.touch()

        config = EnvManagerConfig(use_spack=False)
        messages = remove_unused_ensure_scripts(tmp_path, config)

        assert not spack_script.exists()
        assert any("spack-ensure.sh" in msg for msg in messages)

    def test_keeps_spack_script_when_enabled(self, tmp_path: Path) -> None:
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        spack_script = scripts_dir / "spack-ensure.sh"
        spack_script.touch()

        config = EnvManagerConfig(use_spack=True)
        messages = remove_unused_ensure_scripts(tmp_path, config)

        assert spack_script.exists()
        assert not any("spack-ensure.sh" in msg for msg in messages)

    def test_removes_mise_script_when_disabled(self, tmp_path: Path) -> None:
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        mise_script = scripts_dir / "mise-ensure.sh"
        mise_script.touch()

        config = EnvManagerConfig(use_mise=False)
        messages = remove_unused_ensure_scripts(tmp_path, config)

        assert not mise_script.exists()
        assert any("mise-ensure.sh" in msg for msg in messages)

    def test_removes_mamba_script_when_disabled(self, tmp_path: Path) -> None:
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        mamba_script = scripts_dir / "mamba-ensure.sh"
        mamba_script.touch()

        config = EnvManagerConfig(use_mamba=False)
        messages = remove_unused_ensure_scripts(tmp_path, config)

        assert not mamba_script.exists()
        assert any("mamba-ensure.sh" in msg for msg in messages)

    def test_handles_nonexistent_scripts(self, tmp_path: Path) -> None:
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()

        config = EnvManagerConfig()
        messages = remove_unused_ensure_scripts(tmp_path, config)

        # Should not raise and should return empty list
        assert messages == []

    def test_removes_multiple_scripts(self, tmp_path: Path) -> None:
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        (scripts_dir / "spack-ensure.sh").touch()
        (scripts_dir / "mise-ensure.sh").touch()
        (scripts_dir / "mamba-ensure.sh").touch()

        config = EnvManagerConfig()  # All disabled
        messages = remove_unused_ensure_scripts(tmp_path, config)

        assert not (scripts_dir / "spack-ensure.sh").exists()
        assert not (scripts_dir / "mise-ensure.sh").exists()
        assert not (scripts_dir / "mamba-ensure.sh").exists()
        assert len(messages) == 3
