"""Pytest fixtures for {{ cookiecutter.package_name }} tests."""

from __future__ import annotations

import pytest


@pytest.fixture
def sample_label() -> str:
    """Provide a sample button label for tests."""
    return "Test Button"


@pytest.fixture
def sample_count() -> int:
    """Provide a sample initial count for tests."""
    return 5
