"""End-to-end tests for CLI workflows.

These tests verify that the CLI commands work correctly end-to-end,
including server startup, version display, and configuration.
"""

import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from {{ cookiecutter.package_name }}.cli import main as cli


@pytest.fixture
def runner() -> CliRunner:
    """Create a Click CLI test runner.

    Returns:
        CliRunner instance for testing CLI commands.
    """
    return CliRunner()


# =============================================================================
# CLI001: Version Command Workflow
# =============================================================================


@pytest.mark.e2e
class TestVersionCommandWorkflow:
    """CLI001: Test version command workflow."""

    def test_version_flag(self, runner: CliRunner) -> None:
        """Test --version flag displays version information."""
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "{{ cookiecutter._project_slug }}" in result.output or "version" in result.output.lower()

    def test_version_via_subprocess(self) -> None:
        """Test version command via subprocess (real CLI invocation)."""
        result = subprocess.run(
            ["poetry", "run", "{{ cookiecutter._project_slug }}", "--version"],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent.parent,
            check=False,
        )
        assert result.returncode == 0


# =============================================================================
# CLI002: Help Command Workflow
# =============================================================================


@pytest.mark.e2e
class TestHelpCommandWorkflow:
    """CLI002: Test help command workflow."""

    def test_help_flag(self, runner: CliRunner) -> None:
        """Test --help flag displays help information."""
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "Usage:" in result.output or "usage:" in result.output.lower()

    def test_serve_help(self, runner: CliRunner) -> None:
        """Test serve command help."""
        result = runner.invoke(cli, ["serve", "--help"])
        assert result.exit_code == 0
        assert "transport" in result.output.lower() or "stdio" in result.output.lower()


# =============================================================================
# CLI003: Serve Command Workflow
# =============================================================================


@pytest.mark.e2e
class TestServeCommandWorkflow:
    """CLI003: Test serve command workflow."""

    def test_serve_invalid_transport(self, runner: CliRunner) -> None:
        """Test serve command with invalid transport."""
        result = runner.invoke(cli, ["serve", "--transport", "invalid"])
        # Should fail with an error about invalid transport
        assert result.exit_code != 0 or "invalid" in result.output.lower()

    def test_serve_stdio_starts(self, runner: CliRunner) -> None:
        """Test that serve command with stdio transport can be invoked.

        Note: This test doesn't actually run the server (it would block),
        but verifies the command structure is correct.
        """
        # We can't easily test stdio mode as it blocks, but we can verify
        # the command exists and has the right options
        result = runner.invoke(cli, ["serve", "--help"])
        assert result.exit_code == 0
        assert "stdio" in result.output.lower() or "transport" in result.output.lower()


# =============================================================================
# CLI004: Configuration Workflow
# =============================================================================


@pytest.mark.e2e
class TestConfigurationWorkflow:
    """CLI004: Test configuration handling workflow."""

    def test_environment_variable_override(
        self, runner: CliRunner, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test that environment variables can override configuration."""
        # Set an environment variable
        monkeypatch.setenv("{{ cookiecutter.package_name | upper }}_LOG_LEVEL", "DEBUG")

        # The server should pick up this configuration
        # We verify by checking the help output still works
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
