"""Tests for shared template rendering.

This module tests that shared templates can be rendered with various
toolchain combinations and produce valid output.
"""

import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from jinja2 import Environment, FileSystemLoader


@dataclass
class Toolchain:
    """Toolchain configuration for template rendering."""

    has_python: bool = False
    has_cpp: bool = False
    has_node: bool = False
    has_rust: bool = False
    min_python_version: str = "3.12"
    min_gcc_version: int = 14
    min_llvm_version: int = 18


@dataclass
class RenderContext:
    """Render context for template rendering tests."""

    name: str
    cookiecutter: dict[str, Any]
    toolchain: Toolchain
    package_managers: list[str] = field(default_factory=list)
    validation_modules: list[str] = field(default_factory=list)


# Test contexts for different template combinations
PYTHON_ONLY_CONTEXT = RenderContext(
    name="python-only",
    cookiecutter={
        "project_name": "Test Python Project",
        "package_name": "test_python",
        "_python_version": "3.12",
        "_use_mamba": "n",
    },
    toolchain=Toolchain(has_python=True),
    package_managers=["spack"],
    validation_modules=[],  # No validation for simple Python
)

PYTHON_WITH_VALIDATION_CONTEXT = RenderContext(
    name="python-with-validation",
    cookiecutter={
        "project_name": "Test Python Project",
        "package_name": "test_python",
        "_python_version": "3.12",
        "_use_mamba": "n",
    },
    toolchain=Toolchain(has_python=True),
    package_managers=["spack"],
    validation_modules=["python-validation"],
)

CPP_ONLY_CONTEXT = RenderContext(
    name="cpp-only",
    cookiecutter={
        "project_name": "Test C++ Project",
        "package_name": "test_cpp",
        "_gcc_version": "15.2.0",
        "_llvm_version": "21.1.4",
        "_cmake_version": "3.31.6",
        "_ninja_version": "1.12.1",
    },
    toolchain=Toolchain(has_cpp=True),
    package_managers=["spack"],
    validation_modules=["cpp-validation"],
)

HYBRID_PYTHON_CPP_CONTEXT = RenderContext(
    name="hybrid-python-cpp",
    cookiecutter={
        "project_name": "Test Nanobind Project",
        "package_name": "test_nanobind",
        "_python_version": "3.12",
        "_gcc_version": "15.2.0",
        "_llvm_version": "21.1.4",
        "_cmake_version": "3.31.6",
        "_ninja_version": "1.12.1",
    },
    toolchain=Toolchain(has_python=True, has_cpp=True),
    package_managers=["spack"],
    validation_modules=["python-validation", "cpp-validation"],
)

ALL_PACKAGE_MANAGERS_CONTEXT = RenderContext(
    name="all-package-managers",
    cookiecutter={
        "project_name": "Test Full Project",
        "package_name": "test_full",
        "_python_version": "3.12",
        "_use_spack": "y",
        "_use_mise": "y",
        "_use_mamba": "y",
    },
    toolchain=Toolchain(has_python=True),
    package_managers=["spack", "mise", "mamba"],
    validation_modules=[],
)

EMPTY_VALIDATION_CONTEXT = RenderContext(
    name="empty-validation",
    cookiecutter={
        "project_name": "Test Base Only Project",
        "package_name": "test_base",
        "_python_version": "3.12",
    },
    toolchain=Toolchain(has_python=True),
    package_managers=["spack"],
    validation_modules=[],  # Empty - should produce base-only script
)

ALL_CONTEXTS = [
    PYTHON_ONLY_CONTEXT,
    PYTHON_WITH_VALIDATION_CONTEXT,
    CPP_ONLY_CONTEXT,
    HYBRID_PYTHON_CPP_CONTEXT,
    ALL_PACKAGE_MANAGERS_CONTEXT,
    EMPTY_VALIDATION_CONTEXT,
]


@pytest.fixture
def templates_dir() -> Path:
    """Return the shared templates directory."""
    return Path(__file__).parent.parent


