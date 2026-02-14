"""Tests for SharedScriptManager."""

from __future__ import annotations

import json
import stat
from pathlib import Path

import pytest
from cookiecutter_hooks.shared_scripts import SharedScriptManager
from cookiecutter_hooks.verify_manifest import VerifyResult


@pytest.fixture
def temp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory."""
    project = tmp_path / "test-project"
    project.mkdir()
    return project


@pytest.fixture
def temp_source_with_manifest(tmp_path: Path) -> Path:
    """Create a temporary source directory with scripts and manifest."""
    source_dir = tmp_path / "shared-scripts"
    source_dir.mkdir()

    # Create sample scripts
    script1 = source_dir / "check-remote-ahead.sh"
    script1.write_text("#!/bin/bash\necho 'check remote'\n")

    script2 = source_dir / "run-in-env.sh"
    script2.write_text("#!/bin/bash\necho 'run in env'\n")

    script3 = source_dir / "mamba-ensure.sh"
    script3.write_text("#!/bin/bash\necho 'mamba ensure'\n")

    script4 = source_dir / "rust-ensure.sh"
    script4.write_text("#!/bin/bash\necho 'rust ensure'\n")

    # Compute actual checksums
    import hashlib

    def compute_sha256(path: Path) -> str:
        sha256_hash = hashlib.sha256()
        with path.open("rb") as f:
            sha256_hash.update(f.read())
        return sha256_hash.hexdigest()

    # Create manifest with correct checksums
    manifest = {
        "version": "1.0.0",
        "description": "Test manifest",
        "files": {
            "check-remote-ahead.sh": {
                "sha256": compute_sha256(script1),
                "description": "Check if remote branch is ahead",
            },
            "run-in-env.sh": {
                "sha256": compute_sha256(script2),
                "description": "Run command in project environment",
            },
            "mamba-ensure.sh": {
                "sha256": compute_sha256(script3),
                "description": "Ensure mamba environment is ready",
            },
            "rust-ensure.sh": {
                "sha256": compute_sha256(script4),
                "description": "Ensure Rust toolchain is ready",
            },
        },
    }
    (source_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))

    return source_dir


class TestSharedScriptManager:
    """Tests for SharedScriptManager class."""

    def test_get_available_files(self, temp_project: Path, temp_source_with_manifest: Path) -> None:
        """Test that available scripts are returned correctly."""
        manager = SharedScriptManager(temp_project, temp_source_with_manifest)
        available = manager.get_available_files()

        assert "check-remote-ahead.sh" in available
        assert "run-in-env.sh" in available
        assert "mamba-ensure.sh" in available
        assert "rust-ensure.sh" in available

    def test_copy_script_makes_executable(
        self, temp_project: Path, temp_source_with_manifest: Path
    ) -> None:
        """Test that copied scripts have executable permission."""
        manager = SharedScriptManager(temp_project, temp_source_with_manifest)

        result = manager.copy_file("check-remote-ahead.sh", "scripts")

        assert result is True
        target_path = temp_project / "scripts" / "check-remote-ahead.sh"
        assert target_path.exists()

        # Check executable permission
        mode = target_path.stat().st_mode
        assert mode & stat.S_IXUSR, "Script should be executable by owner"
        assert mode & stat.S_IXGRP, "Script should be executable by group"
        assert mode & stat.S_IXOTH, "Script should be executable by others"

    def test_copy_files_makes_all_executable(
        self, temp_project: Path, temp_source_with_manifest: Path
    ) -> None:
        """Test that all copied scripts have executable permission."""
        manager = SharedScriptManager(temp_project, temp_source_with_manifest)

        result = manager.copy_files(
            ["check-remote-ahead.sh", "run-in-env.sh"],
            "scripts",
        )

        assert result.success is True
        assert len(result.copied) == 2

        for copied_path in result.copied:
            mode = copied_path.stat().st_mode
            assert mode & stat.S_IXUSR, f"{copied_path.name} should be executable"

    def test_verify_checksums_all_valid(
        self, temp_project: Path, temp_source_with_manifest: Path
    ) -> None:
        """Test checksum verification when all files are valid."""
        manager = SharedScriptManager(temp_project, temp_source_with_manifest)

        # Copy all scripts
        manager.copy_files(
            ["check-remote-ahead.sh", "run-in-env.sh", "mamba-ensure.sh", "rust-ensure.sh"],
            "scripts",
        )

        result = manager.verify_checksums()

        assert isinstance(result, VerifyResult)
        assert result.success is True
        assert len(result.valid) == 4
        assert len(result.invalid) == 0
        assert len(result.missing) == 0

    def test_verify_checksums_detects_modified_file(
        self, temp_project: Path, temp_source_with_manifest: Path
    ) -> None:
        """Test that checksum verification detects modified files."""
        manager = SharedScriptManager(temp_project, temp_source_with_manifest)

        # Copy a script
        manager.copy_file("check-remote-ahead.sh", "scripts")

        # Modify the copied file
        target_path = temp_project / "scripts" / "check-remote-ahead.sh"
        target_path.write_text("#!/bin/bash\necho 'MODIFIED'\n")

        result = manager.verify_checksums()

        assert result.success is False
        assert len(result.invalid) == 1
        assert result.invalid[0][0] == "check-remote-ahead.sh"

    def test_verify_checksums_detects_missing_file(
        self, temp_project: Path, temp_source_with_manifest: Path
    ) -> None:
        """Test that checksum verification detects missing files."""
        manager = SharedScriptManager(temp_project, temp_source_with_manifest)

        # Copy a script then delete it
        manager.copy_file("check-remote-ahead.sh", "scripts")
        target_path = temp_project / "scripts" / "check-remote-ahead.sh"
        target_path.unlink()

        result = manager.verify_checksums()

        assert result.success is False
        assert len(result.missing) == 1
        assert "check-remote-ahead.sh" in result.missing

    def test_verify_checksums_only_checks_copied_files(
        self, temp_project: Path, temp_source_with_manifest: Path
    ) -> None:
        """Test that verify_checksums only checks files that were copied."""
        manager = SharedScriptManager(temp_project, temp_source_with_manifest)

        # Copy only one script
        manager.copy_file("check-remote-ahead.sh", "scripts")

        result = manager.verify_checksums()

        # Should only verify the one copied file
        assert result.success is True
        assert len(result.valid) == 1
        assert "check-remote-ahead.sh" in result.valid

    def test_default_source_dir(self, temp_project: Path) -> None:
        """Test that default source directory points to shared-scripts."""
        manager = SharedScriptManager(temp_project)
        default_dir = manager.get_default_source_dir()

        # Should point to scripts/shared-scripts relative to the module
        assert default_dir.name == "shared-scripts"
        assert "scripts" in str(default_dir)


class TestSharedScriptManagerIntegration:
    """Integration tests using real shared-scripts directory."""

    @pytest.fixture
    def real_source_dir(self) -> Path:
        """Get the real shared-scripts directory."""
        # Navigate from test file to shared-scripts
        return Path(__file__).parent.parent.parent / "shared-scripts"

    def test_real_scripts_exist(self, real_source_dir: Path) -> None:
        """Verify that real shared scripts exist."""
        assert (real_source_dir / "check-remote-ahead.sh").exists()
        assert (real_source_dir / "run-in-env.sh").exists()
        assert (real_source_dir / "mamba-ensure.sh").exists()
        assert (real_source_dir / "rust-ensure.sh").exists()
        assert (real_source_dir / "manifest.json").exists()

    def test_copy_real_script(self, temp_project: Path, real_source_dir: Path) -> None:
        """Test copying a real script."""
        manager = SharedScriptManager(temp_project, real_source_dir)

        result = manager.copy_file("check-remote-ahead.sh", "scripts")

        assert result is True
        target = temp_project / "scripts" / "check-remote-ahead.sh"
        assert target.exists()

        # Verify it's executable
        mode = target.stat().st_mode
        assert mode & stat.S_IXUSR

    def test_verify_real_checksums(self, temp_project: Path, real_source_dir: Path) -> None:
        """Test checksum verification with real scripts."""
        manager = SharedScriptManager(temp_project, real_source_dir)

        # Copy all scripts
        scripts = ["check-remote-ahead.sh", "run-in-env.sh", "mamba-ensure.sh", "rust-ensure.sh"]
        manager.copy_files(scripts, "scripts")

        result = manager.verify_checksums()

        assert result.success is True
        assert len(result.valid) == 4
