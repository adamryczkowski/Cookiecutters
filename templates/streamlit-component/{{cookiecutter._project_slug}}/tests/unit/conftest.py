"""Pytest configuration for unit tests.

This module sets up mocking for Streamlit's component registration
to allow unit tests to run without the full Streamlit runtime.
"""

from __future__ import annotations

import sys
from unittest.mock import MagicMock

import pytest


def pytest_configure(_config: pytest.Config) -> None:
    """Configure pytest before test collection.

    This patches Streamlit's V2 component registration before any test
    modules are imported, which is necessary because the component
    registration happens at module load time.
    """
    # Create a mock for streamlit.components.v2
    mock_v2 = MagicMock()
    mock_component = MagicMock()
    mock_component.return_value = MagicMock()
    mock_v2.component = mock_component

    # Create a mock for streamlit.components
    mock_components = MagicMock()
    mock_components.v2 = mock_v2

    # Create a mock for streamlit
    mock_streamlit = MagicMock()
    mock_streamlit.components = mock_components

    # Patch the modules before any imports
    sys.modules["streamlit"] = mock_streamlit
    sys.modules["streamlit.components"] = mock_components
    sys.modules["streamlit.components.v2"] = mock_v2


@pytest.fixture
def mock_streamlit() -> MagicMock:
    """Provide access to the mocked Streamlit module."""
    return sys.modules["streamlit"]  # type: ignore[return-value]


@pytest.fixture
def mock_component() -> MagicMock:
    """Provide access to the mocked component function."""
    return sys.modules["streamlit.components.v2"].component  # type: ignore[return-value]
