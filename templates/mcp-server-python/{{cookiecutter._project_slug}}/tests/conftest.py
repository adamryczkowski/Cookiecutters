"""Pytest configuration and shared fixtures.

This module provides fixtures used across all test modules.
"""

import pytest
from fastmcp import Client

from {{ cookiecutter.package_name }}.server import mcp


@pytest.fixture
def mcp_client() -> Client:
    """Create an MCP client connected to the test server.

    Returns:
        A FastMCP Client instance for testing.
    """
    return Client(mcp)


@pytest.fixture
def sample_data() -> dict[str, str]:
    """Provide sample test data.

    Returns:
        A dictionary with sample test data.
    """
    return {
        "name": "Test User",
        "message": "Hello, World!",
    }
