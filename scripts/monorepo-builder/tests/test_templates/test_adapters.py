"""Tests for template adapters."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from monorepo_builder.core.models import SubprojectConfig
from monorepo_builder.templates import (
    AdapterRegistry,
    CppTemplateAdapter,
    DocumentationTemplateAdapter,
    MixedTemplateAdapter,
    MobileTemplateAdapter,
    PresentationTemplateAdapter,
    PythonTemplateAdapter,
    ShellTemplateAdapter,
    TemplateCategory,
    get_adapter_for_category,
    get_adapter_for_template,
)

if TYPE_CHECKING:
    pass


class TestGetAdapterForTemplate:
    """Tests for get_adapter_for_template function."""

    def test_returns_python_adapter_for_simple_python(self) -> None:
        """Test that simple-python-1 gets PythonTemplateAdapter."""
        adapter = get_adapter_for_template("simple-python-1")
        assert isinstance(adapter, PythonTemplateAdapter)

    def test_returns_python_adapter_for_mcp_server(self) -> None:
        """Test that mcp-server-python gets PythonTemplateAdapter."""
        adapter = get_adapter_for_template("mcp-server-python")
        assert isinstance(adapter, PythonTemplateAdapter)

    def test_returns_cpp_adapter_for_simple_cpp(self) -> None:
        """Test that simple-cpp23 gets CppTemplateAdapter."""
        adapter = get_adapter_for_template("simple-cpp23")
        assert isinstance(adapter, CppTemplateAdapter)

    def test_returns_mixed_adapter_for_nanobind(self) -> None:
        """Test that nanobind-cpp23-poetry gets MixedTemplateAdapter."""
        adapter = get_adapter_for_template("nanobind-cpp23-poetry")
        assert isinstance(adapter, MixedTemplateAdapter)

    def test_returns_shell_adapter_for_bash(self) -> None:
        """Test that bash gets ShellTemplateAdapter."""
        adapter = get_adapter_for_template("bash")
        assert isinstance(adapter, ShellTemplateAdapter)

    def test_returns_documentation_adapter_for_asciidoc(self) -> None:
        """Test that asciidoc-framework gets DocumentationTemplateAdapter."""
        adapter = get_adapter_for_template("asciidoc-framework")
        assert isinstance(adapter, DocumentationTemplateAdapter)

    def test_returns_presentation_adapter_for_slidev(self) -> None:
        """Test that slidev-presentation gets PresentationTemplateAdapter."""
        adapter = get_adapter_for_template("slidev-presentation")
        assert isinstance(adapter, PresentationTemplateAdapter)

    def test_returns_mobile_adapter_for_flutter(self) -> None:
        """Test that flutter-cpp-ffi gets MobileTemplateAdapter."""
        adapter = get_adapter_for_template("flutter-cpp-ffi")
        assert isinstance(adapter, MobileTemplateAdapter)

    def test_returns_python_adapter_for_unknown_template(self) -> None:
        """Test that unknown templates default to PythonTemplateAdapter."""
        adapter = get_adapter_for_template("unknown-template")
        assert isinstance(adapter, PythonTemplateAdapter)


class TestGetAdapterForCategory:
    """Tests for get_adapter_for_category function."""

    def test_returns_python_adapter_for_python_category(self) -> None:
        """Test that PYTHON category gets PythonTemplateAdapter."""
        adapter = get_adapter_for_category(TemplateCategory.PYTHON)
        assert isinstance(adapter, PythonTemplateAdapter)

    def test_returns_cpp_adapter_for_cpp_category(self) -> None:
        """Test that CPP category gets CppTemplateAdapter."""
        adapter = get_adapter_for_category(TemplateCategory.CPP)
        assert isinstance(adapter, CppTemplateAdapter)

    def test_returns_mixed_adapter_for_mixed_category(self) -> None:
        """Test that MIXED category gets MixedTemplateAdapter."""
        adapter = get_adapter_for_category(TemplateCategory.MIXED)
        assert isinstance(adapter, MixedTemplateAdapter)

    def test_returns_shell_adapter_for_shell_category(self) -> None:
        """Test that SHELL category gets ShellTemplateAdapter."""
        adapter = get_adapter_for_category(TemplateCategory.SHELL)
        assert isinstance(adapter, ShellTemplateAdapter)

    def test_returns_documentation_adapter_for_documentation_category(self) -> None:
        """Test that DOCUMENTATION category gets DocumentationTemplateAdapter."""
        adapter = get_adapter_for_category(TemplateCategory.DOCUMENTATION)
        assert isinstance(adapter, DocumentationTemplateAdapter)

    def test_returns_presentation_adapter_for_presentation_category(self) -> None:
        """Test that PRESENTATION category gets PresentationTemplateAdapter."""
        adapter = get_adapter_for_category(TemplateCategory.PRESENTATION)
        assert isinstance(adapter, PresentationTemplateAdapter)

    def test_returns_mobile_adapter_for_mobile_category(self) -> None:
        """Test that MOBILE category gets MobileTemplateAdapter."""
        adapter = get_adapter_for_category(TemplateCategory.MOBILE)
        assert isinstance(adapter, MobileTemplateAdapter)


class TestAdapterRegistry:
    """Tests for AdapterRegistry class."""

    def test_get_adapter_returns_correct_adapter(self) -> None:
        """Test that get_adapter returns the correct adapter type."""
        registry = AdapterRegistry()
        adapter = registry.get_adapter("simple-python-1")
        assert isinstance(adapter, PythonTemplateAdapter)

    def test_get_adapter_caches_instances(self) -> None:
        """Test that get_adapter caches adapter instances."""
        registry = AdapterRegistry()
        adapter1 = registry.get_adapter("simple-python-1")
        adapter2 = registry.get_adapter("simple-python-1")
        assert adapter1 is adapter2

    def test_get_adapter_different_templates_different_instances(self) -> None:
        """Test that different templates get different adapter instances."""
        registry = AdapterRegistry()
        python_adapter = registry.get_adapter("simple-python-1")
        cpp_adapter = registry.get_adapter("simple-cpp23")
        assert python_adapter is not cpp_adapter

    def test_adapt_subproject_calls_adapter(self, tmp_path: Path) -> None:
        """Test that adapt_subproject calls the adapter's adapt method."""
        registry = AdapterRegistry()

        # Create a mock subproject directory
        subproject_path = tmp_path / "lib-core"
        subproject_path.mkdir()

        # Create a mock pre-commit config
        pre_commit_path = subproject_path / ".pre-commit-config.yaml"
        pre_commit_path.write_text("repos: []\n")

        config = SubprojectConfig(
            name="lib-core",
            template="simple-python-1",
            path=Path("lib-core"),
        )

        # This should not raise
        registry.adapt_subproject(subproject_path, config, tmp_path)

        # Verify orphan mode was added
        content = pre_commit_path.read_text()
        assert "orphan" in content


