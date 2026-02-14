"""Tests for SharedTemplateManager."""

from __future__ import annotations

import stat
from pathlib import Path

import pytest
from cookiecutter_hooks.shared_templates import (
    RenderResult,
    SharedTemplateManager,
    TemplateInfo,
)
from cookiecutter_hooks.template_context import Toolchain


@pytest.fixture
def temp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory."""
    project = tmp_path / "test-project"
    project.mkdir()
    return project


@pytest.fixture
def temp_templates_dir(tmp_path: Path) -> Path:
    """Create a temporary templates directory with test templates."""
    templates_dir = tmp_path / "shared-templates"
    templates_dir.mkdir()

    # Create ensure-environment.sh.j2
    ensure_env = templates_dir / "ensure-environment.sh.j2"
    ensure_env.write_text("""\
#!/usr/bin/env bash
# Test ensure-environment.sh
{% if 'spack' in package_managers %}
echo "Spack enabled"
{% endif %}
{% if 'mise' in package_managers %}
echo "Mise enabled"
{% endif %}
""")

    # Create spack.yaml.j2
    spack_yaml = templates_dir / "spack.yaml.j2"
    spack_yaml.write_text("""\
---
# Spack environment for {{ cookiecutter.project_name }}
spack:
  specs:
{% if toolchain.has_python %}
    - python@{{ cookiecutter._python_version }}
{% endif %}
{% if toolchain.has_cpp %}
    - gcc@{{ cookiecutter._gcc_version }}
{% endif %}
  view: true
""")

    # Create environment.yml.j2
    env_yml = templates_dir / "environment.yml.j2"
    env_yml.write_text("""\
---
name: {{ package_name | default(cookiecutter.package_name) }}
channels: {{ channels | default(['conda-forge']) | tojson }}
dependencies:
  - python={{ python_version | default(cookiecutter._python_version) }}
  - pip
""")

    # Create spack-ensure modular script structure
    spack_ensure_dir = templates_dir / "spack-ensure"
    spack_ensure_dir.mkdir()

    base_sh = spack_ensure_dir / "base.sh.j2"
    base_sh.write_text("""\
#!/usr/bin/env bash
# Base spack-ensure script
set -euo pipefail

echo "Base script loaded"
""")

    python_validation = spack_ensure_dir / "python-validation.sh.j2"
    python_validation.write_text("""\
# Python validation module
validate_python_version() {
    echo "Validating Python version"
}
""")

    cpp_validation = spack_ensure_dir / "cpp-validation.sh.j2"
    cpp_validation.write_text("""\
# C++ validation module
validate_gcc_version() {
    echo "Validating GCC version"
}
""")

    main_fragments_dir = spack_ensure_dir / "main_fragments"
    main_fragments_dir.mkdir()

    python_fragment = main_fragments_dir / "python-validation.sh.j2"
    python_fragment.write_text("""\
# Python validation in main
if [[ -n "$PYTHON_VERSION" ]]; then
    validate_python_version
fi
""")

    cpp_fragment = main_fragments_dir / "cpp-validation.sh.j2"
    cpp_fragment.write_text("""\
# C++ validation in main
if [[ -n "$GCC_VERSION" ]]; then
    validate_gcc_version
fi
""")

    main_skeleton = spack_ensure_dir / "main_skeleton.sh.j2"
    main_skeleton.write_text("""\
# Main function
main() {
    echo "Starting spack-ensure"
{% for fragment in validation_fragments %}
{{ fragment }}
{% endfor %}
    echo "Done"
}

