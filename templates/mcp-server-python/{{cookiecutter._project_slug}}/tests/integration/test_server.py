"""Integration tests for the MCP server."""

import pytest
from fastmcp import Client

from {{ cookiecutter.package_name }}.server import mcp


@pytest.fixture
def client() -> Client:
    """Create an MCP client for testing."""
    return Client(mcp)


class TestServerIntegration:
    """Integration tests for the MCP server."""

    async def test_server_has_tools(self, client: Client) -> None:
        """Test that the server exposes tools."""
        async with client:
            tools = await client.list_tools()
            tool_names = [tool.name for tool in tools]

            assert "hello" in tool_names
            assert "add_numbers" in tool_names
            assert "echo" in tool_names

    async def test_server_has_resources(self, client: Client) -> None:
        """Test that the server exposes resources."""
        async with client:
            resources = await client.list_resources()
            resource_uris = [str(r.uri) for r in resources]

            assert any("info://server" in uri for uri in resource_uris)

    async def test_server_has_prompts(self, client: Client) -> None:
        """Test that the server exposes prompts."""
        async with client:
            prompts = await client.list_prompts()
            prompt_names = [p.name for p in prompts]

            assert "example_prompt" in prompt_names

    async def test_read_server_info_resource(self, client: Client) -> None:
        """Test reading the server info resource."""
        async with client:
            result = await client.read_resource("info://server")
            content = str(result)

            assert "{{ cookiecutter._project_slug }}" in content
            assert "0.1.0" in content

    async def test_get_prompt(self, client: Client) -> None:
        """Test getting a prompt template."""
        async with client:
            result = await client.get_prompt("example_prompt", {"topic": "testing"})
            # Check that the prompt contains the topic
            assert any("testing" in str(msg.content) for msg in result.messages)