class TestTemplateAdapterBase:
    """Tests for TemplateAdapter base class methods."""

    def test_adapt_pre_commit_config_adds_orphan(self, tmp_path: Path) -> None:
        """Test that adapt_pre_commit_config adds orphan: true."""
        adapter = PythonTemplateAdapter()

        # Create a pre-commit config
        pre_commit_path = tmp_path / ".pre-commit-config.yaml"
        pre_commit_path.write_text(
            """\
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.0.0
    hooks:
      - id: trailing-whitespace
"""
        )

        adapter.adapt_pre_commit_config(tmp_path)

        content = pre_commit_path.read_text()
        assert "orphan: true" in content

    def test_adapt_pre_commit_config_skips_if_no_file(self, tmp_path: Path) -> None:
        """Test that adapt_pre_commit_config does nothing if file doesn't exist."""
        adapter = PythonTemplateAdapter()

        # This should not raise
        adapter.adapt_pre_commit_config(tmp_path)

    def test_adapt_justfile_skips_if_no_file(self, tmp_path: Path) -> None:
        """Test that adapt_justfile does nothing if file doesn't exist."""
        adapter = PythonTemplateAdapter()

        # This should not raise
        adapter.adapt_justfile(tmp_path)

    def test_adapt_justfile_reads_and_writes(self, tmp_path: Path) -> None:
        """Test that adapt_justfile reads and can write justfile."""
        adapter = PythonTemplateAdapter()

        # Create a justfile
        justfile_path = tmp_path / "justfile"
        original_content = """\
set shell := ["bash", "-euo", "pipefail", "-c"]

test:
    echo "test"
"""
        justfile_path.write_text(original_content)

        adapter.adapt_justfile(tmp_path)

        # Content should be unchanged (default implementation doesn't modify)
        content = justfile_path.read_text()
        assert content == original_content


