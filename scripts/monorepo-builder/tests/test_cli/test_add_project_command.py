"""Tests for the add-project CLI command."""

from __future__ import annotations

from pathlib import Path

import pytest
from monorepo_builder.cli import app
from monorepo_builder.noninteractive import NonInteractiveCommands
from typer.testing import CliRunner

runner = CliRunner()


@pytest.fixture
def initialized_monorepo(tmp_path: Path, populated_templates_dir: Path) -> Path:
    """Create an initialized monorepo for testing."""
    monorepo_dir = tmp_path / "test-monorepo"
    commands = NonInteractiveCommands()
    commands.init_monorepo(
        directory=monorepo_dir,
        name="test-monorepo",
        python_version="3.12",
        use_spack=False,
        use_mise=True,
        templates_dir=populated_templates_dir,
        force=False,
    )
    return monorepo_dir


class TestAddProjectCommand:
    """Tests for the add-project command."""

    def test_add_project_requires_monorepo_dir(self) -> None:
        """Should fail if no monorepo directory is provided."""
        result = runner.invoke(app, ["add-project"])

        assert result.exit_code != 0

    def test_add_project_fails_on_nonexistent_monorepo(self, tmp_path: Path) -> None:
        """Should fail if the monorepo doesn't exist."""
        nonexistent = tmp_path / "nonexistent"

        result = runner.invoke(
            app,
            [
                "add-project",
                str(nonexistent),
                "--template",
                "mock-python",
                "--name",
                "my-lib",
            ],
        )

        assert result.exit_code != 0
        assert "not a valid monorepo" in result.output.lower() or "error" in result.output.lower()

    def test_add_project_requires_template_or_config(self, initialized_monorepo: Path) -> None:
        """Should fail if neither template nor config is provided."""
        result = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--name",
                "my-lib",
            ],
        )

        assert result.exit_code != 0
        assert "template" in result.output.lower()

    def test_add_project_requires_name_or_config(self, initialized_monorepo: Path) -> None:
        """Should fail if neither name nor config is provided."""
        result = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--template",
                "mock-python",
            ],
        )

        assert result.exit_code != 0
        assert "name" in result.output.lower()

    def test_add_project_with_cli_args(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should add a subproject using CLI arguments."""
        result = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--template",
                "mock-python",
                "--name",
                "my-lib",
                "--templates-dir",
                str(populated_templates_dir),
            ],
        )

        assert result.exit_code == 0
        assert "success" in result.output.lower()
        assert (initialized_monorepo / "my-lib").exists()

    def test_add_project_with_custom_path(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should use custom path when provided."""
        result = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--template",
                "mock-python",
                "--name",
                "my-lib",
                "--path",
                "libs/my-lib",
                "--templates-dir",
                str(populated_templates_dir),
            ],
        )

        assert result.exit_code == 0
        assert (initialized_monorepo / "libs" / "my-lib").exists()

    def test_add_project_with_args(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should pass template arguments correctly."""
        result = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--template",
                "mock-python",
                "--name",
                "my-lib",
                "--arg",
                "project_description=My awesome library",
                "--templates-dir",
                str(populated_templates_dir),
            ],
        )

        assert result.exit_code == 0

    def test_add_project_with_config_file(
        self, initialized_monorepo: Path, populated_templates_dir: Path, tmp_path: Path
    ) -> None:
        """Should add a subproject using a config file."""
        # Create a config file
        config_file = tmp_path / "subproject.toml"
        config_content = """
[subproject]
template = "mock-python"
name = "config-lib"

[cookiecutter]
project_description = "Library from config"
"""
        config_file.write_text(config_content)

        result = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--config",
                str(config_file),
                "--templates-dir",
                str(populated_templates_dir),
            ],
        )

        assert result.exit_code == 0
        assert (initialized_monorepo / "config-lib").exists()

    def test_add_project_cli_args_override_config(
        self, initialized_monorepo: Path, populated_templates_dir: Path, tmp_path: Path
    ) -> None:
        """CLI arguments should override config file values."""
        # Create a config file
        config_file = tmp_path / "subproject.toml"
        config_content = """
[subproject]
template = "mock-python"
name = "config-name"
path = "config-path"
"""
        config_file.write_text(config_content)

        result = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--config",
                str(config_file),
                "--name",
                "cli-name",
                "--path",
                "cli-path",
                "--templates-dir",
                str(populated_templates_dir),
            ],
        )

        assert result.exit_code == 0
        # CLI name and path should be used in metadata, not config values
        metadata_content = (initialized_monorepo / ".monorepo.yaml").read_text()
        assert "cli-name" in metadata_content
        assert "cli-path" in metadata_content
        # Config values should not appear as project name or path
        # (they may appear in other contexts, so we check the projects section specifically)
        assert "config-name:" not in metadata_content
        assert "config-path" not in metadata_content

    def test_add_project_with_dependencies(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should handle dependencies correctly."""
        # First add a base project
        result1 = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--template",
                "mock-python",
                "--name",
                "base-lib",
                "--templates-dir",
                str(populated_templates_dir),
            ],
        )
        assert result1.exit_code == 0

        # Then add a dependent project
        result2 = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--template",
                "mock-python",
                "--name",
                "app",
                "--depends-on",
                "base-lib",
                "--templates-dir",
                str(populated_templates_dir),
            ],
        )

        assert result2.exit_code == 0
        assert (initialized_monorepo / "app").exists()

    def test_add_project_fails_on_nonexistent_dependency(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should fail if a dependency doesn't exist."""
        result = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--template",
                "mock-python",
                "--name",
                "my-app",
                "--depends-on",
                "nonexistent-lib",
                "--templates-dir",
                str(populated_templates_dir),
            ],
        )

        assert result.exit_code != 0
        assert "nonexistent-lib" in result.output

    def test_add_project_with_no_hooks(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should skip hooks when --no-hooks is provided."""
        result = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--template",
                "mock-python",
                "--name",
                "my-lib",
                "--no-hooks",
                "--templates-dir",
                str(populated_templates_dir),
            ],
        )

        assert result.exit_code == 0

    def test_add_project_with_tool_versions(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should pass tool versions correctly."""
        result = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--template",
                "mock-python",
                "--name",
                "my-lib",
                "--tool-version",
                "python=3.13",
                "--templates-dir",
                str(populated_templates_dir),
            ],
        )

        assert result.exit_code == 0

    def test_add_project_invalid_arg_format(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should fail on invalid KEY=VALUE format."""
        result = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--template",
                "mock-python",
                "--name",
                "my-lib",
                "--arg",
                "invalid_format_no_equals",
                "--templates-dir",
                str(populated_templates_dir),
            ],
        )

        assert result.exit_code != 0
        assert "invalid" in result.output.lower() or "key=value" in result.output.lower()

    def test_add_project_updates_monorepo_metadata(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should update .monorepo.yaml with the new project."""
        result = runner.invoke(
            app,
            [
                "add-project",
                str(initialized_monorepo),
                "--template",
                "mock-python",
                "--name",
                "my-lib",
                "--templates-dir",
                str(populated_templates_dir),
            ],
        )

        assert result.exit_code == 0

        # Check that the project is in the metadata
        metadata_content = (initialized_monorepo / ".monorepo.yaml").read_text()
        assert "my-lib" in metadata_content


class TestAddProjectCommandNonInteractive:
    """Tests for NonInteractiveCommands.add_project method."""

    def test_add_project_creates_subproject_directory(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should create the subproject directory."""
        commands = NonInteractiveCommands()

        result = commands.add_project(
            monorepo_dir=initialized_monorepo,
            template="mock-python",
            name="my-lib",
            path=None,
            args={},
            tool_versions={},
            tool_sources={},
            run_update_prek=False,
            run_validate=False,
            no_hooks=False,
            dependencies=[],
            templates_dir=populated_templates_dir,
            config_file=None,
        )

        assert result.exists()
        assert result == initialized_monorepo / "my-lib"

    def test_add_project_with_custom_path(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should use custom path when provided."""
        commands = NonInteractiveCommands()

        result = commands.add_project(
            monorepo_dir=initialized_monorepo,
            template="mock-python",
            name="my-lib",
            path="libs/my-lib",
            args={},
            tool_versions={},
            tool_sources={},
            run_update_prek=False,
            run_validate=False,
            no_hooks=False,
            dependencies=[],
            templates_dir=populated_templates_dir,
            config_file=None,
        )

        assert result.exists()
        assert result == initialized_monorepo / "libs" / "my-lib"

    def test_add_project_from_config_file(
        self, initialized_monorepo: Path, populated_templates_dir: Path, tmp_path: Path
    ) -> None:
        """Should add subproject from config file."""
        # Create a config file
        config_file = tmp_path / "subproject.toml"
        config_content = """
[subproject]
template = "mock-python"
name = "config-lib"
path = "libs/config-lib"

[cookiecutter]
project_description = "Library from config"
"""
        config_file.write_text(config_content)

        commands = NonInteractiveCommands()

        result = commands.add_project(
            monorepo_dir=initialized_monorepo,
            template=None,
            name=None,
            path=None,
            args={},
            tool_versions={},
            tool_sources={},
            run_update_prek=False,
            run_validate=False,
            no_hooks=False,
            dependencies=[],
            templates_dir=populated_templates_dir,
            config_file=config_file,
        )

        assert result.exists()
        assert result == initialized_monorepo / "libs" / "config-lib"

    def test_add_project_raises_on_missing_template(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should raise error when template is missing."""
        from monorepo_builder.core.exceptions import InvalidConfigurationError

        commands = NonInteractiveCommands()

        with pytest.raises(InvalidConfigurationError) as exc_info:
            commands.add_project(
                monorepo_dir=initialized_monorepo,
                template=None,
                name="my-lib",
                path=None,
                args={},
                tool_versions={},
                tool_sources={},
                run_update_prek=False,
                run_validate=False,
                no_hooks=False,
                dependencies=[],
                templates_dir=populated_templates_dir,
                config_file=None,
            )

        assert "template" in exc_info.value.message.lower()

    def test_add_project_raises_on_missing_name(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should raise error when name is missing."""
        from monorepo_builder.core.exceptions import InvalidConfigurationError

        commands = NonInteractiveCommands()

        with pytest.raises(InvalidConfigurationError) as exc_info:
            commands.add_project(
                monorepo_dir=initialized_monorepo,
                template="mock-python",
                name=None,
                path=None,
                args={},
                tool_versions={},
                tool_sources={},
                run_update_prek=False,
                run_validate=False,
                no_hooks=False,
                dependencies=[],
                templates_dir=populated_templates_dir,
                config_file=None,
            )

        assert "name" in exc_info.value.message.lower()

    def test_add_project_raises_on_invalid_dependency(
        self, initialized_monorepo: Path, populated_templates_dir: Path
    ) -> None:
        """Should raise error when dependency doesn't exist."""
        from monorepo_builder.core.exceptions import InvalidConfigurationError

        commands = NonInteractiveCommands()

        with pytest.raises(InvalidConfigurationError) as exc_info:
            commands.add_project(
                monorepo_dir=initialized_monorepo,
                template="mock-python",
                name="my-app",
                path=None,
                args={},
                tool_versions={},
                tool_sources={},
                run_update_prek=False,
                run_validate=False,
                no_hooks=False,
                dependencies=["nonexistent"],
                templates_dir=populated_templates_dir,
                config_file=None,
            )

        assert "nonexistent" in exc_info.value.message

    def test_add_project_raises_on_nonexistent_monorepo(
        self, tmp_path: Path, populated_templates_dir: Path
    ) -> None:
        """Should raise error when monorepo doesn't exist."""
        from monorepo_builder.core.exceptions import MonorepoNotFoundError

        commands = NonInteractiveCommands()
        nonexistent = tmp_path / "nonexistent"

        with pytest.raises(MonorepoNotFoundError):
            commands.add_project(
                monorepo_dir=nonexistent,
                template="mock-python",
                name="my-lib",
                path=None,
                args={},
                tool_versions={},
                tool_sources={},
                run_update_prek=False,
                run_validate=False,
                no_hooks=False,
                dependencies=[],
                templates_dir=populated_templates_dir,
                config_file=None,
            )
