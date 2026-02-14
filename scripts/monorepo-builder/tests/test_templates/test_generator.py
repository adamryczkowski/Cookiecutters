"""Tests for template generation functionality."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from monorepo_builder.core.exceptions import TemplateNotFoundError
from monorepo_builder.core.models import SubprojectConfig
from monorepo_builder.templates import (
    GenerationResult,
    TemplateDiscovery,
    TemplateGenerator,
)
from monorepo_builder.templates.generator import (
    COOKIECUTTER_REPO_ROOT_ENV_VAR,
    MONOREPO_BUILDER_ENV_VAR,
    monorepo_context,
)


class TestGenerationResult:
    """Tests for GenerationResult dataclass."""

    def test_successful_result(self) -> None:
        """Test creating a successful generation result."""
        result = GenerationResult(
            success=True,
            output_path=Path("/tmp/my-project"),
            template_name="simple-python-1",
            context={"project_name": "my-project"},
        )
        assert result.success is True
        assert result.output_path == Path("/tmp/my-project")
        assert result.template_name == "simple-python-1"
        assert result.context == {"project_name": "my-project"}
        assert result.error is None

    def test_failed_result(self) -> None:
        """Test creating a failed generation result."""
        result = GenerationResult(
            success=False,
            output_path=None,
            template_name="simple-python-1",
            error="Output directory already exists",
        )
        assert result.success is False
        assert result.output_path is None
        assert result.error == "Output directory already exists"

    def test_default_context_is_empty_dict(self) -> None:
        """Test that context defaults to empty dict."""
        result = GenerationResult(
            success=True,
            output_path=Path("/tmp/test"),
            template_name="test",
        )
        assert result.context == {}


class TestTemplateGenerator:
    """Tests for TemplateGenerator class."""

    def test_init_with_default_discovery(self, temp_templates_dir: Path) -> None:
        """Test initialization with default discovery."""
        # This will try to find templates directory automatically
        # In test context, it may fail, so we provide explicit discovery
        discovery = TemplateDiscovery(temp_templates_dir)
        generator = TemplateGenerator(discovery=discovery)
        assert generator.discovery is discovery

    def test_init_creates_discovery_if_not_provided(self) -> None:
        """Test that discovery is created if not provided."""
        # This test may fail if templates directory cannot be found
        # We just verify the attribute exists
        try:
            generator = TemplateGenerator()
            assert generator.discovery is not None
        except FileNotFoundError:
            pytest.skip("Templates directory not found in test environment")

    def test_resolve_template_with_template_info(self, mock_python_template: Path) -> None:
        """Test resolving a TemplateInfo object returns it unchanged."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        template_info = discovery.get_template_info("mock-python")
        assert template_info is not None

        resolved = generator._resolve_template(template_info)
        assert resolved is template_info

    def test_resolve_template_with_string(self, mock_python_template: Path) -> None:
        """Test resolving a template name string."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        resolved = generator._resolve_template("mock-python")
        assert resolved.name == "mock-python"

    def test_resolve_template_not_found(self, temp_templates_dir: Path) -> None:
        """Test that resolving unknown template raises error."""
        discovery = TemplateDiscovery(temp_templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        with pytest.raises(TemplateNotFoundError) as exc_info:
            generator._resolve_template("nonexistent")

        assert "nonexistent" in str(exc_info.value)

    def test_get_template_variables(self, mock_python_template: Path) -> None:
        """Test getting template variables."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        variables = generator.get_template_variables("mock-python")
        assert "project_name" in variables
        assert variables["project_name"] == "my-project"

    def test_get_required_variables(self, mock_python_template: Path) -> None:
        """Test getting required variables (non-computed, non-private)."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        required = generator.get_required_variables("mock-python")

        # project_name is required (not computed, not private)
        assert "project_name" in required

        # project_slug is computed (references cookiecutter.project_name)
        assert "project_slug" not in required

        # _python_version is private
        assert "_python_version" not in required

    def test_prepare_context_with_extra_context(self, mock_python_template: Path) -> None:
        """Test that extra context is included."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        template_info = discovery.get_template_info("mock-python")
        assert template_info is not None

        extra = {"project_name": "custom-name", "author_name": "Test Author"}
        context = generator._prepare_context(template_info, extra)

        assert context["project_name"] == "custom-name"
        assert context["author_name"] == "Test Author"

    def test_prepare_context_without_extra_context(self, mock_python_template: Path) -> None:
        """Test context preparation without extra context."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        template_info = discovery.get_template_info("mock-python")
        assert template_info is not None

        context = generator._prepare_context(template_info, None)
        assert context == {}


class TestTemplateGeneratorGenerate:
    """Tests for TemplateGenerator.generate method."""

    def test_generate_creates_project(self, mock_python_template: Path, tmp_path: Path) -> None:
        """Test that generate creates a project directory."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        output_dir = tmp_path / "output"
        result = generator.generate(
            template="mock-python",
            output_dir=output_dir,
            extra_context={"project_name": "test-project"},
        )

        assert result.success is True
        assert result.output_path is not None
        assert result.output_path.exists()
        assert result.template_name == "mock-python"

    def test_generate_with_template_info(self, mock_python_template: Path, tmp_path: Path) -> None:
        """Test generate with TemplateInfo object."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        template_info = discovery.get_template_info("mock-python")
        assert template_info is not None

        output_dir = tmp_path / "output"
        result = generator.generate(
            template=template_info,
            output_dir=output_dir,
            extra_context={"project_name": "test-project"},
        )

        assert result.success is True
        assert result.output_path is not None

    def test_generate_fails_if_output_exists_without_overwrite(
        self, mock_python_template: Path, tmp_path: Path
    ) -> None:
        """Test that generate fails if output exists and overwrite=False."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        output_dir = tmp_path / "output"

        # First generation should succeed
        result1 = generator.generate(
            template="mock-python",
            output_dir=output_dir,
            extra_context={"project_name": "test-project"},
        )
        assert result1.success is True

        # Second generation without overwrite should fail
        result2 = generator.generate(
            template="mock-python",
            output_dir=output_dir,
            extra_context={"project_name": "test-project"},
            overwrite=False,
        )
        assert result2.success is False
        assert result2.error is not None
        assert "already exists" in result2.error

    def test_generate_succeeds_with_overwrite(
        self, mock_python_template: Path, tmp_path: Path
    ) -> None:
        """Test that generate succeeds with overwrite=True."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        output_dir = tmp_path / "output"

        # First generation
        result1 = generator.generate(
            template="mock-python",
            output_dir=output_dir,
            extra_context={"project_name": "test-project"},
        )
        assert result1.success is True

        # Second generation with overwrite should succeed
        result2 = generator.generate(
            template="mock-python",
            output_dir=output_dir,
            extra_context={"project_name": "test-project"},
            overwrite=True,
        )
        assert result2.success is True

    def test_generate_creates_output_dir_if_not_exists(
        self, mock_python_template: Path, tmp_path: Path
    ) -> None:
        """Test that generate creates output directory if it doesn't exist."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        output_dir = tmp_path / "nested" / "output" / "dir"
        assert not output_dir.exists()

        result = generator.generate(
            template="mock-python",
            output_dir=output_dir,
            extra_context={"project_name": "test-project"},
        )

        assert result.success is True
        assert output_dir.exists()

    def test_generate_raises_for_unknown_template(
        self, temp_templates_dir: Path, tmp_path: Path
    ) -> None:
        """Test that generate raises TemplateNotFoundError for unknown template."""
        discovery = TemplateDiscovery(temp_templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        with pytest.raises(TemplateNotFoundError):
            generator.generate(
                template="nonexistent",
                output_dir=tmp_path,
            )


class TestTemplateGeneratorSubproject:
    """Tests for TemplateGenerator.generate_subproject method."""

    def test_generate_subproject(self, mock_python_template: Path, tmp_path: Path) -> None:
        """Test generating a subproject."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        config = SubprojectConfig(
            name="lib-core",
            template="mock-python",
            path=Path("lib-core"),
            template_context={"project_description": "Core library"},
        )

        monorepo_path = tmp_path / "my-monorepo"
        monorepo_path.mkdir()

        result = generator.generate_subproject(
            config=config,
            monorepo_path=monorepo_path,
        )

        assert result.success is True
        assert result.output_path is not None
        assert result.template_name == "mock-python"

    def test_generate_subproject_uses_template_context(
        self, mock_python_template: Path, tmp_path: Path
    ) -> None:
        """Test that template_context from config is used."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        config = SubprojectConfig(
            name="my-lib",
            template="mock-python",
            path=Path("my-lib"),
            template_context={
                "project_name": "my-custom-lib",
                "author_name": "Custom Author",
            },
        )

        monorepo_path = tmp_path / "my-monorepo"
        monorepo_path.mkdir()

        result = generator.generate_subproject(
            config=config,
            monorepo_path=monorepo_path,
        )

        assert result.success is True
        # Context should include our custom values
        assert result.context.get("project_name") == "my-custom-lib"
        assert result.context.get("author_name") == "Custom Author"

    def test_build_subproject_context_sets_slug(self, mock_python_template: Path) -> None:
        """Test that _build_subproject_context sets the project slug."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        template_info = discovery.get_template_info("mock-python")
        assert template_info is not None

        config = SubprojectConfig(
            name="lib-core",
            template="mock-python",
            path=Path("lib-core"),
        )

        context = generator._build_subproject_context(config, template_info)

        # Should set a slug variable to match the path name
        # The mock-python template uses project_slug as the slug variable
        slug_set = (
            "project_name" in context or "_project_slug" in context or "project_slug" in context
        )
        assert slug_set, f"Expected a slug variable to be set, got: {context}"
        # Verify the value matches the path name
        slug_value = (
            context.get("project_slug")
            or context.get("_project_slug")
            or context.get("project_name")
        )
        assert slug_value == "lib-core"


class TestTemplateGeneratorWithRealTemplates:
    """Integration tests with real templates from the repository."""

    def test_generate_simple_python(self, real_templates_dir: Path | None, tmp_path: Path) -> None:
        """Test generating a project from simple-python-1 template."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        discovery = TemplateDiscovery(real_templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        output_dir = tmp_path / "output"
        result = generator.generate(
            template="simple-python-1",
            output_dir=output_dir,
            extra_context={
                "_project_slug": "my-test-project",
                "project_description": "A test project",
                "author_name": "Test Author",
                "author_email": "test@example.com",
            },
        )

        assert result.success is True
        assert result.output_path is not None
        assert result.output_path.exists()

        # Check expected files exist
        assert (result.output_path / "pyproject.toml").exists()
        assert (result.output_path / "justfile").exists()

    def test_generate_bash_template(self, real_templates_dir: Path | None, tmp_path: Path) -> None:
        """Test generating a project from bash template."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        discovery = TemplateDiscovery(real_templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        output_dir = tmp_path / "output"
        result = generator.generate(
            template="bash",
            output_dir=output_dir,
            extra_context={
                "project_name": "my-bash-script",
                "project_description": "A test bash project",
                "author_name": "Test Author",
                "author_email": "test@example.com",
            },
        )

        assert result.success is True
        assert result.output_path is not None
        assert result.output_path.exists()

        # Check expected files exist
        assert (result.output_path / "justfile").exists()

    def test_generate_asciidoc_template(
        self, real_templates_dir: Path | None, tmp_path: Path
    ) -> None:
        """Test generating a project from asciidoc-framework template."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        discovery = TemplateDiscovery(real_templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        output_dir = tmp_path / "output"
        result = generator.generate(
            template="asciidoc-framework",
            output_dir=output_dir,
            extra_context={
                "project_name": "my-docs",
                "project_description": "Test documentation",
                "author_name": "Test Author",
            },
        )

        assert result.success is True
        assert result.output_path is not None
        assert result.output_path.exists()

    def test_get_required_variables_for_real_templates(
        self, real_templates_dir: Path | None
    ) -> None:
        """Test getting required variables for real templates."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        discovery = TemplateDiscovery(real_templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        # Test simple-python-1
        python_vars = generator.get_required_variables("simple-python-1")
        assert "project_description" in python_vars
        assert "author_name" in python_vars

        # Test bash
        bash_vars = generator.get_required_variables("bash")
        assert "project_name" in bash_vars
        assert "project_description" in bash_vars

    def test_subproject_generation_with_real_template(
        self, real_templates_dir: Path | None, tmp_path: Path
    ) -> None:
        """Test generating a subproject with a real template."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        discovery = TemplateDiscovery(real_templates_dir)
        generator = TemplateGenerator(discovery=discovery)

        config = SubprojectConfig(
            name="lib-core",
            template="simple-python-1",
            path=Path("lib-core"),
            template_context={
                "_project_slug": "lib-core",
                "project_description": "Core library for monorepo",
                "author_name": "Test Author",
                "author_email": "test@example.com",
            },
        )

        monorepo_path = tmp_path / "my-monorepo"
        monorepo_path.mkdir()

        result = generator.generate_subproject(
            config=config,
            monorepo_path=monorepo_path,
        )

        assert result.success is True
        assert result.output_path is not None
        assert result.output_path.exists()
        assert (result.output_path / "pyproject.toml").exists()


