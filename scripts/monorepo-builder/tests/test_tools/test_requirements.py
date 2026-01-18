"""Tests for the TemplateRequirements class."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from monorepo_builder.tools.requirements import TemplateArgument, TemplateRequirements


@pytest.fixture
def templates_dir(tmp_path: Path) -> Path:
    """Create a temporary templates directory with test templates."""
    templates = tmp_path / "templates"
    templates.mkdir()
    return templates


@pytest.fixture
def simple_template(templates_dir: Path) -> Path:
    """Create a simple template with cookiecutter.json."""
    template = templates_dir / "simple-test"
    template.mkdir()

    cookiecutter_json = {
        "project_name": "My Project",
        "project_slug": "{{ cookiecutter.project_name|lower|replace(' ', '-') }}",
        "author_name": "Test Author",
        "author_email": "test@example.com",
        "_python_version": "3.12",
        "_use_mamba": "n",
    }

    with open(template / "cookiecutter.json", "w") as f:
        json.dump(cookiecutter_json, f)

    return template


@pytest.fixture
def template_with_meta(templates_dir: Path) -> Path:
    """Create a template with both cookiecutter.json and template-meta.toml."""
    template = templates_dir / "with-meta"
    template.mkdir()

    cookiecutter_json = {
        "project_name": "My Project",
        "_gcc_version": "14",
        "_llvm_version": "18",
    }

    with open(template / "cookiecutter.json", "w") as f:
        json.dump(cookiecutter_json, f)

    template_meta = """
[template]
is_monorepo_template = false
dependency_format = "cmake"

[arguments]
project_name = "Name of the project"

[tools]
gcc = { version_constraint = ">=14", description = "GCC compiler version" }
llvm = { version_constraint = ">=18", description = "LLVM/Clang version" }
"""

    with open(template / "template-meta.toml", "w") as f:
        f.write(template_meta)

    return template


class TestTemplateArgument:
    """Tests for TemplateArgument dataclass."""

    def test_is_version_variable_true(self) -> None:
        arg = TemplateArgument(name="_python_version", default_value="3.12")
        assert arg.is_version_variable is True

    def test_is_version_variable_false_no_prefix(self) -> None:
        arg = TemplateArgument(name="python_version", default_value="3.12")
        assert arg.is_version_variable is False

    def test_is_version_variable_false_no_suffix(self) -> None:
        arg = TemplateArgument(name="_python", default_value="3.12")
        assert arg.is_version_variable is False

    def test_tool_name_extraction(self) -> None:
        arg = TemplateArgument(name="_python_version", default_value="3.12")
        assert arg.tool_name == "python"

    def test_tool_name_with_underscore(self) -> None:
        arg = TemplateArgument(name="_node_js_version", default_value="18")
        assert arg.tool_name == "node_js"

    def test_tool_name_none_for_non_version(self) -> None:
        arg = TemplateArgument(name="project_name", default_value="test")
        assert arg.tool_name is None


class TestTemplateRequirements:
    """Tests for TemplateRequirements class."""

    def test_template_exists_true(self, templates_dir: Path, simple_template: Path) -> None:
        requirements = TemplateRequirements(templates_dir)
        assert requirements.template_exists("simple-test") is True

    def test_template_exists_false(self, templates_dir: Path) -> None:
        requirements = TemplateRequirements(templates_dir)
        assert requirements.template_exists("nonexistent") is False

    def test_get_arguments_public_only(self, templates_dir: Path, simple_template: Path) -> None:
        requirements = TemplateRequirements(templates_dir)
        args = requirements.get_arguments("simple-test", include_private=False)

        # Should only include public arguments
        arg_names = [a.name for a in args]
        assert "project_name" in arg_names
        assert "author_name" in arg_names
        assert "_python_version" not in arg_names
        assert "_use_mamba" not in arg_names

    def test_get_arguments_include_private(
        self, templates_dir: Path, simple_template: Path
    ) -> None:
        requirements = TemplateRequirements(templates_dir)
        args = requirements.get_arguments("simple-test", include_private=True)

        arg_names = [a.name for a in args]
        assert "project_name" in arg_names
        assert "_python_version" in arg_names
        assert "_use_mamba" in arg_names

    def test_get_public_arguments(self, templates_dir: Path, simple_template: Path) -> None:
        requirements = TemplateRequirements(templates_dir)
        args = requirements.get_public_arguments("simple-test")

        # All should be public
        for arg in args:
            assert arg.is_private is False

    def test_get_version_arguments(self, templates_dir: Path, simple_template: Path) -> None:
        requirements = TemplateRequirements(templates_dir)
        args = requirements.get_version_arguments("simple-test")

        # Should only include version variables
        assert len(args) == 1
        assert args[0].name == "_python_version"
        assert args[0].is_version_variable is True

    def test_get_arguments_with_descriptions_from_meta(
        self, templates_dir: Path, template_with_meta: Path
    ) -> None:
        requirements = TemplateRequirements(templates_dir)
        args = requirements.get_arguments("with-meta", include_private=True)

        # Find project_name argument
        project_arg = next(a for a in args if a.name == "project_name")
        assert project_arg.description == "Name of the project"

    def test_get_argument_descriptions(self, templates_dir: Path, template_with_meta: Path) -> None:
        requirements = TemplateRequirements(templates_dir)
        descriptions = requirements.get_argument_descriptions("with-meta")

        assert "project_name" in descriptions
        assert descriptions["project_name"] == "Name of the project"
        assert "_gcc_version" in descriptions
        assert descriptions["_gcc_version"] == "GCC compiler version"

    def test_get_arguments_nonexistent_template(self, templates_dir: Path) -> None:
        requirements = TemplateRequirements(templates_dir)
        args = requirements.get_arguments("nonexistent")
        assert args == []

    def test_generated_description_for_version(
        self, templates_dir: Path, simple_template: Path
    ) -> None:
        requirements = TemplateRequirements(templates_dir)
        args = requirements.get_arguments("simple-test", include_private=True)

        python_arg = next(a for a in args if a.name == "_python_version")
        assert "python" in python_arg.description.lower()
        assert "version" in python_arg.description.lower()

    def test_argument_default_values_preserved(
        self, templates_dir: Path, simple_template: Path
    ) -> None:
        requirements = TemplateRequirements(templates_dir)
        args = requirements.get_arguments("simple-test", include_private=True)

        python_arg = next(a for a in args if a.name == "_python_version")
        assert python_arg.default_value == "3.12"

        project_arg = next(a for a in args if a.name == "project_name")
        assert project_arg.default_value == "My Project"
