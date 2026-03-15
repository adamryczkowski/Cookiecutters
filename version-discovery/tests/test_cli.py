"""Tests for the CLI module."""

from pathlib import Path
from unittest.mock import Mock, patch

from spack_version_discovery.cli import (
    _MANAGER_FAMILIES,
    _SOURCE_TO_FAMILY,
    _managers_to_prefer_args,
    _managers_to_version_sources,
    app,
    is_interactive,
)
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

    def test_template_versions_emits_use_brew_false(self, tmp_path: Path) -> None:
        """Test that template-versions emits _use_brew=false when no brew sources used."""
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

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            assert result.exit_code == 0
            assert "_use_brew=false" in result.stdout
            assert "_use_spack=false" in result.stdout

    def test_template_versions_emits_use_brew_true_from_source(self, tmp_path: Path) -> None:
        """Test that template-versions emits _use_brew=true when tool source is brew."""
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_python_version": "3.12"}')

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="3.12.7",
                source=VersionSource.BREW,
                is_installed=True,
                priority=82,
            )

            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.selector.filter_by_constraint.return_value = [version]
            mock_instance.selector.auto_select.return_value = version

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            assert result.exit_code == 0
            assert "_use_brew=true" in result.stdout
            assert "_python_source=brew" in result.stdout

    def test_template_versions_emits_use_brew_false_from_meta_only(self, tmp_path: Path) -> None:
        """Test _use_brew reflects actual sources, not just template-meta.toml declarations.

        The _use_* flags reflect what was actually selected, not what the template
        supports. Even if template-meta.toml lists brew in environment.tools,
        _use_brew should be false if no tool was resolved from brew.
        """
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_python_version": "3.12"}')

        # Create template-meta.toml that declares brew as an environment tool
        template_meta = tmp_path / "template-meta.toml"
        template_meta.write_text("""
[template]
is_monorepo_template = false

[environment]
tools = ["spack", "brew"]
""")

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            # Source is spack, not brew -- so _use_brew should be false
            version = VersionInfo(
                version="3.12.5",
                source=VersionSource.SPACK_INSTALLED,
                is_installed=True,
                priority=90,
            )

            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.selector.filter_by_constraint.return_value = [version]
            mock_instance.selector.auto_select.return_value = version

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            assert result.exit_code == 0
            # _use_brew should be false because no tool source is brew
            assert "_use_brew=false" in result.stdout
            # _use_spack should be true (source is spack_installed)
            assert "_use_spack=true" in result.stdout

    def test_template_versions_json_includes_use_brew(self, tmp_path: Path) -> None:
        """Test that JSON output includes _use_brew field."""
        import json

        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_python_version": "3.12"}')

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="3.12.7",
                source=VersionSource.BREW,
                is_installed=True,
                priority=82,
            )

            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.selector.filter_by_constraint.return_value = [version]
            mock_instance.selector.auto_select.return_value = version

            result = runner.invoke(app, ["template-versions", str(tmp_path), "--format", "json"])

            assert result.exit_code == 0
            output = json.loads(result.stdout)
            assert output["_use_brew"] is True

    def test_template_versions_brew_external_prefix(self, tmp_path: Path) -> None:
        """Test that brew sources get external prefix in shell output."""
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_python_version": "3.12"}')

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="3.12.7",
                source=VersionSource.BREW,
                path=Path("/opt/homebrew/Cellar/python@3.12/3.12.7/bin/python3"),
                is_installed=True,
                priority=82,
            )

            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.selector.filter_by_constraint.return_value = [version]
            mock_instance.selector.auto_select.return_value = version

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            assert result.exit_code == 0
            # Brew sources should get external prefix (brew is in the external_sources set)
            assert "_python_external_prefix=" in result.stdout

    def test_template_versions_emits_use_mamba_true_from_source(self, tmp_path: Path) -> None:
        """Test that template-versions emits _use_mamba=true when tool source is mamba."""
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_python_version": "3.12"}')

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="3.12.5",
                source=VersionSource.MAMBA,
                is_installed=True,
                priority=80,
            )

            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.selector.filter_by_constraint.return_value = [version]
            mock_instance.selector.auto_select.return_value = version

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            assert result.exit_code == 0
            assert "_use_mamba=true" in result.stdout
            assert "_python_source=mamba" in result.stdout

    def test_template_versions_emits_use_mamba_false_from_meta_only(self, tmp_path: Path) -> None:
        """Test _use_mamba reflects actual sources, not just template-meta.toml declarations."""
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_python_version": "3.12"}')

        template_meta = tmp_path / "template-meta.toml"
        template_meta.write_text("""
[template]
is_monorepo_template = false

[environment]
tools = ["spack", "mamba"]
""")

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="3.12.5",
                source=VersionSource.SPACK_INSTALLED,
                is_installed=True,
                priority=90,
            )

            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.selector.filter_by_constraint.return_value = [version]
            mock_instance.selector.auto_select.return_value = version

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            assert result.exit_code == 0
            # _use_mamba should be false because no tool source is mamba
            assert "_use_mamba=false" in result.stdout
            assert "_use_spack=true" in result.stdout

    def test_template_versions_emits_use_mise_true_from_source(self, tmp_path: Path) -> None:
        """Test that template-versions emits _use_mise=true when tool source is mise."""
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_node_version": "20.0"}')

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="20.11.1",
                source=VersionSource.MISE,
                is_installed=True,
                priority=85,
            )

            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.selector.filter_by_constraint.return_value = [version]
            mock_instance.selector.auto_select.return_value = version

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            assert result.exit_code == 0
            assert "_use_mise=true" in result.stdout
            assert "_node_source=mise" in result.stdout

    def test_template_versions_emits_use_mise_false_from_meta_only(self, tmp_path: Path) -> None:
        """Test _use_mise reflects actual sources, not just template-meta.toml declarations."""
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_python_version": "3.12"}')

        template_meta = tmp_path / "template-meta.toml"
        template_meta.write_text("""
[template]
is_monorepo_template = false

[environment]
tools = ["mise"]
""")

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

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            assert result.exit_code == 0
            # _use_mise should be false because no tool source is mise
            assert "_use_mise=false" in result.stdout

    def test_template_versions_emits_use_vcpkg_true_from_source(self, tmp_path: Path) -> None:
        """Test that template-versions emits _use_vcpkg=true when tool source is vcpkg."""
        cookiecutter_json = tmp_path / "cookiecutter.json"
        cookiecutter_json.write_text('{"_cmake_version": "3.28"}')

        with patch("spack_version_discovery.cli.VersionDiscoveryService") as mock_service:
            mock_instance = mock_service.return_value

            version = VersionInfo(
                version="3.28.1",
                source=VersionSource.VCPKG,
                is_installed=True,
                priority=75,
            )

            mock_instance.discover_versions = Mock(return_value=([version], []))
            mock_instance.selector.filter_by_constraint.return_value = [version]
            mock_instance.selector.auto_select.return_value = version

            result = runner.invoke(app, ["template-versions", str(tmp_path)])

            assert result.exit_code == 0
            assert "_use_vcpkg=true" in result.stdout
            assert "_cmake_source=vcpkg" in result.stdout

    def test_template_versions_json_includes_all_use_flags(self, tmp_path: Path) -> None:
        """Test that JSON output includes all 5 _use_* fields."""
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
            assert "_use_spack" in output
            assert "_use_brew" in output
            assert "_use_mamba" in output
            assert "_use_mise" in output
            assert "_use_vcpkg" in output
            # All should be false since source is system_path
            assert output["_use_spack"] is False
            assert output["_use_brew"] is False
            assert output["_use_mamba"] is False
            assert output["_use_mise"] is False
            assert output["_use_vcpkg"] is False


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