@pytest.fixture
def jinja_env(templates_dir: Path) -> Environment:
    """Create Jinja2 environment for template rendering."""
    return Environment(
        loader=FileSystemLoader(str(templates_dir)),
        keep_trailing_newline=True,
    )


class TestJinja2Syntax:
    """Test that all templates have valid Jinja2 syntax."""

    def test_all_templates_parse(self, templates_dir: Path, jinja_env: Environment) -> None:
        """Verify all .j2 files can be parsed."""
        for template_file in templates_dir.rglob("*.j2"):
            # Skip test directory
            if "tests" in template_file.parts:
                continue
            try:
                jinja_env.parse(template_file.read_text())
            except Exception as e:
                pytest.fail(f"Failed to parse {template_file}: {e}")


class TestSpackEnsureComposition:
    """Test spack-ensure.sh template composition."""

    def compose_spack_ensure(
        self,
        jinja_env: Environment,
        context: RenderContext,
    ) -> str:
        """Compose a complete spack-ensure.sh script from modules."""
        parts = []

        # Render base template
        base_template = jinja_env.get_template("spack-ensure/base.sh.j2")
        parts.append(
            base_template.render(
                cookiecutter=context.cookiecutter,
                toolchain=context.toolchain,
            )
        )

        # Render validation modules
        for module in context.validation_modules:
            module_template = jinja_env.get_template(f"spack-ensure/{module}.sh.j2")
            parts.append(
                module_template.render(
                    cookiecutter=context.cookiecutter,
                    toolchain=context.toolchain,
                )
            )

        # Render main fragments
        fragments = []
        for module in context.validation_modules:
            fragment_path = f"spack-ensure/main_fragments/{module}.sh.j2"
            try:
                fragment_template = jinja_env.get_template(fragment_path)
                fragments.append(
                    fragment_template.render(
                        cookiecutter=context.cookiecutter,
                        toolchain=context.toolchain,
                    )
                )
            except Exception:
                pass  # Fragment may not exist for all modules

        # Render main skeleton
        main_template = jinja_env.get_template("spack-ensure/main_skeleton.sh.j2")
        parts.append(
            main_template.render(
                cookiecutter=context.cookiecutter,
                toolchain=context.toolchain,
                validation_fragments=fragments,
            )
        )

        return "\n".join(parts)

    @pytest.mark.parametrize("context", ALL_CONTEXTS, ids=lambda c: c.name)
    def test_compose_spack_ensure(
        self,
        jinja_env: Environment,
        context: RenderContext,
    ) -> None:
        """Test that spack-ensure.sh can be composed for each context."""
        script = self.compose_spack_ensure(jinja_env, context)

        # Basic sanity checks
        assert "#!/usr/bin/env bash" in script
        assert "function main()" in script
        assert 'main "$@"' in script

        # Check validation functions are present when modules are included
        if "python-validation" in context.validation_modules:
            assert "validate_python_version" in script
            assert "PYTHON_VERSION=" in script

        if "cpp-validation" in context.validation_modules:
            assert "validate_gcc_version" in script
            assert "validate_llvm_version" in script
            assert "GCC_VERSION=" in script
            assert "LLVM_VERSION=" in script

    def test_empty_validation_produces_base_only(
        self,
        jinja_env: Environment,
    ) -> None:
        """Test that empty validation_modules produces base-only script."""
        script = self.compose_spack_ensure(jinja_env, EMPTY_VALIDATION_CONTEXT)

        # Should have base functions
        assert "function find_spack()" in script
        assert "function install_spack()" in script
        assert "function main()" in script

        # Should NOT have validation functions
        assert "validate_python_version" not in script
        assert "validate_gcc_version" not in script
        assert "validate_llvm_version" not in script

    @pytest.mark.parametrize("context", ALL_CONTEXTS, ids=lambda c: c.name)
    def test_shellcheck_passes(
        self,
        jinja_env: Environment,
        context: RenderContext,
    ) -> None:
        """Test that rendered scripts pass shellcheck."""
        script = self.compose_spack_ensure(jinja_env, context)

        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".sh",
            delete=False,
        ) as f:
            f.write(script)
            f.flush()

            try:
                result = subprocess.run(
                    ["shellcheck", "-x", f.name],
                    capture_output=True,
                    text=True,
                )
                if result.returncode != 0:
                    pytest.fail(
                        f"shellcheck failed for {context.name}:\n"
                        f"stdout: {result.stdout}\n"
                        f"stderr: {result.stderr}"
                    )
            finally:
                Path(f.name).unlink()


