"""Tests for the build CLI command."""

from __future__ import annotations

from pathlib import Path

from monorepo_builder.cli import app
from typer.testing import CliRunner

runner = CliRunner()


class TestBuildCommand:
    """Tests for the build command."""

    def test_build_command_exists(self) -> None:
        """The build command should be registered."""
        result = runner.invoke(app, ["build", "--help"])
        assert result.exit_code == 0
        assert "Build a complete monorepo" in result.output

    def test_build_requires_config_file(self) -> None:
        """Should require a config file argument."""
        result = runner.invoke(app, ["build"])
        assert result.exit_code != 0
        # Typer shows "Missing argument" for required arguments
        assert "CONFIG_FILE" in result.output or "Missing argument" in result.output

    def test_build_fails_for_missing_config(self, tmp_path: Path) -> None:
        """Should fail if config file doesn't exist."""
        config_file = tmp_path / "nonexistent.toml"

        result = runner.invoke(app, ["build", str(config_file)])

        assert result.exit_code == 1
        assert "not found" in result.output.lower() or "error" in result.output.lower()

    def test_build_fails_for_invalid_toml(self, tmp_path: Path) -> None:
        """Should fail for invalid TOML syntax."""
        config_file = tmp_path / "invalid.toml"
        config_file.write_text("""
[monorepo
name = "broken"
""")

        result = runner.invoke(app, ["build", str(config_file)])

        assert result.exit_code == 1
        assert "error" in result.output.lower()

    def test_build_fails_for_missing_monorepo_section(self, tmp_path: Path) -> None:
        """Should fail if [monorepo] section is missing."""
        config_file = tmp_path / "missing_section.toml"
        config_file.write_text("""
name = "my-monorepo"
output_directory = "/tmp/test"
""")

        result = runner.invoke(app, ["build", str(config_file)])

        assert result.exit_code == 1
        assert "[monorepo]" in result.output or "error" in result.output.lower()

    def test_build_dry_run_shows_plan(self, tmp_path: Path) -> None:
        """Dry run should show what would be created."""
        config_file = tmp_path / "monorepo.toml"
        output_dir = tmp_path / "output"
        config_file.write_text(f"""
[monorepo]
name = "test-monorepo"
output_directory = "{output_dir}"

[environment]
python_version = "3.12"

[[subproject]]
template = "simple-python-1"
name = "lib-core"

[[subproject]]
template = "simple-python-1"
name = "lib-utils"
dependencies = ["lib-core"]
""")

        result = runner.invoke(app, ["build", str(config_file), "--dry-run"])

        assert result.exit_code == 0
        assert "DRY RUN" in result.output
        assert "test-monorepo" in result.output
        assert "lib-core" in result.output
        assert "lib-utils" in result.output
        # Directory should NOT be created
        assert not output_dir.exists()

    def test_build_dry_run_shows_environment(self, tmp_path: Path) -> None:
        """Dry run should show environment settings."""
        config_file = tmp_path / "monorepo.toml"
        output_dir = tmp_path / "output"
        config_file.write_text(f"""
[monorepo]
name = "test-monorepo"
output_directory = "{output_dir}"

[environment]
python_version = "3.13"
use_spack = true
use_mise = false
""")

        result = runner.invoke(app, ["build", str(config_file), "--dry-run"])

        assert result.exit_code == 0
        assert "3.13" in result.output
        assert "Spack" in result.output or "spack" in result.output

    def test_build_dry_run_shows_build_order(self, tmp_path: Path) -> None:
        """Dry run should show subprojects in dependency order."""
        config_file = tmp_path / "monorepo.toml"
        output_dir = tmp_path / "output"
        config_file.write_text(f"""
[monorepo]
name = "test-monorepo"
output_directory = "{output_dir}"

[[subproject]]
template = "simple-python-1"
name = "app"
dependencies = ["lib-a", "lib-b"]

[[subproject]]
template = "simple-python-1"
name = "lib-b"
dependencies = ["lib-a"]

[[subproject]]
template = "simple-python-1"
name = "lib-a"
""")

        result = runner.invoke(app, ["build", str(config_file), "--dry-run"])

        assert result.exit_code == 0
        # lib-a should appear before lib-b, and lib-b before app
        lib_a_pos = result.output.find("lib-a")
        lib_b_pos = result.output.find("lib-b")
        app_pos = result.output.find("app")
        # Note: We check the first occurrence in the build order section
        assert lib_a_pos < lib_b_pos < app_pos

    def test_build_fails_for_circular_dependencies(self, tmp_path: Path) -> None:
        """Should fail for circular dependencies."""
        config_file = tmp_path / "circular.toml"
        output_dir = tmp_path / "output"
        config_file.write_text(f"""
[monorepo]
name = "test-monorepo"
output_directory = "{output_dir}"

[[subproject]]
template = "simple-python-1"
name = "lib-a"
dependencies = ["lib-b"]

[[subproject]]
template = "simple-python-1"
name = "lib-b"
dependencies = ["lib-a"]
""")

        result = runner.invoke(app, ["build", str(config_file)])

        assert result.exit_code == 1
        assert "circular" in result.output.lower() or "error" in result.output.lower()

    def test_build_help_shows_options(self) -> None:
        """Help should show all available options."""
        result = runner.invoke(app, ["build", "--help"])

        assert result.exit_code == 0
        assert "--output" in result.output
        assert "--templates-dir" in result.output
        assert "--force" in result.output
        assert "--dry-run" in result.output

    def test_build_output_override(self, tmp_path: Path) -> None:
        """Should use --output to override config output_directory."""
        config_file = tmp_path / "monorepo.toml"
        config_output = tmp_path / "config-output"
        override_output = tmp_path / "override-output"
        config_file.write_text(f"""
[monorepo]
name = "test-monorepo"
output_directory = "{config_output}"
""")

        result = runner.invoke(
            app, ["build", str(config_file), "--output", str(override_output), "--dry-run"]
        )

        assert result.exit_code == 0
        assert str(override_output) in result.output