main "$@"
""")

    return templates_dir


@pytest.fixture
def python_toolchain() -> Toolchain:
    """Create a Python-only toolchain."""
    return Toolchain(
        primary_language="python",
        package_managers=["spack"],
        spack_categories=["python"],
    )


@pytest.fixture
def cpp_python_toolchain() -> Toolchain:
    """Create a C++ + Python toolchain."""
    return Toolchain(
        primary_language="python",
        secondary_languages=["cpp"],
        package_managers=["spack"],
        spack_categories=["python", "cpp-toolchain"],
        validation_modules=["python-validation", "cpp-validation"],
    )


class TestTemplateInfo:
    """Tests for TemplateInfo dataclass."""

    def test_template_info_creation(self) -> None:
        """Test creating TemplateInfo."""
        info = TemplateInfo(
            description="Test template",
            output_executable=True,
            required_context=["toolchain"],
            optional_context=["specs"],
        )
        assert info.description == "Test template"
        assert info.output_executable is True
        assert info.required_context == ["toolchain"]
        assert info.optional_context == ["specs"]
        assert info.is_modular is False

    def test_template_info_modular(self) -> None:
        """Test creating modular TemplateInfo."""
        info = TemplateInfo(
            description="Modular script",
            output_executable=True,
            required_context=["toolchain"],
            is_modular=True,
        )
        assert info.is_modular is True


class TestRenderResult:
    """Tests for RenderResult dataclass."""

    def test_render_result_success(self, tmp_path: Path) -> None:
        """Test successful RenderResult."""
        output_path = tmp_path / "output.sh"
        result = RenderResult(output_path=output_path, content="#!/bin/bash\necho hello")
        assert result.success is True
        assert result.output_path == output_path
        assert result.errors == []

    def test_render_result_failure(self) -> None:
        """Test failed RenderResult."""
        result = RenderResult(
            output_path=None,
            content="",
            errors=["Template not found"],
        )
        assert result.success is False
        assert result.output_path is None
        assert "Template not found" in result.errors


class TestSharedTemplateManager:
    """Tests for SharedTemplateManager class."""

    def test_get_available_templates(self, temp_project: Path, temp_templates_dir: Path) -> None:
        """Test getting available templates."""
        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        templates = manager.get_available_templates()

        assert "ensure-environment.sh.j2" in templates
        assert "spack.yaml.j2" in templates
        assert "environment.yml.j2" in templates
        assert "spack-ensure" in templates

    def test_render_ensure_environment_spack_only(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
        python_toolchain: Toolchain,
    ) -> None:
        """Test rendering ensure-environment.sh with spack only."""
        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        manager._context_builder = manager._context_builder.with_toolchain(python_toolchain)

        result = manager.render_template(
            "ensure-environment.sh.j2",
            "scripts/ensure-environment.sh",
        )

        assert result.success is True
        assert result.output_path is not None
        assert result.output_path.exists()

        content = result.output_path.read_text()
        assert "Spack enabled" in content
        assert "Mise enabled" not in content

        # Check executable permission
        mode = result.output_path.stat().st_mode
        assert mode & stat.S_IXUSR

    def test_render_ensure_environment_spack_and_mise(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
    ) -> None:
        """Test rendering ensure-environment.sh with spack and mise."""
        toolchain = Toolchain(
            primary_language="ruby",
            package_managers=["spack", "mise"],
            spack_categories=["java"],
            mise_categories=["ruby"],
        )
        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        manager._context_builder = manager._context_builder.with_toolchain(toolchain)

        result = manager.render_template(
            "ensure-environment.sh.j2",
            "scripts/ensure-environment.sh",
        )

        assert result.success is True
        content = result.output_path.read_text()
        assert "Spack enabled" in content
        assert "Mise enabled" in content

    def test_render_spack_yaml_python(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
        python_toolchain: Toolchain,
    ) -> None:
        """Test rendering spack.yaml for Python project."""
        cc_context = {
            "project_name": "My Python Project",
            "_python_version": "3.12",
        }
        manager = SharedTemplateManager(
            temp_project, temp_templates_dir, cookiecutter_context=cc_context
        )
        manager._context_builder = manager._context_builder.with_toolchain(python_toolchain)

        result = manager.render_template("spack.yaml.j2", "spack.yaml")

        assert result.success is True
        content = result.output_path.read_text()
        assert "My Python Project" in content
        assert "python@3.12" in content
        assert "gcc@" not in content

    def test_render_spack_yaml_cpp_python(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
        cpp_python_toolchain: Toolchain,
    ) -> None:
        """Test rendering spack.yaml for C++ + Python project."""
        cc_context = {
            "project_name": "Nanobind Project",
            "_python_version": "3.12",
            "_gcc_version": "15",
        }
        manager = SharedTemplateManager(
            temp_project, temp_templates_dir, cookiecutter_context=cc_context
        )
        manager._context_builder = manager._context_builder.with_toolchain(cpp_python_toolchain)

        result = manager.render_template("spack.yaml.j2", "spack.yaml")

        assert result.success is True
        content = result.output_path.read_text()
        assert "python@3.12" in content
        assert "gcc@15" in content

    def test_render_environment_yml(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
    ) -> None:
        """Test rendering environment.yml."""
        cc_context = {
            "project_name": "Test Project",
            "package_name": "test_package",
            "_python_version": "3.11",
        }
        manager = SharedTemplateManager(
            temp_project, temp_templates_dir, cookiecutter_context=cc_context
        )

        result = manager.render_template("environment.yml.j2", "environment.yml")

        assert result.success is True
        content = result.output_path.read_text()
        assert "name: test_package" in content
        assert "python=3.11" in content

    def test_render_unknown_template(self, temp_project: Path, temp_templates_dir: Path) -> None:
        """Test error for unknown template."""
        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        result = manager.render_template("nonexistent.j2", "output.txt")

        assert result.success is False
        assert "Unknown template" in result.errors[0]

    def test_render_modular_template_with_render_template(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
        python_toolchain: Toolchain,
    ) -> None:
        """Test that modular templates require render_modular_script."""
        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        manager._context_builder = manager._context_builder.with_toolchain(python_toolchain)

        result = manager.render_template("spack-ensure", "scripts/spack-ensure.sh")

        assert result.success is False
        assert "modular" in result.errors[0].lower()

    def test_render_modular_script_base_only(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
        python_toolchain: Toolchain,
    ) -> None:
        """Test rendering modular script with no validation modules."""
        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        manager._context_builder = manager._context_builder.with_toolchain(python_toolchain)

        result = manager.render_modular_script(
            "spack-ensure",
            [],  # No validation modules
            "scripts/spack-ensure.sh",
        )

        assert result.success is True
        content = result.output_path.read_text()
        assert "Base script loaded" in content
        assert "validate_python_version" not in content

    def test_render_modular_script_with_python_validation(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
        python_toolchain: Toolchain,
    ) -> None:
        """Test rendering modular script with Python validation."""
        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        manager._context_builder = manager._context_builder.with_toolchain(python_toolchain)

        result = manager.render_modular_script(
            "spack-ensure",
            ["python-validation"],
            "scripts/spack-ensure.sh",
        )

        assert result.success is True
        content = result.output_path.read_text()
        assert "Base script loaded" in content
        assert "validate_python_version" in content
        assert "validate_gcc_version" not in content

    def test_render_modular_script_with_both_validations(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
        cpp_python_toolchain: Toolchain,
    ) -> None:
        """Test rendering modular script with both Python and C++ validation."""
        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        manager._context_builder = manager._context_builder.with_toolchain(cpp_python_toolchain)

        result = manager.render_modular_script(
            "spack-ensure",
            ["python-validation", "cpp-validation"],
            "scripts/spack-ensure.sh",
        )

        assert result.success is True
        content = result.output_path.read_text()
        assert "Base script loaded" in content
        assert "validate_python_version" in content
        assert "validate_gcc_version" in content

    def test_render_modular_script_executable(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
        python_toolchain: Toolchain,
    ) -> None:
        """Test that modular scripts are made executable."""
        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        manager._context_builder = manager._context_builder.with_toolchain(python_toolchain)

        result = manager.render_modular_script(
            "spack-ensure",
            [],
            "scripts/spack-ensure.sh",
        )

        assert result.success is True
        mode = result.output_path.stat().st_mode
        assert mode & stat.S_IXUSR

    def test_render_modular_script_unknown_module(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
        python_toolchain: Toolchain,
    ) -> None:
        """Test error for unknown validation module."""
        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        manager._context_builder = manager._context_builder.with_toolchain(python_toolchain)

        result = manager.render_modular_script(
            "spack-ensure",
            ["unknown-validation"],
            "scripts/spack-ensure.sh",
        )

        assert result.success is False
        assert "error" in result.errors[0].lower() or "unknown" in result.errors[0].lower()

    def test_configure_from_template_meta(
        self, temp_project: Path, temp_templates_dir: Path, tmp_path: Path
    ) -> None:
        """Test configuring manager from template-meta.toml."""
        meta_path = tmp_path / "template-meta.toml"
        meta_path.write_text("""\
