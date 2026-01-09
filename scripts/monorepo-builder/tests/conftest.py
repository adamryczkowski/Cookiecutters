"""Pytest fixtures for monorepo-builder tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from monorepo_builder.core.models import (
    EnvironmentConfig,
    MonorepoConfig,
    SubprojectConfig,
    TemplateInfo,
)

if TYPE_CHECKING:
    pass


# =============================================================================
# Template Discovery Fixtures (for templates/discovery.py tests)
# =============================================================================


@pytest.fixture
def temp_templates_dir(tmp_path: Path) -> Path:
    """Create a temporary templates directory with mock templates."""
    templates_dir = tmp_path / "templates"
    templates_dir.mkdir()
    return templates_dir


@pytest.fixture
def mock_python_template(temp_templates_dir: Path) -> Path:
    """Create a mock Python template."""
    template_dir = temp_templates_dir / "mock-python"
    template_dir.mkdir()

    cookiecutter_json = {
        "project_name": "my-project",
        "project_slug": "{{ cookiecutter.project_name|lower|replace(' ', '-') }}",
        "project_description": "A mock Python project for testing",
        "author_name": "Test Author",
        "_python_version": "3.12",
    }

    with open(template_dir / "cookiecutter.json", "w") as f:
        json.dump(cookiecutter_json, f)

    # Create template output directory
    output_dir = template_dir / "{{cookiecutter.project_slug}}"
    output_dir.mkdir()

    return template_dir


@pytest.fixture
def mock_cpp_template(temp_templates_dir: Path) -> Path:
    """Create a mock C++ template."""
    template_dir = temp_templates_dir / "mock-cpp"
    template_dir.mkdir()

    cookiecutter_json = {
        "project_name": "My C++ Project",
        "project_slug": "{{ cookiecutter.project_name|lower|replace(' ', '-') }}",
        "project_description": "A mock C++ project for testing",
        "author_name": "Test Author",
        "_gcc_version": "15.0.0",
        "_cmake_version": "3.28.0",
    }

    with open(template_dir / "cookiecutter.json", "w") as f:
        json.dump(cookiecutter_json, f)

    # Create template output directory
    output_dir = template_dir / "{{cookiecutter.project_slug}}"
    output_dir.mkdir()

    return template_dir


@pytest.fixture
def mock_mixed_template(temp_templates_dir: Path) -> Path:
    """Create a mock mixed Python/C++ template."""
    template_dir = temp_templates_dir / "mock-mixed"
    template_dir.mkdir()

    cookiecutter_json = {
        "project_name": "my-mixed-project",
        "project_description": "A mock mixed Python/C++ project",
        "_python_version": "3.12",
        "_gcc_version": "15.0.0",
    }

    with open(template_dir / "cookiecutter.json", "w") as f:
        json.dump(cookiecutter_json, f)

    # Create template output directory
    output_dir = template_dir / "{{cookiecutter.project_name}}"
    output_dir.mkdir()

    return template_dir


@pytest.fixture
def populated_templates_dir(
    temp_templates_dir: Path,
    mock_python_template: Path,
    mock_cpp_template: Path,
    mock_mixed_template: Path,
) -> Path:
    """Return templates directory populated with mock templates."""
    return temp_templates_dir


@pytest.fixture
def real_templates_dir() -> Path | None:
    """Get the real templates directory if available.

    Returns None if not running in the Cookiecutters repository context.
    """
    # Try to find the real templates directory
    current = Path(__file__).resolve().parent

    for _ in range(5):
        templates_path = current / "templates"
        if templates_path.is_dir():
            return templates_path
        current = current.parent

    return None


# =============================================================================
# Core Models Fixtures (for core/models.py tests)
# =============================================================================


@pytest.fixture
def sample_template_info() -> TemplateInfo:
    """Create a sample TemplateInfo for testing."""
    return TemplateInfo(
        name="simple-python-1",
        path=Path("templates/simple-python-1"),
        description="Simple Python project with Poetry",
        compatible_with=["mcp-server-python", "bash", "asciidoc-framework"],
        excluded_from_monorepo=False,
    )


@pytest.fixture
def sample_environment_config() -> EnvironmentConfig:
    """Create a sample EnvironmentConfig for testing."""
    return EnvironmentConfig(
        python_version="3.12",
        use_spack=False,
        use_mise=True,
    )


@pytest.fixture
def sample_subproject_config() -> SubprojectConfig:
    """Create a sample SubprojectConfig for testing."""
    return SubprojectConfig(
        name="lib-core",
        template="simple-python-1",
        path=Path("lib-core"),
        dependencies=[],
        template_context={"project_description": "Core library"},
    )


@pytest.fixture
def sample_monorepo_config(
    sample_subproject_config: SubprojectConfig,
    sample_environment_config: EnvironmentConfig,
) -> MonorepoConfig:
    """Create a sample MonorepoConfig for testing."""
    app_subproject = SubprojectConfig(
        name="app-main",
        template="mcp-server-python",
        path=Path("app-main"),
        dependencies=["lib-core"],
        template_context={},
    )

    return MonorepoConfig(
        name="my-monorepo",
        path=Path("/tmp/my-monorepo"),
        subprojects=[sample_subproject_config, app_subproject],
        environment=sample_environment_config,
    )
