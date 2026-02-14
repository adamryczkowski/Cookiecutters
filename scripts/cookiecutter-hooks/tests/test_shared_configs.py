"""Tests for SharedConfigManager."""

from __future__ import annotations

import stat
from pathlib import Path

import pytest
from cookiecutter_hooks.shared_configs import SharedConfigManager


@pytest.fixture
def temp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory."""
    project = tmp_path / "test-project"
    project.mkdir()
    return project


@pytest.fixture
def temp_source_with_configs(tmp_path: Path) -> Path:
    """Create a temporary source directory with config files."""
    source_dir = tmp_path / "shared-configs"
    source_dir.mkdir()

    # Create sample config
    config1 = source_dir / "poetry.toml"
    config1.write_text("[virtualenvs]\nin-project = true\n")

    return source_dir


class TestSharedConfigManager:
    """Tests for SharedConfigManager class."""

    def test_get_available_files(self, temp_project: Path, temp_source_with_configs: Path) -> None:
        """Test that available configs are returned correctly."""
        manager = SharedConfigManager(temp_project, temp_source_with_configs)
        available = manager.get_available_files()

        assert "poetry.toml" in available

    def test_copy_config_not_executable(
        self, temp_project: Path, temp_source_with_configs: Path
    ) -> None:
        """Test that copied configs do NOT have executable permission."""
        manager = SharedConfigManager(temp_project, temp_source_with_configs)

        result = manager.copy_file("poetry.toml", ".")

        assert result is True
        target_path = temp_project / "poetry.toml"
        assert target_path.exists()

        # Check that it's NOT executable
        mode = target_path.stat().st_mode
        assert not (mode & stat.S_IXUSR), "Config should NOT be executable by owner"
        assert not (mode & stat.S_IXGRP), "Config should NOT be executable by group"
        assert not (mode & stat.S_IXOTH), "Config should NOT be executable by others"

    def test_copy_config_preserves_content(
        self, temp_project: Path, temp_source_with_configs: Path
    ) -> None:
        """Test that copied config preserves content."""
        manager = SharedConfigManager(temp_project, temp_source_with_configs)

        result = manager.copy_file("poetry.toml", ".")

        assert result is True
        target_path = temp_project / "poetry.toml"
        content = target_path.read_text()
        assert "[virtualenvs]" in content
        assert "in-project = true" in content

    def test_copy_config_to_subdirectory(
        self, temp_project: Path, temp_source_with_configs: Path
    ) -> None:
        """Test copying config to a subdirectory."""
        manager = SharedConfigManager(temp_project, temp_source_with_configs)

        result = manager.copy_file("poetry.toml", "config")

        assert result is True
        target_path = temp_project / "config" / "poetry.toml"
        assert target_path.exists()

    def test_default_source_dir(self, temp_project: Path) -> None:
        """Test that default source directory points to shared-configs."""
        manager = SharedConfigManager(temp_project)
        default_dir = manager.get_default_source_dir()

        # Should point to scripts/shared-configs relative to the module
        assert default_dir.name == "shared-configs"
        assert "scripts" in str(default_dir)

    def test_copy_files_batch(self, temp_project: Path, temp_source_with_configs: Path) -> None:
        """Test copying multiple configs at once."""
        manager = SharedConfigManager(temp_project, temp_source_with_configs)

        result = manager.copy_files(["poetry.toml"], ".")

        assert result.success is True
        assert len(result.copied) == 1
        assert (temp_project / "poetry.toml").exists()


class TestSharedConfigManagerIntegration:
    """Integration tests using real shared-configs directory."""

    @pytest.fixture
    def real_source_dir(self) -> Path:
        """Get the real shared-configs directory."""
        # Navigate from test file to shared-configs
        return Path(__file__).parent.parent.parent / "shared-configs"

    def test_real_configs_exist(self, real_source_dir: Path) -> None:
        """Verify that real shared configs exist."""
        assert (real_source_dir / "poetry.toml").exists()

    def test_copy_real_config(self, temp_project: Path, real_source_dir: Path) -> None:
        """Test copying a real config file."""
        manager = SharedConfigManager(temp_project, real_source_dir)

        result = manager.copy_file("poetry.toml", ".")

        assert result is True
        target = temp_project / "poetry.toml"
        assert target.exists()

        # Verify content
        content = target.read_text()
        assert "[virtualenvs]" in content
        assert "in-project = true" in content

        # Verify it's NOT executable
        mode = target.stat().st_mode
        assert not (mode & stat.S_IXUSR)