class TestPythonTemplateAdapter:
    """Tests for PythonTemplateAdapter class."""

    def test_adapt_adds_orphan_mode(self, tmp_path: Path) -> None:
        """Test that adapt adds orphan mode to pre-commit config."""
        adapter = PythonTemplateAdapter()

        # Create subproject structure
        subproject_path = tmp_path / "lib-core"
        subproject_path.mkdir()

        pre_commit_path = subproject_path / ".pre-commit-config.yaml"
        pre_commit_path.write_text("repos: []\n")

        config = SubprojectConfig(
            name="lib-core",
            template="simple-python-1",
            path=Path("lib-core"),
        )

        adapter.adapt(subproject_path, config, tmp_path)

        content = pre_commit_path.read_text()
        assert "orphan" in content

    def test_adapt_adds_path_dependencies(self, tmp_path: Path) -> None:
        """Test that adapt adds path dependencies to pyproject.toml."""
        adapter = PythonTemplateAdapter()

        # Create monorepo structure
        monorepo_path = tmp_path / "monorepo"
        monorepo_path.mkdir()

        # Create dependency subproject
        dep_path = monorepo_path / "lib-utils"
        dep_path.mkdir()

        # Create main subproject
        subproject_path = monorepo_path / "app-main"
        subproject_path.mkdir()

        # Create pyproject.toml
        pyproject_path = subproject_path / "pyproject.toml"
        pyproject_path.write_text(
            """\
[project]
name = "app-main"
version = "0.1.0"

[tool.poetry.dependencies]
python = "^3.12"
"""
        )

        config = SubprojectConfig(
            name="app-main",
            template="simple-python-1",
            path=Path("app-main"),
            dependencies=["lib-utils"],
        )

        adapter.adapt(subproject_path, config, monorepo_path)

        content = pyproject_path.read_text()
        assert "lib_utils" in content
        assert "path" in content

    def test_adapt_skips_missing_dependencies(self, tmp_path: Path) -> None:
        """Test that adapt skips dependencies that don't exist."""
        adapter = PythonTemplateAdapter()

        # Create subproject without dependency
        subproject_path = tmp_path / "app-main"
        subproject_path.mkdir()

        pyproject_path = subproject_path / "pyproject.toml"
        pyproject_path.write_text(
            """\
[project]
name = "app-main"
version = "0.1.0"
"""
        )

        config = SubprojectConfig(
            name="app-main",
            template="simple-python-1",
            path=Path("app-main"),
            dependencies=["nonexistent-lib"],
        )

        # This should not raise
        adapter.adapt(subproject_path, config, tmp_path)


class TestCppTemplateAdapter:
    """Tests for CppTemplateAdapter class."""

    def test_adapt_adds_orphan_mode(self, tmp_path: Path) -> None:
        """Test that adapt adds orphan mode to pre-commit config."""
        adapter = CppTemplateAdapter()

        subproject_path = tmp_path / "lib-cpp"
        subproject_path.mkdir()

        pre_commit_path = subproject_path / ".pre-commit-config.yaml"
        pre_commit_path.write_text("repos: []\n")

        config = SubprojectConfig(
            name="lib-cpp",
            template="simple-cpp23",
            path=Path("lib-cpp"),
        )

        adapter.adapt(subproject_path, config, tmp_path)

        content = pre_commit_path.read_text()
        assert "orphan" in content