[environment]
tools = ["spack", "mise"]

[environment.spack]
categories = ["python"]

[environment.mise]
categories = []
""")

        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        manager.configure_from_template_meta(meta_path)

        result = manager.render_template(
            "ensure-environment.sh.j2",
            "scripts/ensure-environment.sh",
        )

        assert result.success is True
        content = result.output_path.read_text()
        assert "Spack enabled" in content
        assert "Mise enabled" in content

    def test_configure_cookiecutter_context(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
        python_toolchain: Toolchain,
    ) -> None:
        """Test configuring cookiecutter context."""
        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        manager._context_builder = manager._context_builder.with_toolchain(python_toolchain)
        manager.configure_cookiecutter_context(
            {
                "project_name": "Updated Project",
                "_python_version": "3.13",
            }
        )

        result = manager.render_template("spack.yaml.j2", "spack.yaml")

        assert result.success is True
        content = result.output_path.read_text()
        assert "Updated Project" in content
        assert "python@3.13" in content

    def test_rendered_files_tracking(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
        python_toolchain: Toolchain,
    ) -> None:
        """Test that rendered files are tracked."""
        manager = SharedTemplateManager(temp_project, temp_templates_dir)
        manager._context_builder = manager._context_builder.with_toolchain(python_toolchain)

        manager.render_template(
            "ensure-environment.sh.j2",
            "scripts/ensure-environment.sh",
        )
        manager.render_modular_script(
            "spack-ensure",
            [],
            "scripts/spack-ensure.sh",
        )

        assert len(manager.rendered_files) == 2

    def test_extra_context_in_render(
        self,
        temp_project: Path,
        temp_templates_dir: Path,
    ) -> None:
        """Test passing extra context to render_template."""
        cc_context = {
            "project_name": "Test",
            "package_name": "test_pkg",
            "_python_version": "3.12",
        }
        manager = SharedTemplateManager(
            temp_project, temp_templates_dir, cookiecutter_context=cc_context
        )

        result = manager.render_template(
            "environment.yml.j2",
            "environment.yml",
            extra_context={
                "package_name": "custom_name",
                "channels": ["conda-forge", "bioconda"],
            },
        )

        assert result.success is True
        content = result.output_path.read_text()
        assert "name: custom_name" in content
        assert "bioconda" in content


class TestIntegrationWithRealTemplates:
    """Integration tests using real templates from scripts/shared-templates/."""

    def test_render_real_ensure_environment(self, temp_project: Path) -> None:
        """Test rendering real ensure-environment.sh.j2 template."""
        manager = SharedTemplateManager(temp_project)
        toolchain = Toolchain(
            primary_language="python",
            package_managers=["spack"],
            spack_categories=["python"],
        )
        manager._context_builder = manager._context_builder.with_toolchain(toolchain)

        result = manager.render_template(
            "ensure-environment.sh.j2",
            "scripts/ensure-environment.sh",
        )

        assert result.success is True
        content = result.output_path.read_text()
        assert "#!/usr/bin/env bash" in content
        assert "_activate_spack" in content

    def test_render_real_spack_yaml(self, temp_project: Path) -> None:
        """Test rendering real spack.yaml.j2 template."""
        cc_context = {
            "project_name": "Integration Test",
            "_python_version": "3.12",
        }
        manager = SharedTemplateManager(temp_project, cookiecutter_context=cc_context)
        toolchain = Toolchain(
            primary_language="python",
            package_managers=["spack"],
            spack_categories=["python"],
        )
        manager._context_builder = manager._context_builder.with_toolchain(toolchain)

        result = manager.render_template("spack.yaml.j2", "spack.yaml")

        assert result.success is True
        content = result.output_path.read_text()
        assert "spack:" in content
        assert "specs:" in content
        assert "python@3.12" in content

    def test_render_real_environment_yml(self, temp_project: Path) -> None:
        """Test rendering real environment.yml.j2 template."""
        cc_context = {
            "project_name": "Integration Test",
            "package_name": "integration_test",
            "_python_version": "3.11",
        }
        manager = SharedTemplateManager(temp_project, cookiecutter_context=cc_context)

        result = manager.render_template("environment.yml.j2", "environment.yml")

        assert result.success is True
        content = result.output_path.read_text()
        assert "name: integration_test" in content
        assert "python=3.11" in content
