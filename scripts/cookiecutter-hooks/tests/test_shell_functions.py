"""Tests for shell script functions via subprocess.

These tests verify the shell functions in shared-scripts/ work correctly
by sourcing the scripts and calling individual functions.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

# Path to the shared-scripts directory
SHARED_SCRIPTS_DIR = Path(__file__).parent.parent.parent / "shared-scripts"
MAMBA_SCRIPT = SHARED_SCRIPTS_DIR / "mamba-ensure.sh"


class TestDetectPlatform:
    """Tests for detect_platform() function."""

    def test_detect_platform_returns_valid_value(self) -> None:
        """Test platform detection returns linux or osx."""
        result = subprocess.run(
            ["bash", "-c", f"source {MAMBA_SCRIPT} && detect_platform"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        platform = result.stdout.strip()
        assert platform in ["linux", "osx"], f"Unexpected platform: {platform}"

    @pytest.mark.skipif(sys.platform != "linux", reason="Linux-specific test")
    def test_detect_platform_linux(self) -> None:
        """Test platform detection on Linux returns 'linux'."""
        result = subprocess.run(
            ["bash", "-c", f"source {MAMBA_SCRIPT} && detect_platform"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert result.stdout.strip() == "linux"

    @pytest.mark.skipif(sys.platform != "darwin", reason="macOS-specific test")
    def test_detect_platform_macos(self) -> None:
        """Test platform detection on macOS returns 'osx'."""
        result = subprocess.run(
            ["bash", "-c", f"source {MAMBA_SCRIPT} && detect_platform"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert result.stdout.strip() == "osx"


class TestDetectArchitecture:
    """Tests for detect_architecture() function."""

    def test_detect_architecture_returns_valid_value(self) -> None:
        """Test architecture detection returns a valid architecture string."""
        result = subprocess.run(
            ["bash", "-c", f"source {MAMBA_SCRIPT} && detect_architecture"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        arch = result.stdout.strip()
        valid_archs = ["64", "aarch64", "arm64", "ppc64le"]
        assert arch in valid_archs, f"Unexpected architecture: {arch}"


class TestVerifyChecksum:
    """Tests for verify_checksum() function."""

    def test_verify_checksum_valid(self, tmp_path: Path) -> None:
        """Test checksum verification with valid checksum."""
        test_file = tmp_path / "test-binary"
        test_file.write_bytes(b"test content")

        # Compute expected checksum using available tool
        if subprocess.run(["which", "sha256sum"], capture_output=True).returncode == 0:
            result = subprocess.run(
                ["sha256sum", str(test_file)],
                capture_output=True,
                text=True,
            )
        else:
            result = subprocess.run(
                ["shasum", "-a", "256", str(test_file)],
                capture_output=True,
                text=True,
            )
        expected_hash = result.stdout.split()[0]

        # Verify checksum function works
        result = subprocess.run(
            [
                "bash",
                "-c",
                f"source {MAMBA_SCRIPT} && verify_checksum {test_file} {expected_hash}",
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert (
            "verified successfully" in result.stdout.lower()
            or "verified successfully" in result.stderr.lower()
        )

    def test_verify_checksum_invalid(self, tmp_path: Path) -> None:
        """Test checksum verification fails with invalid checksum."""
        test_file = tmp_path / "test-binary"
        test_file.write_bytes(b"test content")

        invalid_hash = "0" * 64  # 64 zeros is not the correct hash

        result = subprocess.run(
            [
                "bash",
                "-c",
                f"source {MAMBA_SCRIPT} && verify_checksum {test_file} {invalid_hash}",
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0
        assert "failed" in result.stderr.lower()


class TestGuardPattern:
    """Tests for the guard pattern that prevents main from running when sourced."""

    def test_sourcing_does_not_execute_main(self) -> None:
        """Test that sourcing the script does not execute main function."""
        # When sourced, the script should NOT produce any installation output
        result = subprocess.run(
            ["bash", "-c", f"source {MAMBA_SCRIPT} && echo 'SOURCE_SUCCESS'"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "SOURCE_SUCCESS" in result.stdout
        # Should NOT contain installation messages
        assert "Installing micromamba" not in result.stdout
        assert "Installing micromamba" not in result.stderr

    def test_functions_available_when_sourced(self) -> None:
        """Test that functions are available after sourcing."""
        cmd = (
            f"source {MAMBA_SCRIPT} && "
            "type detect_platform && type detect_architecture && type verify_checksum"
        )
        result = subprocess.run(
            ["bash", "-c", cmd],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "function" in result.stdout.lower()