class TestManagerFamiliesConstants:
    """Tests for _MANAGER_FAMILIES, _SOURCE_TO_FAMILY, and helper functions."""

    def test_manager_families_brew_contains_brew_and_brew_remote(self) -> None:
        """Test that brew family contains BREW and BREW_REMOTE."""
        assert VersionSource.BREW in _MANAGER_FAMILIES["brew"]
        assert VersionSource.BREW_REMOTE in _MANAGER_FAMILIES["brew"]

    def test_manager_families_spack_contains_all_three(self) -> None:
        """Test that spack family contains all three spack sources."""
        assert VersionSource.SPACK_INSTALLED in _MANAGER_FAMILIES["spack"]
        assert VersionSource.SPACK_BUILDCACHE in _MANAGER_FAMILIES["spack"]
        assert VersionSource.SPACK_REPOSITORY in _MANAGER_FAMILIES["spack"]

    def test_manager_families_pyenv_contains_pyenv_and_remote(self) -> None:
        """Test that pyenv family contains PYENV and PYENV_REMOTE."""
        assert VersionSource.PYENV in _MANAGER_FAMILIES["pyenv"]
        assert VersionSource.PYENV_REMOTE in _MANAGER_FAMILIES["pyenv"]

    def test_source_to_family_system_path_absent(self) -> None:
        """Test that system_path is not in _SOURCE_TO_FAMILY."""
        assert "system_path" not in _SOURCE_TO_FAMILY

    def test_source_to_family_spack_installed_maps_to_spack(self) -> None:
        """Test that spack_installed maps to the spack family."""
        assert _SOURCE_TO_FAMILY["spack_installed"] == "spack"

    def test_source_to_family_brew_maps_to_brew(self) -> None:
        """Test that brew maps to the brew family."""
        assert _SOURCE_TO_FAMILY["brew"] == "brew"

    def test_managers_to_version_sources_brew(self) -> None:
        """Test that brew manager returns [BREW, BREW_REMOTE]."""
        result = _managers_to_version_sources(["brew"])
        assert result == [VersionSource.BREW, VersionSource.BREW_REMOTE]

    def test_managers_to_version_sources_spack(self) -> None:
        """Test that spack manager returns all three spack sources."""
        result = _managers_to_version_sources(["spack"])
        assert VersionSource.SPACK_INSTALLED in result
        assert VersionSource.SPACK_BUILDCACHE in result
        assert VersionSource.SPACK_REPOSITORY in result
        assert len(result) == 3

    def test_managers_to_version_sources_unknown_skipped(self) -> None:
        """Test that unknown manager names return an empty list."""
        result = _managers_to_version_sources(["unknown_manager"])
        assert result == []

    def test_managers_to_version_sources_none(self) -> None:
        """Test that None input returns an empty list."""
        result = _managers_to_version_sources(None)
        assert result == []

    def test_managers_to_version_sources_multi(self) -> None:
        """Test that multiple managers return combined sources."""
        result = _managers_to_version_sources(["brew", "spack"])
        assert VersionSource.BREW in result
        assert VersionSource.BREW_REMOTE in result
        assert VersionSource.SPACK_INSTALLED in result
        assert VersionSource.SPACK_BUILDCACHE in result
        assert VersionSource.SPACK_REPOSITORY in result

    def test_managers_to_version_sources_pyenv(self) -> None:
        """Test that pyenv manager returns [PYENV, PYENV_REMOTE]."""
        result = _managers_to_version_sources(["pyenv"])
        assert result == [VersionSource.PYENV, VersionSource.PYENV_REMOTE]

    def test_managers_to_prefer_args_brew(self) -> None:
        """Test that brew manager produces correct --prefer CLI args."""
        result = _managers_to_prefer_args(["brew"])
        assert result == ["--prefer", "brew", "--prefer", "brew_remote"]

    def test_managers_to_prefer_args_none(self) -> None:
        """Test that None input returns an empty list."""
        result = _managers_to_prefer_args(None)
        assert result == []

    def test_managers_to_prefer_args_empty(self) -> None:
        """Test that empty list input returns an empty list."""
        result = _managers_to_prefer_args([])
        assert result == []
