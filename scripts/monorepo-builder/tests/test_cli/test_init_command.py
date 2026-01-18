"""Tests for the init CLI command."""

from __future__ import annotations

from pathlib import Path

from monorepo_builder.cli import app
from typer.testing import CliRunner

runner = CliRunner()


class TestInitCommand:
    """Tests for the init command."""

    def test_init_creates_empty_monorepo(self, tmp_path: Path) -> None:
        """Should create an empty monorepo structure."""
        output_dir = tmp_path / "new-monorepo"

        result = runner.invoke(app, ["init", str(output_dir)])

        assert result.exit_code == 0
        assert output_dir.exists()
        assert (output_dir / ".monorepo.yaml").exists()
        assert (output_dir / "justfile").exists()
        assert (output_dir / ".pre-commit-config.yaml").exists()
        assert (output_dir / ".gitignore").exists()
        assert (output_dir / ".editorconfig").exists()
        assert (output_dir / "README.md").exists()
        assert (output_dir / "scripts" / "common.just").exists()

    def test_init_with_custom_name(self, tmp_path: Path) -> None:
        """Should use custom name when provided."""
        output_dir = tmp_path / "my-dir"

        result = runner.invoke(
            app,
            ["init", str(output_dir), "--name", "custom-monorepo"],
        )

        assert result.exit_code == 0
        assert output_dir.exists()

        # Check that the name is in the metadata
        metadata_content = (output_dir / ".monorepo.yaml").read_text()
        assert "custom-monorepo" in metadata_content

    def test_init_uses_directory_name_as_default(self, tmp_path: Path) -> None:
        """Should use directory name as monorepo name by default."""
        output_dir = tmp_path / "my-awesome-project"

        result = runner.invoke(app, ["init", str(output_dir)])

        assert result.exit_code == 0

        # Check that the directory name is used as the monorepo name
        metadata_content = (output_dir / ".monorepo.yaml").read_text()
        assert "my-awesome-project" in metadata_content

    def test_init_fails_if_directory_exists(self, tmp_path: Path) -> None:
        """Should fail if directory already exists without --force."""
        existing_dir = tmp_path / "existing"
        existing_dir.mkdir()

        result = runner.invoke(app, ["init", str(existing_dir)])

        assert result.exit_code != 0
        assert "exists" in result.output.lower() or "error" in result.output.lower()

    def test_init_with_force_overwrites_existing(self, tmp_path: Path) -> None:
        """Should overwrite existing directory when --force is used."""
        existing_dir = tmp_path / "existing"
        existing_dir.mkdir()
        (existing_dir / "old-file.txt").write_text("old content")

        result = runner.invoke(app, ["init", str(existing_dir), "--force"])

        assert result.exit_code == 0
        assert existing_dir.exists()
        assert (existing_dir / ".monorepo.yaml").exists()
        # Old file should be gone
        assert not (existing_dir / "old-file.txt").exists()

    def test_init_with_python_version(self, tmp_path: Path) -> None:
        """Should set custom Python version."""
        output_dir = tmp_path / "new-monorepo"

        result = runner.invoke(
            app,
            ["init", str(output_dir), "--python-version", "3.13"],
        )

        assert result.exit_code == 0

        # Check that the Python version is in the metadata
        metadata_content = (output_dir / ".monorepo.yaml").read_text()
        assert "3.13" in metadata_content

    def test_init_with_spack_enabled(self, tmp_path: Path) -> None:
        """Should enable Spack when --use-spack is provided."""
        output_dir = tmp_path / "new-monorepo"

        result = runner.invoke(
            app,
            ["init", str(output_dir), "--use-spack"],
        )

        assert result.exit_code == 0

        # Check that use_spack is true in the metadata
        metadata_content = (output_dir / ".monorepo.yaml").read_text()
        assert "use_spack: true" in metadata_content

    def test_init_with_mise_disabled(self, tmp_path: Path) -> None:
        """Should disable mise when --use-mise is set to false via NonInteractiveCommands."""
        # Note: Typer boolean flags with defaults don't support --no-* syntax
        # This test verifies the underlying functionality works
        from monorepo_builder.noninteractive import NonInteractiveCommands

        output_dir = tmp_path / "new-monorepo"
        commands = NonInteractiveCommands()
        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=False,
            templates_dir=None,
            force=False,
        )

        # Check that use_mise is false in the metadata
        metadata_content = (output_dir / ".monorepo.yaml").read_text()
        assert "use_mise: false" in metadata_content

    def test_init_creates_valid_justfile(self, tmp_path: Path) -> None:
        """Should create a valid justfile with no subproject modules."""
        output_dir = tmp_path / "new-monorepo"

        result = runner.invoke(app, ["init", str(output_dir)])

        assert result.exit_code == 0

        justfile_content = (output_dir / "justfile").read_text()
        # Should have basic structure but no module declarations for subprojects
        assert "mod" not in justfile_content or "common" in justfile_content

    def test_init_creates_valid_pre_commit_config(self, tmp_path: Path) -> None:
        """Should create a valid .pre-commit-config.yaml."""
        output_dir = tmp_path / "new-monorepo"

        result = runner.invoke(app, ["init", str(output_dir)])

        assert result.exit_code == 0

        pre_commit_content = (output_dir / ".pre-commit-config.yaml").read_text()
        assert "repos:" in pre_commit_content
        assert "pre-commit-hooks" in pre_commit_content

    def test_init_creates_valid_gitignore(self, tmp_path: Path) -> None:
        """Should create a valid .gitignore."""
        output_dir = tmp_path / "new-monorepo"

        result = runner.invoke(app, ["init", str(output_dir)])

        assert result.exit_code == 0

        gitignore_content = (output_dir / ".gitignore").read_text()
        # Should have common patterns (IDE files, logs, env files)
        assert ".vscode" in gitignore_content or ".idea" in gitignore_content
        assert ".env" in gitignore_content

    def test_init_creates_readme(self, tmp_path: Path) -> None:
        """Should create a README.md with the monorepo name."""
        output_dir = tmp_path / "my-project"

        result = runner.invoke(app, ["init", str(output_dir)])

        assert result.exit_code == 0

        readme_content = (output_dir / "README.md").read_text()
        assert "my-project" in readme_content.lower()

    def test_init_output_shows_success_message(self, tmp_path: Path) -> None:
        """Should display success message with next steps."""
        output_dir = tmp_path / "new-monorepo"

        result = runner.invoke(app, ["init", str(output_dir)])

        assert result.exit_code == 0
        assert "success" in result.output.lower()
        assert "git init" in result.output
        assert "monorepo-builder add" in result.output

    def test_init_with_templates_dir(self, tmp_path: Path) -> None:
        """Should store templates directory in metadata when provided."""
        output_dir = tmp_path / "new-monorepo"
        templates_dir = tmp_path / "templates"
        templates_dir.mkdir()

        result = runner.invoke(
            app,
            ["init", str(output_dir), "--templates-dir", str(templates_dir)],
        )

        assert result.exit_code == 0

        # Check that template_source is in the metadata
        metadata_content = (output_dir / ".monorepo.yaml").read_text()
        assert "template_source" in metadata_content
        assert str(templates_dir) in metadata_content

    def test_init_normalizes_name_to_lowercase(self, tmp_path: Path) -> None:
        """Should normalize monorepo name to lowercase."""
        output_dir = tmp_path / "MyProject"

        result = runner.invoke(app, ["init", str(output_dir)])

        assert result.exit_code == 0

        metadata_content = (output_dir / ".monorepo.yaml").read_text()
        # Name should be lowercase
        assert "myproject" in metadata_content

    def test_init_replaces_spaces_in_name(self, tmp_path: Path) -> None:
        """Should replace spaces with hyphens in monorepo name."""
        output_dir = tmp_path / "my-dir"

        result = runner.invoke(
            app,
            ["init", str(output_dir), "--name", "My Cool Project"],
        )

        assert result.exit_code == 0

        metadata_content = (output_dir / ".monorepo.yaml").read_text()
        assert "my-cool-project" in metadata_content