class TestMonorepoContext:
    """Tests for monorepo_context context manager."""

    def test_sets_monorepo_builder_env_var(self) -> None:
        """Test that MONOREPO_BUILDER is set to '1' inside context."""
        # Ensure clean state
        os.environ.pop(MONOREPO_BUILDER_ENV_VAR, None)

        with monorepo_context():
            assert os.environ.get(MONOREPO_BUILDER_ENV_VAR) == "1"

        # Should be cleaned up after context
        assert os.environ.get(MONOREPO_BUILDER_ENV_VAR) is None

    def test_sets_cookiecutter_repo_root_when_provided(self, tmp_path: Path) -> None:
        """Test that COOKIECUTTER_REPO_ROOT is set when repo_root is provided."""
        # Ensure clean state
        os.environ.pop(COOKIECUTTER_REPO_ROOT_ENV_VAR, None)

        with monorepo_context(repo_root=tmp_path):
            assert os.environ.get(COOKIECUTTER_REPO_ROOT_ENV_VAR) == str(tmp_path)

        # Should be cleaned up after context
        assert os.environ.get(COOKIECUTTER_REPO_ROOT_ENV_VAR) is None

    def test_does_not_set_repo_root_when_not_provided(self) -> None:
        """Test that COOKIECUTTER_REPO_ROOT is not set when repo_root is None."""
        # Ensure clean state
        os.environ.pop(COOKIECUTTER_REPO_ROOT_ENV_VAR, None)

        with monorepo_context():
            assert os.environ.get(COOKIECUTTER_REPO_ROOT_ENV_VAR) is None

    def test_restores_previous_values(self, tmp_path: Path) -> None:
        """Test that previous environment values are restored after context."""
        # Set up previous values
        os.environ[MONOREPO_BUILDER_ENV_VAR] = "previous"
        os.environ[COOKIECUTTER_REPO_ROOT_ENV_VAR] = "/previous/path"

        try:
            with monorepo_context(repo_root=tmp_path):
                assert os.environ.get(MONOREPO_BUILDER_ENV_VAR) == "1"
                assert os.environ.get(COOKIECUTTER_REPO_ROOT_ENV_VAR) == str(tmp_path)

            # Previous values should be restored
            assert os.environ.get(MONOREPO_BUILDER_ENV_VAR) == "previous"
            assert os.environ.get(COOKIECUTTER_REPO_ROOT_ENV_VAR) == "/previous/path"
        finally:
            # Clean up
            os.environ.pop(MONOREPO_BUILDER_ENV_VAR, None)
            os.environ.pop(COOKIECUTTER_REPO_ROOT_ENV_VAR, None)

    def test_handles_exception_and_restores_env(self, tmp_path: Path) -> None:
        """Test that environment is restored even when exception occurs."""
        os.environ.pop(MONOREPO_BUILDER_ENV_VAR, None)
        os.environ.pop(COOKIECUTTER_REPO_ROOT_ENV_VAR, None)

        with pytest.raises(ValueError):
            with monorepo_context(repo_root=tmp_path):
                assert os.environ.get(MONOREPO_BUILDER_ENV_VAR) == "1"
                raise ValueError("Test exception")

        # Should still be cleaned up
        assert os.environ.get(MONOREPO_BUILDER_ENV_VAR) is None
        assert os.environ.get(COOKIECUTTER_REPO_ROOT_ENV_VAR) is None
