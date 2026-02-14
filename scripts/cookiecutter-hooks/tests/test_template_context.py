"""Tests for TemplateContextBuilder and Toolchain."""

from __future__ import annotations

from pathlib import Path

import pytest
from cookiecutter_hooks.template_context import (
    TemplateContextBuilder,
    Toolchain,
    get_default_templates_dir,
)


@pytest.fixture
def temp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory."""
    project = tmp_path / "test-project"
    project.mkdir()
    return project


@pytest.fixture
def python_template_meta(tmp_path: Path) -> Path:
    """Create a template-meta.toml for a Python-only template."""
    meta_path = tmp_path / "template-meta.toml"
    meta_path.write_text("""\
[template]
is_monorepo_template = false
dependency_format = "poetry"

[environment]
tools = ["spack"]

[environment.spack]
categories = ["python"]

[environment.mise]
categories = []
""")
    return meta_path


@pytest.fixture
def cpp_python_template_meta(tmp_path: Path) -> Path:
    """Create a template-meta.toml for a C++ + Python template."""
    meta_path = tmp_path / "template-meta.toml"
    meta_path.write_text("""\
[template]
is_monorepo_template = false
dependency_format = "poetry"

[environment]
tools = ["spack"]

[environment.spack]
categories = ["python", "cpp-toolchain"]

[environment.mise]
categories = []

[environment.validation]
modules = ["python-validation", "cpp-validation"]
""")
    return meta_path


@pytest.fixture
def asciidoc_template_meta(tmp_path: Path) -> Path:
    """Create a template-meta.toml for asciidoc-framework template."""
    meta_path = tmp_path / "template-meta.toml"
    meta_path.write_text("""\
[template]
is_monorepo_template = false
dependency_format = "none"

[environment]
tools = ["spack", "mise"]

[environment.spack]
categories = ["java", "documentation-tools"]

[environment.mise]
categories = ["ruby"]
""")
    return meta_path


class TestToolchain:
    """Tests for Toolchain dataclass."""

    def test_from_template_meta_python_only(self, python_template_meta: Path) -> None:
        """Test creating Toolchain from Python-only template."""
        toolchain = Toolchain.from_template_meta(python_template_meta)

        assert toolchain.primary_language == "python"
        assert toolchain.secondary_languages == []
        assert toolchain.package_managers == ["spack"]
        assert toolchain.spack_categories == ["python"]
        assert toolchain.mise_categories == []
        assert toolchain.validation_modules == []

    def test_from_template_meta_cpp_python(self, cpp_python_template_meta: Path) -> None:
        """Test creating Toolchain from C++ + Python template."""
        toolchain = Toolchain.from_template_meta(cpp_python_template_meta)

        assert toolchain.primary_language == "python"
        assert "cpp" in toolchain.secondary_languages
        assert toolchain.package_managers == ["spack"]
        assert "python" in toolchain.spack_categories
        assert "cpp-toolchain" in toolchain.spack_categories
        assert toolchain.validation_modules == ["python-validation", "cpp-validation"]

    def test_from_template_meta_asciidoc(self, asciidoc_template_meta: Path) -> None:
        """Test creating Toolchain from asciidoc-framework template."""
        toolchain = Toolchain.from_template_meta(asciidoc_template_meta)

        assert toolchain.primary_language == "ruby"
        assert "java" in toolchain.secondary_languages
        assert toolchain.package_managers == ["spack", "mise"]
        assert toolchain.spack_categories == ["java", "documentation-tools"]
        assert toolchain.mise_categories == ["ruby"]
        assert toolchain.validation_modules == []

    def test_from_template_meta_file_not_found(self, tmp_path: Path) -> None:
        """Test error when template-meta.toml doesn't exist."""
        with pytest.raises(FileNotFoundError):
            Toolchain.from_template_meta(tmp_path / "nonexistent.toml")

    def test_has_python_property(self, python_template_meta: Path) -> None:
        """Test has_python property."""
        toolchain = Toolchain.from_template_meta(python_template_meta)
        assert toolchain.has_python is True
        assert toolchain.has_cpp is False
        assert toolchain.has_node is False
        assert toolchain.has_rust is False

    def test_has_cpp_property(self, cpp_python_template_meta: Path) -> None:
        """Test has_cpp property."""
        toolchain = Toolchain.from_template_meta(cpp_python_template_meta)
        assert toolchain.has_python is True
        assert toolchain.has_cpp is True

    def test_get_spack_modules(self, cpp_python_template_meta: Path) -> None:
        """Test get_spack_modules returns validation_modules."""
        toolchain = Toolchain.from_template_meta(cpp_python_template_meta)
        modules = toolchain.get_spack_modules()
        assert modules == ["python-validation", "cpp-validation"]

    def test_get_spack_modules_empty(self, python_template_meta: Path) -> None:
        """Test get_spack_modules returns empty list when no validation."""
        toolchain = Toolchain.from_template_meta(python_template_meta)
        modules = toolchain.get_spack_modules()
        assert modules == []

    def test_toolchain_direct_construction(self) -> None:
        """Test constructing Toolchain directly."""
        toolchain = Toolchain(
            primary_language="rust",
            secondary_languages=[],
            package_managers=["spack"],
            spack_categories=["rust"],
            mise_categories=[],
            validation_modules=[],
        )
        assert toolchain.primary_language == "rust"
        assert toolchain.has_rust is True
        assert toolchain.has_python is False


