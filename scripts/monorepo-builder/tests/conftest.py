"""Pytest fixtures for monorepo-builder tests."""

from pathlib import Path

import pytest

from monorepo_builder.core.models import (
    EnvironmentConfig,
    MonorepoConfig,
    SubprojectConfig,
    TemplateInfo,
)


@pytest.fixture
def sample_template_info() -> TemplateInfo:
    """Return a sample TemplateInfo for testing."""
    return TemplateInfo(
        name="simple-python-1",
        path=Path("templates/simple-python-1"),
        description="Simple Python project with Poetry",
        compatible_with=["mcp-server-python", "asciidoc-framework"],
        excluded_from_monorepo=False,
    )


@pytest.fixture
def sample_subproject_config() -> SubprojectConfig:
    """Return a sample SubprojectConfig for testing."""
    return SubprojectConfig(
        name="lib-core",
        template="simple-python-1",
        path=Path("lib-core"),
        dependencies=[],
        template_context={"project_description": "Core library"},
    )


@pytest.fixture
def sample_environment_config() -> EnvironmentConfig:
    """Return a sample EnvironmentConfig for testing."""
    return EnvironmentConfig(
        python_version="3.12",
        use_spack=False,
        use_mise=True,
    )


@pytest.fixture
def sample_monorepo_config(
    sample_environment_config: EnvironmentConfig,
) -> MonorepoConfig:
    """Return a sample MonorepoConfig for testing."""
    return MonorepoConfig(
        name="my-monorepo",
        path=Path("/tmp/my-monorepo"),
        subprojects=[
            SubprojectConfig(
                name="lib-core",
                template="simple-python-1",
                path=Path("lib-core"),
                dependencies=[],
            ),
            SubprojectConfig(
                name="app-main",
                template="mcp-server-python",
                path=Path("app-main"),
                dependencies=["lib-core"],
            ),
        ],
        environment=sample_environment_config,
    )
