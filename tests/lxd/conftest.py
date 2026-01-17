"""Shared pytest fixtures for LXD template tests."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from lxd_tests.container_manager import LXDContainerManager, get_lxd_client

# Default container image - Ubuntu 24.04 LTS
DEFAULT_IMAGE = "ubuntu:24.04"


@pytest.fixture(scope="session")
def lxd_client():
    """Create LXD client connection (session-scoped for efficiency).

    Uses local LXD by default. Set LXD_ENDPOINT for remote hosts.
    """
    return get_lxd_client()


@pytest.fixture(scope="session")
def container_image() -> str:
    """Get the container image to use for tests.

    Set LXD_IMAGE environment variable to override (default: ubuntu:24.04).
    """
    return os.environ.get("LXD_IMAGE", DEFAULT_IMAGE)


@pytest.fixture
def container_manager(lxd_client, container_image):
    """Provide a container manager with automatic cleanup.

    Containers are cleaned up after each test unless LXD_KEEP_CONTAINERS=1.
    """
    manager = LXDContainerManager(lxd_client, base_image=container_image)
    try:
        yield manager
    finally:
        if not os.environ.get("LXD_KEEP_CONTAINERS"):
            manager.cleanup()


@pytest.fixture(scope="session")
def cookiecutter_source() -> Path:
    """Path to the Cookiecutter repository root."""
    return Path(__file__).parent.parent.parent


@pytest.fixture(scope="session")
def templates_dir(cookiecutter_source: Path) -> Path:
    """Path to the templates directory."""
    return cookiecutter_source / "templates"


def get_available_templates(templates_dir: Path) -> list[str]:
    """Get list of available template names."""
    templates = []
    for item in templates_dir.iterdir():
        if item.is_dir() and (item / "cookiecutter.json").exists():
            templates.append(item.name)
    return sorted(templates)


def pytest_generate_tests(metafunc):
    """Dynamically parametrize tests with available templates."""
    if "template_name" in metafunc.fixturenames:
        templates_dir = Path(__file__).parent.parent.parent / "templates"
        templates = get_available_templates(templates_dir)
        metafunc.parametrize("template_name", templates)