class TestMixedTemplateAdapter:
    """Tests for MixedTemplateAdapter class."""

    def test_adapt_adds_orphan_mode(self, tmp_path: Path) -> None:
        """Test that adapt adds orphan mode to pre-commit config."""
        adapter = MixedTemplateAdapter()

        subproject_path = tmp_path / "lib-bindings"
        subproject_path.mkdir()

        pre_commit_path = subproject_path / ".pre-commit-config.yaml"
        pre_commit_path.write_text("repos: []\n")

        config = SubprojectConfig(
            name="lib-bindings",
            template="nanobind-cpp23-poetry",
            path=Path("lib-bindings"),
        )

        adapter.adapt(subproject_path, config, tmp_path)

        content = pre_commit_path.read_text()
        assert "orphan" in content


class TestShellTemplateAdapter:
    """Tests for ShellTemplateAdapter class."""

    def test_adapt_adds_orphan_mode(self, tmp_path: Path) -> None:
        """Test that adapt adds orphan mode to pre-commit config."""
        adapter = ShellTemplateAdapter()

        subproject_path = tmp_path / "scripts"
        subproject_path.mkdir()

        pre_commit_path = subproject_path / ".pre-commit-config.yaml"
        pre_commit_path.write_text("repos: []\n")

        config = SubprojectConfig(
            name="scripts",
            template="bash",
            path=Path("scripts"),
        )

        adapter.adapt(subproject_path, config, tmp_path)

        content = pre_commit_path.read_text()
        assert "orphan" in content


class TestDocumentationTemplateAdapter:
    """Tests for DocumentationTemplateAdapter class."""

    def test_adapt_adds_orphan_mode(self, tmp_path: Path) -> None:
        """Test that adapt adds orphan mode to pre-commit config."""
        adapter = DocumentationTemplateAdapter()

        subproject_path = tmp_path / "docs"
        subproject_path.mkdir()

        pre_commit_path = subproject_path / ".pre-commit-config.yaml"
        pre_commit_path.write_text("repos: []\n")

        config = SubprojectConfig(
            name="docs",
            template="asciidoc-framework",
            path=Path("docs"),
        )

        adapter.adapt(subproject_path, config, tmp_path)

        content = pre_commit_path.read_text()
        assert "orphan" in content


class TestPresentationTemplateAdapter:
    """Tests for PresentationTemplateAdapter class."""

    def test_adapt_adds_orphan_mode(self, tmp_path: Path) -> None:
        """Test that adapt adds orphan mode to pre-commit config."""
        adapter = PresentationTemplateAdapter()

        subproject_path = tmp_path / "slides"
        subproject_path.mkdir()

        pre_commit_path = subproject_path / ".pre-commit-config.yaml"
        pre_commit_path.write_text("repos: []\n")

        config = SubprojectConfig(
            name="slides",
            template="slidev-presentation",
            path=Path("slides"),
        )

        adapter.adapt(subproject_path, config, tmp_path)

        content = pre_commit_path.read_text()
        assert "orphan" in content


class TestMobileTemplateAdapter:
    """Tests for MobileTemplateAdapter class."""

    def test_adapt_adds_orphan_mode(self, tmp_path: Path) -> None:
        """Test that adapt adds orphan mode to pre-commit config."""
        adapter = MobileTemplateAdapter()

        subproject_path = tmp_path / "mobile-app"
        subproject_path.mkdir()

        pre_commit_path = subproject_path / ".pre-commit-config.yaml"
        pre_commit_path.write_text("repos: []\n")

        config = SubprojectConfig(
            name="mobile-app",
            template="flutter-cpp-ffi",
            path=Path("mobile-app"),
        )

        adapter.adapt(subproject_path, config, tmp_path)

        content = pre_commit_path.read_text()
        assert "orphan" in content


