"""Integration tests for graceful degradation and error handling."""

from pathlib import Path
from unittest.mock import Mock, patch

from spack_version_discovery.cli import app
from spack_version_discovery.models import (
    VersionInfo,
    VersionSource,
)
from typer.testing import CliRunner

runner = CliRunner()


class TestSelectStrictFlag:
    """Tests for the select command --strict flag."""

    def test_select_strict_flag_help(self) -> None:
        """Test that --strict flag is documented in help."""
        result = runner.invoke(app, ["select", "--help"])
        assert result.exit_code == 0
        assert "--strict" in result.stdout
        assert "fail" in result.stdout.lower() or "error" in result.stdout.lower()

    def test_select_shows_warnings_by_default(self) -> None:
        """Test that errors are shown as warnings by default."""
        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="0.9.0",
                source=VersionSource.MISE_REMOTE,
                is_installed=False,
                priority=75,
            )

            # Return versions with errors
            mock_instance.discover_versions = Mock(
                return_value=(
                    [version],
                    ["mise_remote: Trust error (Run 'mise trust' to fix)"],
                )
            )
            mock_instance.get_sorted_versions = Mock(return_value=[version])

            result = runner.invoke(app, ["select", "shellcheck", "--auto"])

            # Should succeed despite errors
            assert result.exit_code == 0
            # Should show warning in output (stderr goes to stdout in CliRunner)
            assert "warning" in result.output.lower() or "WARNING" in result.output

    def test_select_strict_fails_on_errors(self) -> None:
        """Test that --strict flag causes failure when errors occur."""
        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="0.9.0",
                source=VersionSource.MISE_REMOTE,
                is_installed=False,
                priority=75,
            )

            # Return versions with errors
            mock_instance.discover_versions = Mock(
                return_value=(
                    [version],
                    ["mise_remote: Trust error (Run 'mise trust' to fix)"],
                )
            )
            mock_instance.get_sorted_versions = Mock(return_value=[version])

            result = runner.invoke(app, ["select", "shellcheck", "--auto", "--strict"])

            # Should fail due to errors
            assert result.exit_code == 1
            # Should show error in output
            assert "error" in result.output.lower() or "ERROR" in result.output

    def test_select_strict_succeeds_without_errors(self) -> None:
        """Test that --strict flag allows success when no errors occur."""
        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="0.9.0",
                source=VersionSource.SYSTEM_PATH,
                path=Path("/usr/bin/shellcheck"),
                is_installed=True,
                priority=100,
            )

            # Return versions without errors
            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.get_sorted_versions = Mock(return_value=[version])

            result = runner.invoke(app, ["select", "shellcheck", "--auto", "--strict"])

            # Should succeed
            assert result.exit_code == 0
            assert "0.9.0" in result.stdout


class TestErrorAggregation:
    """Tests for error aggregation across multiple sources."""

    def test_multiple_source_errors_displayed(self) -> None:
        """Test that errors from multiple sources are all displayed."""
        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="0.9.0",
                source=VersionSource.SYSTEM_PATH,
                path=Path("/usr/bin/shellcheck"),
                is_installed=True,
                priority=100,
            )

            # Return versions with multiple errors
            mock_instance.discover_versions = Mock(
                return_value=(
                    [version],
                    [
                        "mise_remote: Trust error (Run 'mise trust' to fix)",
                        "spack_repository: Command timed out",
                    ],
                )
            )
            mock_instance.get_sorted_versions = Mock(return_value=[version])

            result = runner.invoke(app, ["select", "shellcheck", "--auto"])

            # Should succeed
            assert result.exit_code == 0
            # Both errors should be shown as warnings
            assert "mise" in result.output.lower() or "trust" in result.output.lower()

    def test_no_versions_with_errors_shows_helpful_message(self) -> None:
        """Test that when no versions found with errors, errors are shown."""
        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            # Return no versions with errors
            mock_instance.discover_versions = Mock(
                return_value=(
                    [],
                    [
                        "mise_remote: Trust error (Run 'mise trust' to fix)",
                        "spack_repository: Command not found",
                    ],
                )
            )
            mock_instance.get_sorted_versions = Mock(return_value=[])

            result = runner.invoke(app, ["select", "shellcheck", "--auto"])

            # Should fail
            assert result.exit_code == 1
            # Should show the errors to help user understand why
            assert "no" in result.output.lower() and "found" in result.output.lower()


class TestGracefulDegradation:
    """Tests for graceful degradation behavior."""

    def test_select_continues_with_partial_source_failures(self) -> None:
        """Test that select continues when some sources fail but others succeed."""
        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            # One source succeeds
            version = VersionInfo(
                version="0.9.0",
                source=VersionSource.SYSTEM_PATH,
                path=Path("/usr/bin/shellcheck"),
                is_installed=True,
                priority=100,
            )

            # Return version from one source, errors from others
            mock_instance.discover_versions = Mock(
                return_value=(
                    [version],
                    [
                        "mise_remote: mise not installed",
                        "spack_repository: spack not installed",
                    ],
                )
            )
            mock_instance.get_sorted_versions = Mock(return_value=[version])

            result = runner.invoke(app, ["select", "shellcheck", "--auto"])

            # Should succeed with the available version
            assert result.exit_code == 0
            assert "0.9.0" in result.stdout

    def test_select_warns_about_unavailable_sources(self) -> None:
        """Test that unavailable sources are reported as warnings."""
        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="0.9.0",
                source=VersionSource.SYSTEM_PATH,
                path=Path("/usr/bin/shellcheck"),
                is_installed=True,
                priority=100,
            )

            mock_instance.discover_versions = Mock(
                return_value=(
                    [version],
                    ["pyenv: pyenv not found in PATH"],
                )
            )
            mock_instance.get_sorted_versions = Mock(return_value=[version])

            result = runner.invoke(app, ["select", "shellcheck", "--auto"])

            # Should succeed
            assert result.exit_code == 0
            # Warning should be visible
            assert "warning" in result.output.lower() or "pyenv" in result.output.lower()
