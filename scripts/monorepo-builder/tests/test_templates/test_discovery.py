"""Tests for template discovery functionality."""

from __future__ import annotations

from pathlib import Path
from typing import get_args

import pytest

from monorepo_builder.templates import (
    TemplateCategory,
    TemplateDiscovery,
    TemplateInfo,
    TemplateMetadata,
)
from monorepo_builder.templates.discovery import DependencyFormat


class TestTemplateInfo:
    """Tests for TemplateInfo dataclass."""

    def test_display_name_converts_hyphens(self) -> None:
        """Test that display_name converts hyphens to spaces and title cases."""
        info = TemplateInfo(
            name="simple-python-1",
            path=Path("/tmp/simple-python-1"),
            description="Test",
            category=TemplateCategory.PYTHON,
        )
        assert info.display_name == "Simple Python 1"

    def test_display_name_converts_underscores(self) -> None:
        """Test that display_name converts underscores to spaces."""
        info = TemplateInfo(
            name="my_template_name",
            path=Path("/tmp/my_template_name"),
            description="Test",
            category=TemplateCategory.PYTHON,
        )
        assert info.display_name == "My Template Name"

    def test_has_python_for_python_category(self) -> None:
        """Test has_python returns True for Python category."""
        info = TemplateInfo(
            name="test",
            path=Path("/tmp/test"),
            description="Test",
            category=TemplateCategory.PYTHON,
        )
        assert info.has_python is True
        assert info.has_cpp is False

    def test_has_python_for_mixed_category(self) -> None:
        """Test has_python returns True for Mixed category."""
        info = TemplateInfo(
            name="test",
            path=Path("/tmp/test"),
            description="Test",
            category=TemplateCategory.MIXED,
        )
        assert info.has_python is True
        assert info.has_cpp is True

    def test_has_cpp_for_cpp_category(self) -> None:
        """Test has_cpp returns True for C++ category."""
        info = TemplateInfo(
            name="test",
            path=Path("/tmp/test"),
            description="Test",
            category=TemplateCategory.CPP,
        )
        assert info.has_python is False
        assert info.has_cpp is True

    def test_excluded_default_is_false(self) -> None:
        """Test that excluded defaults to False."""
        info = TemplateInfo(
            name="test",
            path=Path("/tmp/test"),
            description="Test",
            category=TemplateCategory.PYTHON,
        )
        assert info.excluded is False
        assert info.exclusion_reason is None


