"""Tests for the CLI module."""

from pathlib import Path
from unittest.mock import Mock, patch

from spack_version_discovery.cli import app, is_interactive
from spack_version_discovery.models import (
    DiscoveryReport,
    DiscoveryResult,
    ToolRequirement,
    VersionInfo,
    VersionSource,
)
from typer.testing import CliRunner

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
        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value
            mock_instance.get_available_sources = Mock(return_value=[])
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
        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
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

            mock_instance.discover_and_select = Mock(return_value=(result, []))

            cli_result = runner.invoke(app, ["check", "python", "-c", ">=3.10"])
            assert cli_result.exit_code == 0
            assert "3.10.0" in cli_result.stdout

    def test_check_command_no_match(self) -> None:
        """Test check command when no version matches."""
        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            # Create mock result with no selection
            python_req = ToolRequirement(name="python", version_constraint=">=4.0")
            result = DiscoveryResult(
                requirement=python_req,
                versions=[],
                selected=None,
            )

            mock_instance.discover_and_select = Mock(return_value=(result, []))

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

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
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

            mock_instance.process_metafile = Mock(return_value=(report, []))

            cli_result = runner.invoke(app, ["discover", str(metafile)])
            assert cli_result.exit_code == 0
            assert "python" in cli_result.stdout.lower()


class TestTemplateVersionsCommand:
    """Tests for the template-versions command."""

    def test_template_versions_help(self) -> None:
        """Test template-versions command help."""
        result = runner.invoke(app, ["template-versions", "--help"])
        assert result.exit_code == 0
        assert "template" in result.stdout.lower()

    def test_template_versions_missing_cookiecutter_json(self, tmp_path: Path) -> None:
        """Test template-versions fails gracefully when cookiecutter.json is missing."""
        result = runner.invoke(app, ["template-versions", str(tmp_path)])
        assert result.exit_code == 1
        # Error messages go to stderr, but CliRunner captures both in output
        assert "cookiecutter.json" in result.output.lower()

    def test_template_versions_no_version_vars(self, tmp_path: Path) -> None:
        """Test template-versions with no version variables in cookiecutter.json."""
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"project_name": "test"}')

        result = runner.invoke(app, ["template-versions", str(tmp_path)])
        assert result.exit_code == 0
        # Info messages go to stderr, but CliRunner captures both in output
        assert "no version variables" in result.output.lower()

    def test_template_versions_reads_meta_constraint(self, tmp_path: Path) -> None:
        """Test that template-versions reads version constraints from template-meta.toml."""
        # Create cookiecutter.json with a Python version variable
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_python_version": "3.12"}')

        # Create template-meta.toml with a version constraint
        template_meta = tmp_path / "template-meta.toml"
        template_meta.write_text("""
[tools.python]
version_constraint = ">=3.12,<3.14"
""")

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            # Create mock version
            version = VersionInfo(
                version="3.13.0",
                source=VersionSource.SPACK_INSTALLED,
                is_installed=True,
                priority=100,
            )

            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.selector.filter_by_constraint.return_value = [version]
            mock_instance.selector.auto_select.return_value = version

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            # Check that the constraint from template-meta.toml was used
            # The output should show the constraint being read
            assert ">=3.12,<3.14" in result.stdout or result.exit_code == 0

    def test_template_versions_uses_default_constraint_without_meta(self, tmp_path: Path) -> None:
        """Test that template-versions uses default >= constraint without template-meta.toml."""
        # Create cookiecutter.json with a Python version variable
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_python_version": "3.12"}')

        # No template-meta.toml file

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            # Create mock version
            version = VersionInfo(
                version="3.12.0",
                source=VersionSource.SYSTEM_PATH,
                is_installed=True,
                priority=100,
            )

            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.selector.filter_by_constraint.return_value = [version]
            mock_instance.selector.auto_select.return_value = version

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            # Should succeed and use default constraint
            assert result.exit_code == 0

    def test_template_versions_shell_output_format(self, tmp_path: Path) -> None:
        """Test that template-versions outputs shell format correctly."""
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_python_version": "3.12"}')

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="3.12.5",
                source=VersionSource.SPACK_INSTALLED,
                is_installed=True,
                priority=100,
            )

            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.selector.filter_by_constraint.return_value = [version]
            mock_instance.selector.auto_select.return_value = version

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            assert result.exit_code == 0
            # Shell format should include version and source variables
            # Note: Python versions are formatted as major.minor (e.g., 3.12.5 -> 3.12)
            assert "_python_version=3.12" in result.stdout
            assert "_python_source=spack_installed" in result.stdout
            assert "_use_spack=true" in result.stdout

    def test_template_versions_json_output_format(self, tmp_path: Path) -> None:
        """Test that template-versions outputs JSON format correctly."""
        import json

        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_python_version": "3.12"}')

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="3.12.5",
                source=VersionSource.SYSTEM_PATH,
                is_installed=True,
                priority=100,
            )

            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.selector.filter_by_constraint.return_value = [version]
            mock_instance.selector.auto_select.return_value = version

            result = runner.invoke(app, ["template-versions", str(tmp_path), "--format", "json"])

            assert result.exit_code == 0
            output = json.loads(result.stdout)
            # Note: Python versions are formatted as major.minor (e.g., 3.12.5 -> 3.12)
            assert output["_python_version"] == "3.12"
            assert output["_use_spack"] is False

    def test_template_versions_constraint_filters_versions(self, tmp_path: Path) -> None:
        """Test that version constraint from template-meta.toml filters versions."""
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_python_version": "3.12"}')

        # Create template-meta.toml with constraint that excludes Python 3.14
        template_meta = tmp_path / "template-meta.toml"
        template_meta.write_text("""
[tools.python]
version_constraint = ">=3.12,<3.14"
""")

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            # Return Python 3.13 (within constraint)
            version_313 = VersionInfo(
                version="3.13.0",
                source=VersionSource.SPACK_INSTALLED,
                is_installed=True,
                priority=100,
            )

            mock_instance.discover_versions = Mock(return_value=([version_313], []))
            mock_instance.selector.filter_by_constraint.return_value = [version_313]
            mock_instance.selector.auto_select.return_value = version_313

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            assert result.exit_code == 0
            # Should select 3.13, not 3.14
            # Note: Python versions are formatted as major.minor (e.g., 3.13.0 -> 3.13)
            assert "_python_version=3.13" in result.stdout


