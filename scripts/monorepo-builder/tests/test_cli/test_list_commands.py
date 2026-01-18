"""Tests for the list-tools, list-versions, and list-args CLI commands."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from monorepo_builder.cli import app
from typer.testing import CliRunner

runner = CliRunner()


@pytest.fixture
def templates_dir(tmp_path: Path) -> Path:
    """Create a temporary templates directory with test templates."""
    templates = tmp_path / "templates"
    templates.mkdir()
    return templates


@pytest.fixture
def python_template(templates_dir: Path) -> Path:
    """Create a simple Python template."""
    template = templates_dir / "simple-python-1"
    template.mkdir()

    cookiecutter_json = {
        "project_name": "My Project",
        "project_slug": "{{ cookiecutter.project_name|lower|replace(' ', '-') }}",
        "author_name": "Test Author",
        "author_email": "test@example.com",
        "_python_version": "3.12",
    }

    with open(template / "cookiecutter.json", "w") as f:
        json.dump(cookiecutter_json, f)

    # Create template-meta.toml
    template_meta = """
[template]
is_monorepo_template = false
dependency_format = "poetry"

[environment]
tools = ["spack"]

[environment.spack]
categories = ["python"]

[arguments]
project_name = "Name of the project"
author_name = "Author's full name"

[tools]
python = { version_constraint = ">=3.12", description = "Python interpreter version" }
"""

    with open(template / "template-meta.toml", "w") as f:
        f.write(template_meta)

    return template


@pytest.fixture
def cpp_template(templates_dir: Path) -> Path:
    """Create a C++ template with multiple tools."""
    template = templates_dir / "simple-cpp23"
    template.mkdir()

    cookiecutter_json = {
        "project_name": "C++ Project",
        "project_slug": "{{ cookiecutter.project_name|lower|replace(' ', '-') }}",
        "_gcc_version": "14",
        "_llvm_version": "18",
        "_cmake_version": "3.28",
        "_ninja_version": "1.11",
    }

    with open(template / "cookiecutter.json", "w") as f:
        json.dump(cookiecutter_json, f)

    return template


class TestListToolsCommand:
    """Tests for the list-tools command."""

    def test_list_tools_table_format(self, templates_dir: Path, python_template: Path) -> None:
        result = runner.invoke(
            app,
            ["list-tools", "simple-python-1", "--templates-dir", str(templates_dir)],
        )

        assert result.exit_code == 0
        assert "python" in result.output.lower()
        assert ">=3.12" in result.output

    def test_list_tools_json_format(self, templates_dir: Path, python_template: Path) -> None:
        result = runner.invoke(
            app,
            [
                "list-tools",
                "simple-python-1",
                "--templates-dir",
                str(templates_dir),
                "--format",
                "json",
            ],
        )

        assert result.exit_code == 0
        data = json.loads(result.output)
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["name"] == "python"
        assert data[0]["version_constraint"] == ">=3.12"

    def test_list_tools_multiple_tools(self, templates_dir: Path, cpp_template: Path) -> None:
        result = runner.invoke(
            app,
            ["list-tools", "simple-cpp23", "--templates-dir", str(templates_dir)],
        )

        assert result.exit_code == 0
        output_lower = result.output.lower()
        assert "gcc" in output_lower
        assert "llvm" in output_lower
        assert "cmake" in output_lower
        assert "ninja" in output_lower

    def test_list_tools_nonexistent_template(self, templates_dir: Path) -> None:
        result = runner.invoke(
            app,
            ["list-tools", "nonexistent", "--templates-dir", str(templates_dir)],
        )

        assert result.exit_code == 1
        assert "not found" in result.output.lower()


class TestListArgsCommand:
    """Tests for the list-args command."""

    def test_list_args_public_only(self, templates_dir: Path, python_template: Path) -> None:
        result = runner.invoke(
            app,
            ["list-args", "simple-python-1", "--templates-dir", str(templates_dir)],
        )

        assert result.exit_code == 0
        assert "project_name" in result.output
        assert "author_name" in result.output
        # Private variables should not be shown
        assert "_python_version" not in result.output

    def test_list_args_include_private(self, templates_dir: Path, python_template: Path) -> None:
        result = runner.invoke(
            app,
            [
                "list-args",
                "simple-python-1",
                "--templates-dir",
                str(templates_dir),
                "--include-private",
            ],
        )

        assert result.exit_code == 0
        assert "project_name" in result.output
        assert "_python_version" in result.output

    def test_list_args_json_format(self, templates_dir: Path, python_template: Path) -> None:
        result = runner.invoke(
            app,
            [
                "list-args",
                "simple-python-1",
                "--templates-dir",
                str(templates_dir),
                "--format",
                "json",
            ],
        )

        assert result.exit_code == 0
        data = json.loads(result.output)
        assert isinstance(data, list)

        # Find project_name in the output
        project_arg = next((a for a in data if a["name"] == "project_name"), None)
        assert project_arg is not None
        assert project_arg["default_value"] == "My Project"
        assert project_arg["is_private"] is False

    def test_list_args_json_include_private(
        self, templates_dir: Path, python_template: Path
    ) -> None:
        result = runner.invoke(
            app,
            [
                "list-args",
                "simple-python-1",
                "--templates-dir",
                str(templates_dir),
                "--format",
                "json",
                "--include-private",
            ],
        )

        assert result.exit_code == 0
        data = json.loads(result.output)

        # Should include private variables
        python_arg = next((a for a in data if a["name"] == "_python_version"), None)
        assert python_arg is not None
        assert python_arg["is_private"] is True

    def test_list_args_with_descriptions(self, templates_dir: Path, python_template: Path) -> None:
        result = runner.invoke(
            app,
            [
                "list-args",
                "simple-python-1",
                "--templates-dir",
                str(templates_dir),
                "--format",
                "json",
            ],
        )

        assert result.exit_code == 0
        data = json.loads(result.output)

        # Find project_name - should have description from template-meta.toml
        project_arg = next((a for a in data if a["name"] == "project_name"), None)
        assert project_arg is not None
        assert "Name of the project" in project_arg["description"]

    def test_list_args_nonexistent_template(self, templates_dir: Path) -> None:
        result = runner.invoke(
            app,
            ["list-args", "nonexistent", "--templates-dir", str(templates_dir)],
        )

        assert result.exit_code == 1
        assert "not found" in result.output.lower()


class TestListVersionsCommand:
    """Tests for the list-versions command."""

    def test_list_versions_table_format(self) -> None:
        """Test that list-versions works with table format."""
        result = runner.invoke(
            app,
            [
                "list-versions",
                "python",
                "--limit",
                "5",
            ],
        )

        # Should succeed and show some output
        assert result.exit_code == 0
        # Either shows versions or a "no versions found" message
        assert "python" in result.output.lower() or "no versions" in result.output.lower()

    def test_list_versions_json_empty_for_nonexistent_tool(self) -> None:
        """Test JSON output when no versions found for nonexistent tool."""
        result = runner.invoke(
            app,
            [
                "list-versions",
                "nonexistent-tool-xyz-12345",
                "--format",
                "json",
            ],
        )

        assert result.exit_code == 0
        data = json.loads(result.output)
        assert isinstance(data, list)
        assert len(data) == 0

    def test_list_versions_with_constraint(self) -> None:
        """Test list-versions with a constraint."""
        result = runner.invoke(
            app,
            [
                "list-versions",
                "python",
                "--constraint",
                ">=3.12",
                "--limit",
                "5",
            ],
        )

        # Should not error
        assert result.exit_code == 0

    def test_list_versions_installed_only_table(self) -> None:
        """Test list-versions with --installed-only flag in table format."""
        result = runner.invoke(
            app,
            [
                "list-versions",
                "python",
                "--installed-only",
                "--limit",
                "5",
            ],
        )

        assert result.exit_code == 0
        # Should show installed versions or "no versions" message
        output_lower = result.output.lower()
        assert "python" in output_lower or "no versions" in output_lower

    def test_list_versions_with_limit(self) -> None:
        """Test list-versions with --limit flag."""
        result = runner.invoke(
            app,
            [
                "list-versions",
                "python",
                "--limit",
                "3",
            ],
        )

        assert result.exit_code == 0
        # The output should be limited (we can't easily verify the exact count
        # in table format, but we verify it doesn't error)

    def test_list_versions_with_source_filter(self) -> None:
        """Test list-versions with --source filter."""
        result = runner.invoke(
            app,
            [
                "list-versions",
                "python",
                "--source",
                "system_path",
                "--limit",
                "5",
            ],
        )

        assert result.exit_code == 0
