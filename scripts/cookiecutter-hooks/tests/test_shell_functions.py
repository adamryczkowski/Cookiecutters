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
RUST_SCRIPT = SHARED_SCRIPTS_DIR / "rust-ensure.sh"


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


class TestGetRustVersion:
    """Tests for get_rust_version() function in rust-ensure.sh."""

    def test_version_from_spack_yaml(self, tmp_path: Path) -> None:
        """Test Rust version parsing from spack.yaml."""
        spack_yaml = tmp_path / "spack.yaml"
        spack_yaml.write_text("  - rust@1.75.0\n")

        result = subprocess.run(
            ["bash", "-c", f"cd {tmp_path} && source {RUST_SCRIPT} && get_rust_version"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert result.stdout.strip() == "1.75.0"

    def test_version_from_mise_toml_fallback(self, tmp_path: Path) -> None:
        """Test Rust version parsing from mise.toml when spack.yaml is absent."""
        mise_toml = tmp_path / "mise.toml"
        mise_toml.write_text('[tools]\nrust = "1.75.0"\n')

        result = subprocess.run(
            ["bash", "-c", f"cd {tmp_path} && source {RUST_SCRIPT} && get_rust_version"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert result.stdout.strip() == "1.75.0"

    def test_version_from_mise_toml_with_version_key(self, tmp_path: Path) -> None:
        """Test Rust version parsing from mise.toml with version = syntax."""
        mise_toml = tmp_path / "mise.toml"
        mise_toml.write_text('[tools.rust]\nversion = "1.82.0"\n')

        result = subprocess.run(
            ["bash", "-c", f"cd {tmp_path} && source {RUST_SCRIPT} && get_rust_version"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert result.stdout.strip() == "1.82.0"

    def test_no_version_file_returns_empty(self, tmp_path: Path) -> None:
        """Test graceful fallback when no version file exists."""
        result = subprocess.run(
            ["bash", "-c", f"cd {tmp_path} && source {RUST_SCRIPT} && get_rust_version"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert result.stdout.strip() == ""

    def test_spack_yaml_takes_priority_over_mise_toml(self, tmp_path: Path) -> None:
        """Test that spack.yaml is preferred over mise.toml."""
        spack_yaml = tmp_path / "spack.yaml"
        spack_yaml.write_text("  - rust@1.75.0\n")
        mise_toml = tmp_path / "mise.toml"
        mise_toml.write_text('[tools]\nrust = "1.80.0"\n')

        result = subprocess.run(
            ["bash", "-c", f"cd {tmp_path} && source {RUST_SCRIPT} && get_rust_version"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert result.stdout.strip() == "1.75.0"


class TestRustScriptNoJinja2:
    """Tests to verify no Jinja2 templates remain in rust-ensure.sh."""

    def test_no_jinja2_templates_in_script(self) -> None:
        """Test that no {{ cookiecutter templates remain in the script."""
        content = RUST_SCRIPT.read_text()
        assert "{{" not in content, "Jinja2 template syntax found in rust-ensure.sh"
        assert "}}" not in content, "Jinja2 template syntax found in rust-ensure.sh"

    def test_no_grep_p_usage(self) -> None:
        """Test that grep -P (PCRE) is not used (not available on macOS)."""
        content = RUST_SCRIPT.read_text()
        # Check for grep -P or grep --perl-regexp in actual code (not comments)
        # Filter out comment lines (starting with #)
        code_lines = [line for line in content.split("\n") if not line.strip().startswith("#")]
        code_content = "\n".join(code_lines)
        assert "grep -P" not in code_content, (
            "grep -P found in rust-ensure.sh code (not cross-platform)"
        )
        assert "grep --perl-regexp" not in code_content, (
            "grep --perl-regexp found in code (not cross-platform)"
        )


class TestRustGuardPattern:
    """Tests for the guard pattern in rust-ensure.sh."""

    def test_sourcing_does_not_execute_main(self) -> None:
        """Test that sourcing the script does not execute main function."""
        result = subprocess.run(
            ["bash", "-c", f"source {RUST_SCRIPT} && echo 'SOURCE_SUCCESS'"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "SOURCE_SUCCESS" in result.stdout
        # Should NOT contain provisioning messages
        assert "Provisioning" not in result.stdout
        assert "Provisioning" not in result.stderr

    def test_functions_available_when_sourced(self) -> None:
        """Test that functions are available after sourcing."""
        cmd = f"source {RUST_SCRIPT} && type get_rust_version"
        result = subprocess.run(
            ["bash", "-c", cmd],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "function" in result.stdout.lower()
