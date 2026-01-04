"""Unit tests for MCP tools."""

import pytest
from fastmcp import Client

from {{ cookiecutter.package_name }}.server import mcp


@pytest.fixture
def client() -> Client:
    """Create an MCP client for testing."""
    return Client(mcp)


class TestHelloTool:
    """Tests for the hello tool."""

    async def test_hello_default(self, client: Client) -> None:
        """Test hello with default name."""
        async with client:
            result = await client.call_tool("hello", {})
            assert "Hello, World!" in str(result)

    async def test_hello_with_name(self, client: Client) -> None:
        """Test hello with custom name."""
        async with client:
            result = await client.call_tool("hello", {"name": "Alice"})
            assert "Hello, Alice!" in str(result)


class TestAddNumbersTool:
    """Tests for the add_numbers tool."""

    async def test_add_positive_numbers(self, client: Client) -> None:
        """Test adding positive numbers."""
        async with client:
            result = await client.call_tool("add_numbers", {"a": 2, "b": 3})
            # Result is a CallToolResult object, convert to string for checking
            result_str = str(result)
            assert "5" in result_str or "5.0" in result_str

    async def test_add_negative_numbers(self, client: Client) -> None:
        """Test adding negative numbers."""
        async with client:
            result = await client.call_tool("add_numbers", {"a": -5, "b": 3})
            result_str = str(result)
            assert "-2" in result_str

    async def test_add_floats(self, client: Client) -> None:
        """Test adding floating point numbers."""
        async with client:
            result = await client.call_tool("add_numbers", {"a": 1.5, "b": 2.5})
            result_str = str(result)
            assert "4" in result_str or "4.0" in result_str


class TestEchoTool:
    """Tests for the echo tool."""

    async def test_echo_message(self, client: Client) -> None:
        """Test echoing a message."""
        async with client:
            result = await client.call_tool("echo", {"message": "test message"})
            assert "test message" in str(result)

    async def test_echo_uppercase(self, client: Client) -> None:
        """Test echoing with uppercase."""
        async with client:
            result = await client.call_tool(
                "echo", {"message": "test message", "uppercase": True}
            )
            assert "TEST MESSAGE" in str(result)
