"""Tests for cookiecutter_hooks.env_managers module."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from cookiecutter_hooks.env_managers import (
    EnvManager,
    MambaManager,
    MiseManager,
    SpackManager,
)


class TestEnvManagerBase:
    """Tests for the EnvManager abstract base class."""

    def test_cannot_instantiate_abstract_class(self) -> None:
        with pytest.raises(TypeError):
            EnvManager()  # type: ignore[abstract]


class TestSpackManager:
    """Tests for the SpackManager class."""

    def test_name_is_spack(self) -> None:
        manager = SpackManager()
        assert manager.name == "spack"

    def test_get_config_files(self) -> None:
        manager = SpackManager()
        config_files = manager.get_config_files()
        assert "spack.yaml" in config_files
        assert "spack.lock" in config_files

    def test_is_available_when_in_path(self) -> None:
        manager = SpackManager()
        with patch("shutil.which", return_value="/usr/bin/spack"):
            assert manager.is_available() is True

    def test_is_available_when_not_in_path_but_local(self, tmp_path: Path) -> None:
        manager = SpackManager()
        with (
            patch("shutil.which", return_value=None),
            patch.object(Path, "home", return_value=tmp_path),
        ):
            # Create the local spack installation
            spack_bin = tmp_path / ".local" / "share" / "spack" / "bin" / "spack"
            spack_bin.parent.mkdir(parents=True)
            spack_bin.touch()
            assert manager.is_available() is True

    def test_is_available_when_not_installed(self, tmp_path: Path) -> None:
        manager = SpackManager()
        with (
            patch("shutil.which", return_value=None),
            patch.object(Path, "home", return_value=tmp_path),
        ):
            assert manager.is_available() is False

    def test_is_environment_ready_when_all_files_exist(self, tmp_path: Path) -> None:
        manager = SpackManager(readiness_check="python3")

        # Create required files and directories
        (tmp_path / ".spack-env").mkdir()
        (tmp_path / "spack.lock").touch()
        (tmp_path / ".spack-activate.sh").touch()

        # Create the readiness check binary
        view_bin = tmp_path / ".spack-env" / "view" / "bin"
        view_bin.mkdir(parents=True)
        python_bin = view_bin / "python3"
        python_bin.touch()
        python_bin.chmod(0o755)

        assert manager.is_environment_ready(tmp_path) is True

    def test_is_environment_ready_when_missing_spack_env(self, tmp_path: Path) -> None:
        manager = SpackManager()

        (tmp_path / "spack.lock").touch()
        (tmp_path / ".spack-activate.sh").touch()

        assert manager.is_environment_ready(tmp_path) is False

    def test_is_environment_ready_when_missing_lock(self, tmp_path: Path) -> None:
        manager = SpackManager()

        (tmp_path / ".spack-env").mkdir()
        (tmp_path / ".spack-activate.sh").touch()

        assert manager.is_environment_ready(tmp_path) is False

    def test_is_environment_ready_when_missing_binary(self, tmp_path: Path) -> None:
        manager = SpackManager(readiness_check="python3")

        (tmp_path / ".spack-env").mkdir()
        (tmp_path / "spack.lock").touch()
        (tmp_path / ".spack-activate.sh").touch()

        # Create view/bin but not the binary
        view_bin = tmp_path / ".spack-env" / "view" / "bin"
        view_bin.mkdir(parents=True)

        assert manager.is_environment_ready(tmp_path) is False

    def test_get_activation_script_content(self) -> None:
        manager = SpackManager()
        content = manager.get_activation_script_content()
        assert "spack env activate" in content
        assert "SPACK_USER_DIR" in content

    def test_get_ensure_script_content(self) -> None:
        manager = SpackManager()
        content = manager.get_ensure_script_content(readiness_check="python3")
        assert "spack-ensure" in content
        assert "python3" in content

    def test_get_ensure_script_content_custom_check(self) -> None:
        manager = SpackManager(readiness_check="g++")
        content = manager.get_ensure_script_content()
        assert "g++" in content

    def test_generate_activation_script(self, tmp_path: Path) -> None:
        manager = SpackManager()
        script_path = manager.generate_activation_script(tmp_path)

        assert script_path.exists()
        assert script_path.name == ".spack-activate.sh"
        assert script_path.stat().st_mode & 0o755

    def test_generate_ensure_script(self, tmp_path: Path) -> None:
        manager = SpackManager()
        script_path = manager.generate_ensure_script(tmp_path)

        assert script_path.exists()
        assert script_path.name == "spack-ensure.sh"
        assert script_path.parent.name == "scripts"
        assert script_path.stat().st_mode & 0o755


class TestMiseManager:
    """Tests for the MiseManager class."""

    def test_name_is_mise(self) -> None:
        manager = MiseManager()
        assert manager.name == "mise"

    def test_get_config_files(self) -> None:
        manager = MiseManager()
        config_files = manager.get_config_files()
        assert "mise.toml" in config_files
        assert ".mise.toml" in config_files

    def test_is_available_when_in_path(self) -> None:
        manager = MiseManager()
        with patch("shutil.which", return_value="/usr/bin/mise"):
            assert manager.is_available() is True

    def test_is_available_when_not_installed(self) -> None:
        manager = MiseManager()
        with patch("shutil.which", return_value=None):
            assert manager.is_available() is False

    def test_is_environment_ready_when_no_config(self, tmp_path: Path) -> None:
        manager = MiseManager()
        assert manager.is_environment_ready(tmp_path) is False

    def test_is_environment_ready_when_mise_not_available(self, tmp_path: Path) -> None:
        manager = MiseManager()
        (tmp_path / "mise.toml").touch()

        with patch("shutil.which", return_value=None):
            assert manager.is_environment_ready(tmp_path) is False

    def test_get_activation_script_content(self) -> None:
        manager = MiseManager()
        content = manager.get_activation_script_content()
        assert "mise activate" in content

    def test_get_ensure_script_content(self) -> None:
        manager = MiseManager()
        content = manager.get_ensure_script_content()
        assert "mise-ensure" in content
        assert "mise install" in content

    def test_generate_activation_script(self, tmp_path: Path) -> None:
        manager = MiseManager()
        script_path = manager.generate_activation_script(tmp_path)

        assert script_path.exists()
        assert script_path.name == ".mise-activate.sh"
        assert script_path.stat().st_mode & 0o755

    def test_generate_ensure_script(self, tmp_path: Path) -> None:
        manager = MiseManager()
        script_path = manager.generate_ensure_script(tmp_path)

        assert script_path.exists()
        assert script_path.name == "mise-ensure.sh"
        assert script_path.parent.name == "scripts"
        assert script_path.stat().st_mode & 0o755


class TestMambaManager:
    """Tests for the MambaManager class."""

    def test_name_is_mamba(self) -> None:
        manager = MambaManager()
        assert manager.name == "mamba"

    def test_get_config_files(self) -> None:
        manager = MambaManager()
        config_files = manager.get_config_files()
        assert "environment.yml" in config_files
        assert "environment.yaml" in config_files

    def test_is_available_when_micromamba_in_path(self) -> None:
        manager = MambaManager()
        with patch(
            "shutil.which",
            side_effect=lambda x: "/usr/bin/micromamba" if x == "micromamba" else None,
        ):
            assert manager.is_available() is True

    def test_is_available_when_mamba_in_path(self) -> None:
        manager = MambaManager()
        with patch(
            "shutil.which",
            side_effect=lambda x: "/usr/bin/mamba" if x == "mamba" else None,
        ):
            assert manager.is_available() is True

    def test_is_available_when_local_micromamba(self, tmp_path: Path) -> None:
        manager = MambaManager()
        with (
            patch("shutil.which", return_value=None),
            patch.object(Path, "home", return_value=tmp_path),
        ):
            # Create the local micromamba installation
            micromamba_bin = tmp_path / ".local" / "bin" / "micromamba"
            micromamba_bin.parent.mkdir(parents=True)
            micromamba_bin.touch()
            assert manager.is_available() is True

    def test_is_available_when_not_installed(self, tmp_path: Path) -> None:
        manager = MambaManager()
        with (
            patch("shutil.which", return_value=None),
            patch.object(Path, "home", return_value=tmp_path),
        ):
            assert manager.is_available() is False

    def test_is_environment_ready_when_no_env_file(self, tmp_path: Path) -> None:
        manager = MambaManager()
        assert manager.is_environment_ready(tmp_path) is False

    def test_is_environment_ready_when_no_env_dir(self, tmp_path: Path) -> None:
        manager = MambaManager()
        (tmp_path / "environment.yml").touch()
        assert manager.is_environment_ready(tmp_path) is False

    def test_is_environment_ready_when_all_present(self, tmp_path: Path) -> None:
        manager = MambaManager(readiness_check="python3")

        (tmp_path / "environment.yml").touch()
        env_dir = tmp_path / ".mamba-env"
        env_dir.mkdir()

        # Create the readiness check binary
        bin_dir = env_dir / "bin"
        bin_dir.mkdir()
        python_bin = bin_dir / "python3"
        python_bin.touch()
        python_bin.chmod(0o755)

        assert manager.is_environment_ready(tmp_path) is True

    def test_get_activation_script_content(self) -> None:
        manager = MambaManager()
        content = manager.get_activation_script_content()
        assert "micromamba" in content or "mamba" in content
        assert ".mamba-env" in content

    def test_get_ensure_script_content(self) -> None:
        manager = MambaManager()
        content = manager.get_ensure_script_content(readiness_check="python3")
        assert "mamba-ensure" in content
        assert "python3" in content

    def test_get_ensure_script_content_custom_check(self) -> None:
        manager = MambaManager(readiness_check="pip")
        content = manager.get_ensure_script_content()
        assert "pip" in content

    def test_generate_activation_script(self, tmp_path: Path) -> None:
        manager = MambaManager()
        script_path = manager.generate_activation_script(tmp_path)

        assert script_path.exists()
        assert script_path.name == ".mamba-activate.sh"
        assert script_path.stat().st_mode & 0o755

    def test_generate_ensure_script(self, tmp_path: Path) -> None:
        manager = MambaManager()
        script_path = manager.generate_ensure_script(tmp_path)

        assert script_path.exists()
        assert script_path.name == "mamba-ensure.sh"
        assert script_path.parent.name == "scripts"
        assert script_path.stat().st_mode & 0o755
