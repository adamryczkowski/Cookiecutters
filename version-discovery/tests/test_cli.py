"""Tests for the CLI module."""

from pathlib import Path
from unittest.mock import AsyncMock, patch

from typer.testing import CliRunner

from spack_version_discovery.cli import app
from spack_version_discovery.models import (
    DiscoveryReport,
    DiscoveryResult,
    ToolRequirement,
    VersionInfo,
    VersionSource,
)


runner = CliRunner()


class TestCLI:
    """Tests for CLI commands."""

    def test_app_help(self) -> None:
        """Test that app shows help."""
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "discover" in result.stdout.lower() or "spack" in result.stdout.lower()

    def test_version(self) -> None:
        """Test version option."""
        result = runner.invoke(app, ["--version"])
        assert result.exit_code == 0
        assert "spack-version-discovery" in result.stdout

    def test_discover_command_help(self) -> None:
        """Test discover command help."""
        result = runner.invoke(app, ["discover", "--help"])
        assert result.exit_code == 0
        assert "metafile" in result.stdout.lower()

    def test_show_command_help(self) -> None:
        """Test show command help."""
        result = runner.invoke(app, ["show", "--help"])
        assert result.exit_code == 0
        assert "tool" in result.stdout.lower()

    def test_sources_command(self) -> None:
        """Test sources command lists available sources."""
        with patch(
            "spack_version_discovery.cli.VersionDiscoveryService"
        ) as mock_service:
            mock_instance = mock_service.return_value
            mock_instance.get_available_sources = AsyncMock(return_value=[])
            mock_instance.sources = []

            result = runner.invoke(app, ["sources"])
            # Should not crash
            assert result.exit_code == 0

    def test_check_command_help(self) -> None:
        """Test check command help."""
        result = runner.invoke(app, ["check", "--help"])
        assert result.exit_code == 0
        assert "tool" in result.stdout.lower()

    def test_check_command_with_tool(self) -> None:
        """Test check command with a tool name."""
        with patch(
            "spack_version_discovery.cli.VersionDiscoveryService"
        ) as mock_service:
            mock_instance = mock_service.return_value

            # Create mock result
            python_req = ToolRequirement(name="python", version_constraint=">=3.10")
            version = VersionInfo(
                version="3.10.0",
                source=VersionSource.SYSTEM_PATH,
                path=Path("/usr/bin/python3"),
                is_installed=True,
                priority=100,
            )
            result = DiscoveryResult(
                requirement=python_req,
                versions=[version],
                selected=version,
            )

            mock_instance.discover_and_select = AsyncMock(return_value=result)

            cli_result = runner.invoke(app, ["check", "python", "-c", ">=3.10"])
            assert cli_result.exit_code == 0
            assert "3.10.0" in cli_result.stdout

    def test_check_command_no_match(self) -> None:
        """Test check command when no version matches."""
        with patch(
            "spack_version_discovery.cli.VersionDiscoveryService"
        ) as mock_service:
            mock_instance = mock_service.return_value

            # Create mock result with no selection
            python_req = ToolRequirement(name="python", version_constraint=">=4.0")
            result = DiscoveryResult(
                requirement=python_req,
                versions=[],
                selected=None,
            )

            mock_instance.discover_and_select = AsyncMock(return_value=result)

            cli_result = runner.invoke(app, ["check", "python", "-c", ">=4.0"])
            assert cli_result.exit_code == 1
            assert "No matching version" in cli_result.stdout

    def test_discover_command_with_metafile(self, tmp_path: Path) -> None:
        """Test discover command with a metafile."""
        metafile = tmp_path / "template-meta.toml"
        metafile.write_text("""
[template]
name = "test"

[tools.python]
version = ">=3.10"
""")

        with patch(
            "spack_version_discovery.cli.VersionDiscoveryService"
        ) as mock_service:
            mock_instance = mock_service.return_value

            # Create mock report
            python_req = ToolRequirement(name="python", version_constraint=">=3.10")
            version = VersionInfo(
                version="3.10.0",
                source=VersionSource.SYSTEM_PATH,
                is_installed=True,
                priority=100,
            )
            disc_result = DiscoveryResult(
                requirement=python_req,
                versions=[version],
                selected=version,
            )
            report = DiscoveryReport(
                metafile_path=metafile,
                results={"python": disc_result},
            )

            mock_instance.process_metafile = AsyncMock(return_value=report)

            cli_result = runner.invoke(app, ["discover", str(metafile)])
            assert cli_result.exit_code == 0
            assert "python" in cli_result.stdout.lower()