class TestEnsureEnvironmentTemplate:
    """Test ensure-environment.sh.j2 template."""

    @pytest.mark.parametrize("context", ALL_CONTEXTS, ids=lambda c: c.name)
    def test_render_ensure_environment(
        self,
        jinja_env: Environment,
        context: RenderContext,
    ) -> None:
        """Test that ensure-environment.sh can be rendered."""
        template = jinja_env.get_template("ensure-environment.sh.j2")
        script = template.render(
            cookiecutter=context.cookiecutter,
            package_managers=context.package_managers,
        )

        # Basic sanity checks
        assert "#!/usr/bin/env bash" in script
        assert "_PROJECT_ENV_LOADED" in script

        # Check package manager modules are present
        if "spack" in context.package_managers:
            assert "_activate_spack" in script

        if "mise" in context.package_managers:
            assert "_activate_mise" in script

        if "mamba" in context.package_managers:
            assert "_activate_mamba" in script

    @pytest.mark.parametrize("context", ALL_CONTEXTS, ids=lambda c: c.name)
    def test_shellcheck_passes(
        self,
        jinja_env: Environment,
        context: RenderContext,
    ) -> None:
        """Test that rendered scripts pass shellcheck."""
        template = jinja_env.get_template("ensure-environment.sh.j2")
        script = template.render(
            cookiecutter=context.cookiecutter,
            package_managers=context.package_managers,
        )

        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".sh",
            delete=False,
        ) as f:
            f.write(script)
            f.flush()

            try:
                result = subprocess.run(
                    ["shellcheck", "-x", f.name],
                    capture_output=True,
                    text=True,
                )
                if result.returncode != 0:
                    pytest.fail(
                        f"shellcheck failed for {context.name}:\n"
                        f"stdout: {result.stdout}\n"
                        f"stderr: {result.stderr}"
                    )
            finally:
                Path(f.name).unlink()


class TestSpackYamlTemplate:
    """Test spack.yaml.j2 template."""

    @pytest.mark.parametrize("context", ALL_CONTEXTS, ids=lambda c: c.name)
    def test_render_spack_yaml(
        self,
        jinja_env: Environment,
        context: RenderContext,
    ) -> None:
        """Test that spack.yaml can be rendered."""
        template = jinja_env.get_template("spack.yaml.j2")
        yaml_content = template.render(
            cookiecutter=context.cookiecutter,
            toolchain=context.toolchain,
        )

        # Basic sanity checks
        assert "spack:" in yaml_content
        assert "specs:" in yaml_content

        # Check language-specific specs
        if context.toolchain.has_python:
            assert "python@" in yaml_content

        if context.toolchain.has_cpp:
            assert "gcc@" in yaml_content
            assert "llvm@" in yaml_content
            assert "cmake@" in yaml_content
            assert "ninja@" in yaml_content


class TestEnvironmentYmlTemplate:
    """Test environment.yml.j2 template."""

    @pytest.mark.parametrize("context", ALL_CONTEXTS, ids=lambda c: c.name)
    def test_render_environment_yml(
        self,
        jinja_env: Environment,
        context: RenderContext,
    ) -> None:
        """Test that environment.yml can be rendered."""
        template = jinja_env.get_template("environment.yml.j2")
        yaml_content = template.render(
            cookiecutter=context.cookiecutter,
        )

        # Basic sanity checks
        assert "name:" in yaml_content
        assert "channels:" in yaml_content
        assert "dependencies:" in yaml_content
        assert "python=" in yaml_content