class TestTemplateDiscovery:
    """Tests for TemplateDiscovery class."""

    def test_discover_empty_directory(self, temp_templates_dir: Path) -> None:
        """Test discovery with empty templates directory."""
        discovery = TemplateDiscovery(temp_templates_dir)
        templates = discovery.discover_templates()
        assert templates == []

    def test_discover_single_template(self, mock_python_template: Path) -> None:
        """Test discovery with a single template."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)
        templates = discovery.discover_templates()

        assert len(templates) == 1
        assert templates[0].name == "mock-python"
        assert templates[0].description == "A mock Python project for testing"

    def test_discover_multiple_templates(self, populated_templates_dir: Path) -> None:
        """Test discovery with multiple templates."""
        discovery = TemplateDiscovery(populated_templates_dir)
        templates = discovery.discover_templates()

        assert len(templates) == 3
        names = {t.name for t in templates}
        assert names == {"mock-python", "mock-cpp", "mock-mixed"}

    def test_templates_sorted_alphabetically(
        self, populated_templates_dir: Path
    ) -> None:
        """Test that discovered templates are sorted alphabetically."""
        discovery = TemplateDiscovery(populated_templates_dir)
        templates = discovery.discover_templates()

        names = [t.name for t in templates]
        assert names == sorted(names)

    def test_get_template_info_existing(self, mock_python_template: Path) -> None:
        """Test getting info for an existing template."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)

        info = discovery.get_template_info("mock-python")
        assert info is not None
        assert info.name == "mock-python"
        assert info.description == "A mock Python project for testing"

    def test_get_template_info_nonexistent(self, temp_templates_dir: Path) -> None:
        """Test getting info for a non-existent template."""
        discovery = TemplateDiscovery(temp_templates_dir)

        info = discovery.get_template_info("nonexistent")
        assert info is None

    def test_infer_python_category(self, mock_python_template: Path) -> None:
        """Test that Python category is inferred from _python_version."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)

        info = discovery.get_template_info("mock-python")
        assert info is not None
        assert info.category == TemplateCategory.PYTHON

    def test_infer_cpp_category(self, mock_cpp_template: Path) -> None:
        """Test that C++ category is inferred from _gcc_version."""
        templates_dir = mock_cpp_template.parent
        discovery = TemplateDiscovery(templates_dir)

        info = discovery.get_template_info("mock-cpp")
        assert info is not None
        assert info.category == TemplateCategory.CPP

    def test_infer_mixed_category(self, mock_mixed_template: Path) -> None:
        """Test that Mixed category is inferred from both Python and C++ indicators."""
        templates_dir = mock_mixed_template.parent
        discovery = TemplateDiscovery(templates_dir)

        info = discovery.get_template_info("mock-mixed")
        assert info is not None
        assert info.category == TemplateCategory.MIXED

    def test_skip_non_directories(self, temp_templates_dir: Path) -> None:
        """Test that non-directory entries are skipped."""
        # Create a file in templates directory
        (temp_templates_dir / "not-a-template.txt").write_text("test")

        discovery = TemplateDiscovery(temp_templates_dir)
        templates = discovery.discover_templates()
        assert templates == []

    def test_skip_directories_without_cookiecutter_json(
        self, temp_templates_dir: Path
    ) -> None:
        """Test that directories without cookiecutter.json are skipped."""
        # Create a directory without cookiecutter.json
        (temp_templates_dir / "incomplete-template").mkdir()

        discovery = TemplateDiscovery(temp_templates_dir)
        templates = discovery.discover_templates()
        assert templates == []

    def test_skip_invalid_json(self, temp_templates_dir: Path) -> None:
        """Test that templates with invalid JSON are skipped."""
        template_dir = temp_templates_dir / "invalid-json"
        template_dir.mkdir()
        (template_dir / "cookiecutter.json").write_text("not valid json {")

        discovery = TemplateDiscovery(temp_templates_dir)
        templates = discovery.discover_templates()
        assert templates == []

    def test_get_templates_by_category(self, populated_templates_dir: Path) -> None:
        """Test filtering templates by category."""
        discovery = TemplateDiscovery(populated_templates_dir)

        python_templates = discovery.get_templates_by_category(TemplateCategory.PYTHON)
        assert len(python_templates) == 1
        assert python_templates[0].name == "mock-python"

        cpp_templates = discovery.get_templates_by_category(TemplateCategory.CPP)
        assert len(cpp_templates) == 1
        assert cpp_templates[0].name == "mock-cpp"

    def test_get_available_categories(self, populated_templates_dir: Path) -> None:
        """Test getting list of available categories."""
        discovery = TemplateDiscovery(populated_templates_dir)
        categories = discovery.get_available_categories()

        assert TemplateCategory.PYTHON in categories
        assert TemplateCategory.CPP in categories
        assert TemplateCategory.MIXED in categories

    def test_variables_are_extracted(self, mock_python_template: Path) -> None:
        """Test that cookiecutter variables are extracted."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)

        info = discovery.get_template_info("mock-python")
        assert info is not None
        assert "project_name" in info.variables
        assert info.variables["project_name"] == "my-project"
        assert "_python_version" in info.variables

    def test_path_is_absolute(self, mock_python_template: Path) -> None:
        """Test that template path is absolute."""
        templates_dir = mock_python_template.parent
        discovery = TemplateDiscovery(templates_dir)

        info = discovery.get_template_info("mock-python")
        assert info is not None
        assert info.path.is_absolute()