class TestAdapterIntegrationWithRealTemplates:
    """Integration tests with real templates from the repository."""

    def test_adapt_generated_python_project(
        self, real_templates_dir: Path | None, tmp_path: Path
    ) -> None:
        """Test adapting a generated simple-python-1 project."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        from monorepo_builder.templates import TemplateDiscovery, TemplateGenerator

        discovery = TemplateDiscovery(real_templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        # Generate a project
        monorepo_path = tmp_path / "monorepo"
        monorepo_path.mkdir()

        result = generator.generate(
            template="simple-python-1",
            output_dir=monorepo_path,
            extra_context={
                "_project_slug": "lib-core",
                "project_description": "Core library",
                "author_name": "Test Author",
                "author_email": "test@example.com",
            },
        )

        assert result.success
        assert result.output_path is not None

        # Adapt the generated project
        config = SubprojectConfig(
            name="lib-core",
            template="simple-python-1",
            path=Path("lib-core"),
        )

        adapter = PythonTemplateAdapter()
        adapter.adapt(result.output_path, config, monorepo_path)

        # Verify orphan mode was added
        pre_commit_path = result.output_path / ".pre-commit-config.yaml"
        if pre_commit_path.exists():
            content = pre_commit_path.read_text()
            assert "orphan" in content

    def test_adapt_generated_bash_project(
        self, real_templates_dir: Path | None, tmp_path: Path
    ) -> None:
        """Test adapting a generated bash project."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        from monorepo_builder.templates import TemplateDiscovery, TemplateGenerator

        discovery = TemplateDiscovery(real_templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        # Generate a project
        monorepo_path = tmp_path / "monorepo"
        monorepo_path.mkdir()

        result = generator.generate(
            template="bash",
            output_dir=monorepo_path,
            extra_context={
                "project_name": "scripts",
                "project_description": "Utility scripts",
                "author_name": "Test Author",
                "author_email": "test@example.com",
            },
        )

        assert result.success
        assert result.output_path is not None

        # Adapt the generated project
        config = SubprojectConfig(
            name="scripts",
            template="bash",
            path=Path("scripts"),
        )

        adapter = ShellTemplateAdapter()
        adapter.adapt(result.output_path, config, monorepo_path)

        # Verify orphan mode was added
        pre_commit_path = result.output_path / ".pre-commit-config.yaml"
        if pre_commit_path.exists():
            content = pre_commit_path.read_text()
            assert "orphan" in content

    def test_full_workflow_with_dependencies(
        self, real_templates_dir: Path | None, tmp_path: Path
    ) -> None:
        """Test full workflow: generate two projects with dependencies."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        from monorepo_builder.templates import TemplateDiscovery, TemplateGenerator

        discovery = TemplateDiscovery(real_templates_dir)
        generator = TemplateGenerator(discovery=discovery)
        registry = AdapterRegistry()

        # Create monorepo
        monorepo_path = tmp_path / "monorepo"
        monorepo_path.mkdir()

        # Generate lib-core
        lib_result = generator.generate(
            template="simple-python-1",
            output_dir=monorepo_path,
            extra_context={
                "_project_slug": "lib-core",
                "project_description": "Core library",
                "author_name": "Test Author",
                "author_email": "test@example.com",
            },
        )
        assert lib_result.success
        assert lib_result.output_path is not None

        lib_config = SubprojectConfig(
            name="lib-core",
            template="simple-python-1",
            path=Path("lib-core"),
        )
        registry.adapt_subproject(lib_result.output_path, lib_config, monorepo_path)

        # Generate app-main that depends on lib-core
        app_result = generator.generate(
            template="simple-python-1",
            output_dir=monorepo_path,
            extra_context={
                "_project_slug": "app-main",
                "project_description": "Main application",
                "author_name": "Test Author",
                "author_email": "test@example.com",
            },
        )
        assert app_result.success
        assert app_result.output_path is not None

        app_config = SubprojectConfig(
            name="app-main",
            template="simple-python-1",
            path=Path("app-main"),
            dependencies=["lib-core"],
        )
        registry.adapt_subproject(app_result.output_path, app_config, monorepo_path)

        # Verify both projects have orphan mode
        for project_path in [lib_result.output_path, app_result.output_path]:
            pre_commit_path = project_path / ".pre-commit-config.yaml"
            if pre_commit_path.exists():
                content = pre_commit_path.read_text()
                assert "orphan" in content

        # Verify app-main has path dependency
        app_pyproject = app_result.output_path / "pyproject.toml"
        if app_pyproject.exists():
            content = app_pyproject.read_text()
            assert "lib_core" in content
            assert "path" in content