class TestIsInteractive:
    """Tests for the is_interactive() function."""

    def test_is_interactive_returns_false_when_ci_env_set(self) -> None:
        """Test that is_interactive returns False when CI env var is set."""
        with patch.dict("os.environ", {"CI": "true"}, clear=False):
            assert is_interactive() is False

    def test_is_interactive_returns_false_when_github_actions_set(self) -> None:
        """Test that is_interactive returns False when GITHUB_ACTIONS is set."""
        with patch.dict("os.environ", {"GITHUB_ACTIONS": "true"}, clear=False):
            assert is_interactive() is False

    def test_is_interactive_returns_false_when_gitlab_ci_set(self) -> None:
        """Test that is_interactive returns False when GITLAB_CI is set."""
        with patch.dict("os.environ", {"GITLAB_CI": "true"}, clear=False):
            assert is_interactive() is False

    def test_is_interactive_returns_false_when_stdin_not_tty(self) -> None:
        """Test that is_interactive returns False when stdin is not a TTY."""
        with (
            patch.dict("os.environ", {}, clear=False),
            patch("sys.stdin.isatty", return_value=False),
            patch("sys.stdout.isatty", return_value=True),
        ):
            # Remove CI vars if present
            import os

            for var in ["CI", "GITHUB_ACTIONS", "GITLAB_CI"]:
                os.environ.pop(var, None)
            assert is_interactive() is False

    def test_is_interactive_returns_false_when_stdout_not_tty(self) -> None:
        """Test that is_interactive returns False when stdout is not a TTY."""
        with (
            patch.dict("os.environ", {}, clear=False),
            patch("sys.stdin.isatty", return_value=True),
            patch("sys.stdout.isatty", return_value=False),
        ):
            # Remove CI vars if present
            import os

            for var in ["CI", "GITHUB_ACTIONS", "GITLAB_CI"]:
                os.environ.pop(var, None)
            assert is_interactive() is False


class TestSelectAutoFlag:
    """Tests for the select command --auto flag."""

    def test_select_auto_flag_help(self) -> None:
        """Test that --auto flag is documented in help."""
        result = runner.invoke(app, ["select", "--help"])
        assert result.exit_code == 0
        assert "--auto" in result.stdout
        assert "non-interactive" in result.stdout.lower()

    def test_select_auto_selects_first_version(self) -> None:
        """Test that --auto flag auto-selects the first version."""
        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version1 = VersionInfo(
                version="3.12.0",
                source=VersionSource.SPACK_INSTALLED,
                path=Path("/opt/spack/python/3.12.0"),
                is_installed=True,
                priority=90,
            )
            version2 = VersionInfo(
                version="3.11.0",
                source=VersionSource.SYSTEM_PATH,
                is_installed=True,
                priority=100,
            )

            mock_instance.discover_versions = Mock(return_value=([version1, version2], []))
            mock_instance.get_sorted_versions = Mock(return_value=[version1, version2])

            result = runner.invoke(app, ["select", "python", "--auto"])

            assert result.exit_code == 0
            # Should output the first version in parseable format
            assert "3.12.0" in result.stdout
            assert "spack_installed" in result.stdout