class TestTemplateDiscoveryWithRealTemplates:
    """Tests that run against real templates if available."""

    def test_discover_real_templates(self, real_templates_dir: Path | None) -> None:
        """Test discovery with real templates from the repository."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        discovery = TemplateDiscovery(real_templates_dir)
        templates = discovery.discover_templates()

        # Should find at least the 8 expected templates (excluding complex-python-1)
        assert len(templates) >= 8

        # Check that expected templates are present
        names = {t.name for t in templates}
        expected = {
            "simple-python-1",
            "mcp-server-python",
            "simple-cpp23",
            "nanobind-cpp23-poetry",
            "bash",
            "asciidoc-framework",
            "slidev-presentation",
            "flutter-cpp-ffi",
        }
        assert expected.issubset(names)

    def test_complex_python_1_is_excluded(
        self, real_templates_dir: Path | None
    ) -> None:
        """Test that complex-python-1 is excluded by default."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        discovery = TemplateDiscovery(real_templates_dir)

        # Without include_excluded, complex-python-1 should not appear
        templates = discovery.discover_templates(include_excluded=False)
        names = {t.name for t in templates}
        assert "complex-python-1" not in names

        # With include_excluded, it should appear
        templates_with_excluded = discovery.discover_templates(include_excluded=True)
        names_with_excluded = {t.name for t in templates_with_excluded}
        assert "complex-python-1" in names_with_excluded

        # Check exclusion reason
        info = discovery.get_template_info("complex-python-1")
        assert info is not None
        assert info.excluded is True
        assert info.exclusion_reason is not None

    def test_template_categories_are_correct(
        self, real_templates_dir: Path | None
    ) -> None:
        """Test that template categories are correctly assigned."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        discovery = TemplateDiscovery(real_templates_dir)

        # Check specific template categories
        python_info = discovery.get_template_info("simple-python-1")
        assert python_info is not None
        assert python_info.category == TemplateCategory.PYTHON

        cpp_info = discovery.get_template_info("simple-cpp23")
        assert cpp_info is not None
        assert cpp_info.category == TemplateCategory.CPP

        mixed_info = discovery.get_template_info("nanobind-cpp23-poetry")
        assert mixed_info is not None
        assert mixed_info.category == TemplateCategory.MIXED

        bash_info = discovery.get_template_info("bash")
        assert bash_info is not None
        assert bash_info.category == TemplateCategory.SHELL

        docs_info = discovery.get_template_info("asciidoc-framework")
        assert docs_info is not None
        assert docs_info.category == TemplateCategory.DOCUMENTATION


class TestTemplateCategory:
    """Tests for TemplateCategory enum."""

    def test_category_values(self) -> None:
        """Test that category values are as expected."""
        assert TemplateCategory.PYTHON.value == "python"
        assert TemplateCategory.CPP.value == "cpp"
        assert TemplateCategory.MIXED.value == "mixed"
        assert TemplateCategory.DOCUMENTATION.value == "documentation"
        assert TemplateCategory.PRESENTATION.value == "presentation"
        assert TemplateCategory.SHELL.value == "shell"
        assert TemplateCategory.MOBILE.value == "mobile"

    def test_category_from_string(self) -> None:
        """Test creating category from string value."""
        assert TemplateCategory("python") == TemplateCategory.PYTHON
        assert TemplateCategory("cpp") == TemplateCategory.CPP

    def test_invalid_category_raises(self) -> None:
        """Test that invalid category string raises ValueError."""
        with pytest.raises(ValueError):
            TemplateCategory("invalid")


class TestTemplateMetadata:
    """Tests for TemplateMetadata dataclass."""

    def test_default_values(self) -> None:
        """Test that TemplateMetadata has correct default values."""
        metadata = TemplateMetadata()
        assert metadata.is_monorepo_template is False
        assert metadata.dependency_format == "none"

    def test_custom_values(self) -> None:
        """Test creating TemplateMetadata with custom values."""
        metadata = TemplateMetadata(
            is_monorepo_template=True,
            dependency_format="poetry",
        )
        assert metadata.is_monorepo_template is True
        assert metadata.dependency_format == "poetry"

    def test_valid_dependency_formats(self) -> None:
        """Test all valid dependency formats."""
        # Use get_args to get the literal values from DependencyFormat type
        valid_formats = get_args(DependencyFormat)
        for fmt in valid_formats:
            metadata = TemplateMetadata(dependency_format=fmt)
            assert metadata.dependency_format == fmt


class TestTemplateInfoWithMetadata:
    """Tests for TemplateInfo with metadata integration."""

    def test_metadata_default_is_default_metadata(self) -> None:
        """Test that metadata defaults to a default TemplateMetadata instance."""
        info = TemplateInfo(
            name="test",
            path=Path("/tmp/test"),
            description="Test",
            category=TemplateCategory.PYTHON,
        )
        # Default metadata should be a TemplateMetadata with default values
        assert info.metadata == TemplateMetadata()
        assert info.metadata.is_monorepo_template is False
        assert info.metadata.dependency_format == "none"

    def test_metadata_can_be_set(self) -> None:
        """Test that metadata can be set."""
        metadata = TemplateMetadata(
            is_monorepo_template=True,
            dependency_format="poetry",
        )
        info = TemplateInfo(
            name="test",
            path=Path("/tmp/test"),
            description="Test",
            category=TemplateCategory.PYTHON,
            metadata=metadata,
        )
        assert info.metadata is not None
        assert info.metadata.is_monorepo_template is True
        assert info.metadata.dependency_format == "poetry"

    def test_is_monorepo_template_property(self) -> None:
        """Test the is_monorepo_template convenience property."""
        # Without metadata
        info_no_meta = TemplateInfo(
            name="test",
            path=Path("/tmp/test"),
            description="Test",
            category=TemplateCategory.PYTHON,
        )
        assert info_no_meta.is_monorepo_template is False

        # With metadata set to True
        info_with_meta = TemplateInfo(
            name="test",
            path=Path("/tmp/test"),
            description="Test",
            category=TemplateCategory.PYTHON,
            metadata=TemplateMetadata(is_monorepo_template=True),
        )
        assert info_with_meta.is_monorepo_template is True

    def test_dependency_format_property(self) -> None:
        """Test the dependency_format convenience property."""
        # Without metadata
        info_no_meta = TemplateInfo(
            name="test",
            path=Path("/tmp/test"),
            description="Test",
            category=TemplateCategory.PYTHON,
        )
        assert info_no_meta.dependency_format == "none"

        # With metadata
        info_with_meta = TemplateInfo(
            name="test",
            path=Path("/tmp/test"),
            description="Test",
            category=TemplateCategory.PYTHON,
            metadata=TemplateMetadata(dependency_format="poetry"),
        )
        assert info_with_meta.dependency_format == "poetry"


class TestTemplateMetadataParsing:
    """Tests for template metadata parsing from template-meta.toml files."""

    def test_parse_metadata_from_template(
        self, real_templates_dir: Path | None
    ) -> None:
        """Test that metadata is parsed from real templates."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        discovery = TemplateDiscovery(real_templates_dir)

        # Check simple-python-1 metadata
        info = discovery.get_template_info("simple-python-1")
        assert info is not None
        assert info.metadata is not None
        assert info.metadata.is_monorepo_template is False
        assert info.metadata.dependency_format == "poetry"

    def test_all_templates_have_metadata(self, real_templates_dir: Path | None) -> None:
        """Test that all templates have template-meta.toml files."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        discovery = TemplateDiscovery(real_templates_dir)
        templates = discovery.discover_templates(include_excluded=True)

        for template in templates:
            assert template.metadata is not None, (
                f"Template {template.name} is missing metadata"
            )

    def test_complex_python_1_is_monorepo_template(
        self, real_templates_dir: Path | None
    ) -> None:
        """Test that complex-python-1 is marked as a monorepo template."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        discovery = TemplateDiscovery(real_templates_dir)
        info = discovery.get_template_info("complex-python-1")

        assert info is not None
        assert info.metadata is not None
        assert info.metadata.is_monorepo_template is True
        assert info.is_monorepo_template is True

    def test_dependency_formats_are_correct(
        self, real_templates_dir: Path | None
    ) -> None:
        """Test that dependency formats are correctly assigned."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        discovery = TemplateDiscovery(real_templates_dir)

        # Poetry-based templates
        for name in ["simple-python-1", "mcp-server-python", "nanobind-cpp23-poetry"]:
            info = discovery.get_template_info(name)
            assert info is not None, f"Template {name} not found"
            assert info.dependency_format == "poetry", (
                f"Template {name} should use poetry"
            )

        # CMake-based template
        cpp_info = discovery.get_template_info("simple-cpp23")
        assert cpp_info is not None
        assert cpp_info.dependency_format == "cmake"

        # npm-based template
        slidev_info = discovery.get_template_info("slidev-presentation")
        assert slidev_info is not None
        assert slidev_info.dependency_format == "npm"

        # Templates with no dependency management
        for name in ["bash", "asciidoc-framework"]:
            info = discovery.get_template_info(name)
            assert info is not None, f"Template {name} not found"
            assert info.dependency_format == "none", (
                f"Template {name} should have no dependency format"
            )