class TestTemplateContextBuilder:
    """Tests for TemplateContextBuilder class."""

    def test_empty_build(self, temp_project: Path) -> None:
        """Test building empty context."""
        builder = TemplateContextBuilder(temp_project)
        context = builder.build()
        assert context == {}

    def test_from_cookiecutter_context(self, temp_project: Path) -> None:
        """Test adding cookiecutter context."""
        builder = TemplateContextBuilder(temp_project)
        cc_context = {
            "project_name": "My Project",
            "_python_version": "3.12",
        }
        context = builder.from_cookiecutter_context(cc_context).build()

        assert "cookiecutter" in context
        assert context["cookiecutter"]["project_name"] == "My Project"
        assert context["cookiecutter"]["_python_version"] == "3.12"

    def test_from_template_meta(self, temp_project: Path, python_template_meta: Path) -> None:
        """Test adding context from template-meta.toml."""
        builder = TemplateContextBuilder(temp_project)
        context = builder.from_template_meta(python_template_meta).build()

        assert "toolchain" in context
        assert context["toolchain"].primary_language == "python"
        assert "package_managers" in context
        assert context["package_managers"] == ["spack"]

    def test_with_toolchain(self, temp_project: Path) -> None:
        """Test adding toolchain directly."""
        toolchain = Toolchain(
            primary_language="cpp",
            package_managers=["spack"],
            spack_categories=["cpp-toolchain"],
        )
        builder = TemplateContextBuilder(temp_project)
        context = builder.with_toolchain(toolchain).build()

        assert context["toolchain"] == toolchain
        assert context["package_managers"] == ["spack"]

    def test_with_validation_modules_override(
        self, temp_project: Path, python_template_meta: Path
    ) -> None:
        """Test overriding validation modules."""
        builder = TemplateContextBuilder(temp_project)
        context = (
            builder.from_template_meta(python_template_meta)
            .with_validation_modules(["python-validation"])
            .build()
        )

        assert context["validation_modules"] == ["python-validation"]

    def test_with_extra_context(self, temp_project: Path) -> None:
        """Test adding extra context."""
        builder = TemplateContextBuilder(temp_project)
        context = builder.with_extra(specs=["cmake", "ninja"], custom_var="value").build()

        assert context["specs"] == ["cmake", "ninja"]
        assert context["custom_var"] == "value"

    def test_fluent_interface(self, temp_project: Path, python_template_meta: Path) -> None:
        """Test fluent interface chaining."""
        cc_context = {"project_name": "Test"}
        context = (
            TemplateContextBuilder(temp_project)
            .from_cookiecutter_context(cc_context)
            .from_template_meta(python_template_meta)
            .with_extra(extra_key="extra_value")
            .build()
        )

        assert context["cookiecutter"]["project_name"] == "Test"
        assert context["toolchain"].primary_language == "python"
        assert context["extra_key"] == "extra_value"


class TestGetDefaultTemplatesDir:
    """Tests for get_default_templates_dir function."""

    def test_returns_path(self) -> None:
        """Test that function returns a Path."""
        result = get_default_templates_dir()
        assert isinstance(result, Path)

    def test_env_var_override(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test SHARED_TEMPLATES_DIR environment variable override."""
        custom_dir = tmp_path / "custom-templates"
        custom_dir.mkdir()
        monkeypatch.setenv("SHARED_TEMPLATES_DIR", str(custom_dir))

        result = get_default_templates_dir()
        assert result == custom_dir

    def test_default_path_structure(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test default path ends with shared-templates."""
        monkeypatch.delenv("SHARED_TEMPLATES_DIR", raising=False)
        result = get_default_templates_dir()
        assert result.name == "shared-templates"
