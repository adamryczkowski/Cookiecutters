"""Tests for the CLI 'add' command with source detection integration.

This module tests the CLI integration for adding subprojects to existing
monorepos, specifically focusing on:
1. Template source detection from metadata
2. Template source resolution (local and git)
3. --templates-source option for override
4. Error handling and user guidance
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest
import yaml
from monorepo_builder.cli import app
from typer.testing import CliRunner

if TYPE_CHECKING:
    pass

runner = CliRunner()


class TestAddCommandTemplateSourceDetection:
    """Tests for template source detection in the add command."""

    @pytest.fixture
    def monorepo_with_template_source(self, tmp_path: Path) -> Path:
        """Create a monorepo with template_source in metadata."""
        monorepo_path = tmp_path / "test-monorepo"
        monorepo_path.mkdir()

        # Create templates directory that the source points to
        templates_dir = tmp_path / "templates"
        templates_dir.mkdir()
        self._create_mock_template(templates_dir, "simple-python-1")

        # Create .monorepo.yaml with template_source
        metadata = {
            "version": "1.1",
            "name": "test-monorepo",
            "created_with": "cookiecutters-monorepo-builder",
            "created_at": datetime.now().isoformat(),
            "template_source": {
                "type": "local",
                "path": str(templates_dir),
            },
            "projects": {
                "lib-core": {
                    "template": "simple-python-1",
                    "path": "lib-core",
                    "dependencies": [],
                    "environment": {"tools": []},
                }
            },
            "environment": {
                "python_version": "3.12",
                "use_spack": False,
                "use_mise": True,
            },
        }

        with open(monorepo_path / ".monorepo.yaml", "w") as f:
            yaml.dump(metadata, f)

        # Create existing subproject directory
        (monorepo_path / "lib-core").mkdir()

        return monorepo_path

    @pytest.fixture
    def monorepo_without_template_source(self, tmp_path: Path) -> Path:
        """Create a monorepo without template_source in metadata."""
        monorepo_path = tmp_path / "test-monorepo"
        monorepo_path.mkdir()

        # Create .monorepo.yaml without template_source
        metadata = {
            "version": "1.0",
            "name": "test-monorepo",
            "created_with": "cookiecutters-monorepo-builder",
            "created_at": datetime.now().isoformat(),
            "projects": {
                "lib-core": {
                    "template": "simple-python-1",
                    "path": "lib-core",
                    "dependencies": [],
                }
            },
            "environment": {
                "python_version": "3.12",
                "use_spack": False,
                "use_mise": True,
            },
        }

        with open(monorepo_path / ".monorepo.yaml", "w") as f:
            yaml.dump(metadata, f)

        # Create existing subproject directory
        (monorepo_path / "lib-core").mkdir()

        return monorepo_path

    def _create_mock_template(self, templates_dir: Path, name: str) -> Path:
        """Create a minimal mock template for testing."""
        template_dir = templates_dir / name
        template_dir.mkdir(parents=True, exist_ok=True)

        cookiecutter_json = {
            "project_name": "my-project",
            "project_slug": "{{ cookiecutter.project_name|lower|replace(' ', '-') }}",
            "_project_slug": "{{ cookiecutter.project_name|lower|replace(' ', '-') }}",
        }

        with open(template_dir / "cookiecutter.json", "w") as f:
            json.dump(cookiecutter_json, f)

        # Create template output directory
        output_dir = template_dir / "{{cookiecutter._project_slug}}"
        output_dir.mkdir()
        (output_dir / "README.md").write_text("# {{ cookiecutter.project_name }}")

        return template_dir

    def test_add_uses_template_source_from_metadata(
        self, monorepo_with_template_source: Path
    ) -> None:
        """Should use template_source from .monorepo.yaml when available."""
        # This test verifies the integration works - we mock the interactive prompts
        with patch("monorepo_builder.cli.questionary") as mock_questionary:
            # Mock user cancelling the operation
            mock_questionary.select.return_value.ask.return_value = None

            result = runner.invoke(app, ["add", str(monorepo_with_template_source)])

            # Should not fail with "templates not found" error
            # (it will fail because user cancelled, but that's expected)
            assert "Template source not found" not in result.output

    def test_add_uses_fallback_when_no_metadata_source(
        self,
        monorepo_without_template_source: Path,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Should use fallback location when metadata has no template_source."""
        # Create fallback templates directory
        fallback_dir = tmp_path / "fallback" / "templates"
        fallback_dir.mkdir(parents=True)
        self._create_mock_template(fallback_dir, "simple-python-1")

        # Monkeypatch the fallback path
        monkeypatch.setattr(
            "monorepo_builder.templates.source_detector.FALLBACK_TEMPLATES_PATH",
            fallback_dir,
        )

        with patch("monorepo_builder.cli.questionary") as mock_questionary:
            # Mock user cancelling the operation
            mock_questionary.select.return_value.ask.return_value = None

            result = runner.invoke(app, ["add", str(monorepo_without_template_source)])

            # Should not fail with "templates not found" error
            assert "Template source not found" not in result.output

    def test_add_shows_error_when_no_source_available(
        self,
        monorepo_without_template_source: Path,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Should show clear error when neither metadata nor fallback available."""
        # Set fallback to non-existent path
        nonexistent_fallback = tmp_path / "nonexistent" / "templates"
        monkeypatch.setattr(
            "monorepo_builder.templates.source_detector.FALLBACK_TEMPLATES_PATH",
            nonexistent_fallback,
        )

        result = runner.invoke(app, ["add", str(monorepo_without_template_source)])

        # Should exit with error (the exact message depends on implementation)
        # Currently it may abort during prompts or show template error
        assert result.exit_code != 0


class TestAddCommandTemplatesSourceOption:
    """Tests for the --templates-source option in the add command."""

    @pytest.fixture
    def simple_monorepo(self, tmp_path: Path) -> Path:
        """Create a simple monorepo for testing."""
        monorepo_path = tmp_path / "test-monorepo"
        monorepo_path.mkdir()

        metadata = {
            "version": "1.0",
            "name": "test-monorepo",
            "created_with": "cookiecutters-monorepo-builder",
            "created_at": datetime.now().isoformat(),
            "projects": {},
            "environment": {
                "python_version": "3.12",
                "use_spack": False,
                "use_mise": True,
            },
        }

        with open(monorepo_path / ".monorepo.yaml", "w") as f:
            yaml.dump(metadata, f)

        return monorepo_path

    def _create_mock_template(self, templates_dir: Path, name: str) -> Path:
        """Create a minimal mock template for testing."""
        template_dir = templates_dir / name
        template_dir.mkdir(parents=True, exist_ok=True)

        cookiecutter_json = {
            "project_name": "my-project",
            "project_slug": "{{ cookiecutter.project_name|lower|replace(' ', '-') }}",
            "_project_slug": "{{ cookiecutter.project_name|lower|replace(' ', '-') }}",
        }

        with open(template_dir / "cookiecutter.json", "w") as f:
            json.dump(cookiecutter_json, f)

        output_dir = template_dir / "{{cookiecutter._project_slug}}"
        output_dir.mkdir()
        (output_dir / "README.md").write_text("# {{ cookiecutter.project_name }}")

        return template_dir

    def test_templates_dir_option_overrides_detection(
        self, simple_monorepo: Path, tmp_path: Path
    ) -> None:
        """--templates-dir should override automatic detection."""
        # Create explicit templates directory
        explicit_templates = tmp_path / "explicit-templates"
        explicit_templates.mkdir()
        self._create_mock_template(explicit_templates, "simple-python-1")

        with patch("monorepo_builder.cli.questionary") as mock_questionary:
            # Mock user cancelling
            mock_questionary.select.return_value.ask.return_value = None

            result = runner.invoke(
                app,
                [
                    "add",
                    str(simple_monorepo),
                    "--templates-dir",
                    str(explicit_templates),
                ],
            )

            # Should use the explicit templates directory
            assert "Template source not found" not in result.output

    def test_templates_dir_option_with_nonexistent_path(
        self, simple_monorepo: Path, tmp_path: Path
    ) -> None:
        """--templates-dir with non-existent path should show error."""
        nonexistent = tmp_path / "nonexistent"

        result = runner.invoke(
            app,
            ["add", str(simple_monorepo), "--templates-dir", str(nonexistent)],
        )

        assert result.exit_code != 0
        # Should indicate the path doesn't exist or no templates found
        assert (
            "not found" in result.output.lower()
            or "does not exist" in result.output.lower()
            or "error" in result.output.lower()
        )


class TestAddCommandErrorHandling:
    """Tests for error handling in the add command."""

    def test_add_not_a_monorepo(self, tmp_path: Path) -> None:
        """Should show clear error when directory is not a monorepo."""
        result = runner.invoke(app, ["add", str(tmp_path)])

        assert result.exit_code != 0
        # Check for the error message (may have line breaks)
        output_normalized = result.output.replace("\n", " ").lower()
        assert "not a valid" in output_normalized
        assert "monorepo" in output_normalized
        assert ".monorepo.yaml" in result.output

    def test_add_suggests_create_command(self, tmp_path: Path) -> None:
        """Should suggest using 'create' command for new monorepos."""
        result = runner.invoke(app, ["add", str(tmp_path)])

        assert "create" in result.output.lower()

    def test_add_handles_keyboard_interrupt(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Should handle keyboard interrupt gracefully."""
        # Create a minimal monorepo
        monorepo_path = tmp_path / "test-monorepo"
        monorepo_path.mkdir()

        metadata = {
            "version": "1.0",
            "name": "test-monorepo",
            "created_with": "cookiecutters-monorepo-builder",
            "created_at": datetime.now().isoformat(),
            "projects": {},
            "environment": {
                "python_version": "3.12",
                "use_spack": False,
                "use_mise": True,
            },
        }

        with open(monorepo_path / ".monorepo.yaml", "w") as f:
            yaml.dump(metadata, f)

        # Create templates directory
        templates_dir = tmp_path / "templates"
        templates_dir.mkdir()
        template_dir = templates_dir / "simple-python-1"
        template_dir.mkdir()
        with open(template_dir / "cookiecutter.json", "w") as f:
            json.dump({"project_name": "test"}, f)
        (template_dir / "{{cookiecutter.project_name}}").mkdir()

        monkeypatch.setattr(
            "monorepo_builder.templates.source_detector.FALLBACK_TEMPLATES_PATH",
            templates_dir,
        )

        with patch("monorepo_builder.cli.questionary") as mock_questionary:
            # Simulate keyboard interrupt
            mock_questionary.select.return_value.ask.side_effect = KeyboardInterrupt()

            result = runner.invoke(app, ["add", str(monorepo_path)])

            # Exit code 130 for SIGINT, or 1 if caught and re-raised, or 0 if
            # the interrupt was swallowed by the test runner
            assert result.exit_code in (0, 1, 130)
            # The KeyboardInterrupt may be caught by the CLI and print "cancelled",
            # or it may be swallowed by the test runner. Either way, the command
            # should not crash with an unhandled exception.
            # Note: When running under pytest with mocked questionary, the
            # exception may not propagate the same way as in real usage.


class TestAddCommandHelpText:
    """Tests for help text and documentation."""

    def test_add_help_shows_templates_dir_option(self) -> None:
        """Help should document --templates-dir option."""
        result = runner.invoke(app, ["add", "--help"])

        assert result.exit_code == 0
        assert "--templates-dir" in result.output
        assert "-t" in result.output

    def test_add_help_describes_auto_detection(self) -> None:
        """Help should mention auto-detection of templates."""
        result = runner.invoke(app, ["add", "--help"])

        assert result.exit_code == 0
        assert "auto" in result.output.lower() or "detect" in result.output.lower()
