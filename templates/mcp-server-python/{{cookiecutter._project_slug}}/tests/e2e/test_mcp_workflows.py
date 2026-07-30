"""End-to-end tests for MCP client workflows.

These tests simulate real MCP client interactions with the server,
validating complete workflows from connection to result verification.

The tests use the FastMCP Client to connect to the server and call tools,
demonstrating the full MCP protocol communication cycle.
"""

from typing import Any

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from {{ cookiecutter.package_name }}.server import mcp


@pytest.fixture
def client() -> Client:
    """Create an MCP client connected to the test server.

    Returns:
        A FastMCP Client instance for testing.
    """
    return Client(mcp)


# =============================================================================
# E001: Tool Discovery Workflow
# =============================================================================


@pytest.mark.e2e
class TestToolDiscoveryWorkflow:
    """E001: Test complete tool discovery workflow.

    This tests the ability to discover available tools on the server,
    which is a fundamental MCP capability.
    """

    @pytest.mark.asyncio
    async def test_list_tools(self, client: Client) -> None:
        """Test listing all available tools on the server."""
        async with client:
            tools = await client.list_tools()

        # Verify expected tools are present
        tool_names = [tool.name for tool in tools]
        assert "hello" in tool_names
        assert "add_numbers" in tool_names
        assert "echo" in tool_names

    @pytest.mark.asyncio
    async def test_tool_has_description(self, client: Client) -> None:
        """Test that tools have proper descriptions."""
        async with client:
            tools = await client.list_tools()

        # Find the hello tool and verify it has a description
        hello_tool = next((t for t in tools if t.name == "hello"), None)
        assert hello_tool is not None
        assert hello_tool.description is not None
        assert len(hello_tool.description) > 0


# =============================================================================
# E002: Hello Tool Workflow
# =============================================================================


@pytest.mark.e2e
class TestHelloToolWorkflow:
    """E002: Test complete hello tool workflow.

    This tests the basic greeting tool from connection to response.
    """

    @pytest.mark.asyncio
    async def test_hello_default(self, client: Client) -> None:
        """Test hello tool with default parameter."""
        async with client:
            result = await client.call_tool("hello", {})

        assert result is not None
        assert "Hello, World!" in str(result)

    @pytest.mark.asyncio
    async def test_hello_with_name(self, client: Client) -> None:
        """Test hello tool with custom name."""
        async with client:
            result = await client.call_tool("hello", {"name": "Alice"})

        assert result is not None
        assert "Hello, Alice!" in str(result)

    @pytest.mark.asyncio
    async def test_hello_with_unicode_name(
        self, client: Client, sample_names: list[str]
    ) -> None:
        """Test hello tool with unicode names."""
        async with client:
            for name in sample_names:
                result = await client.call_tool("hello", {"name": name})
                assert result is not None
                assert name in str(result)


# =============================================================================
# E003: Add Numbers Tool Workflow
# =============================================================================


@pytest.mark.e2e
class TestAddNumbersToolWorkflow:
    """E003: Test complete add_numbers tool workflow.

    This tests the arithmetic tool that returns structured data.
    """

    @pytest.mark.asyncio
    async def test_add_positive_numbers(self, client: Client) -> None:
        """Test adding two positive numbers."""
        async with client:
            result = await client.call_tool("add_numbers", {"a": 5, "b": 3})

        assert result is not None
        result_text = str(result)
        assert "8" in result_text

    @pytest.mark.asyncio
    async def test_add_negative_numbers(self, client: Client) -> None:
        """Test adding negative numbers."""
        async with client:
            result = await client.call_tool("add_numbers", {"a": -5, "b": -3})

        assert result is not None
        result_text = str(result)
        assert "-8" in result_text

    @pytest.mark.asyncio
    async def test_add_floating_point(self, client: Client) -> None:
        """Test adding floating point numbers."""
        async with client:
            result = await client.call_tool("add_numbers", {"a": 3.14, "b": 2.86})

        assert result is not None
        result_text = str(result)
        assert "6" in result_text

    @pytest.mark.asyncio
    async def test_add_number_pairs(
        self, client: Client, sample_number_pairs: list[tuple[float, float, float]]
    ) -> None:
        """Test adding various number pairs."""
        async with client:
            for a, b, expected in sample_number_pairs:
                result = await client.call_tool("add_numbers", {"a": a, "b": b})
                assert result is not None
                result_text = str(result)
                # Check that the expected sum appears in the result
                assert str(int(expected)) in result_text or str(expected) in result_text


# =============================================================================
# E004: Echo Tool Workflow
# =============================================================================


@pytest.mark.e2e
class TestEchoToolWorkflow:
    """E004: Test complete echo tool workflow.

    This tests the echo tool with optional uppercase parameter.
    """

    @pytest.mark.asyncio
    async def test_echo_simple(self, client: Client) -> None:
        """Test echo tool with simple message."""
        async with client:
            result = await client.call_tool("echo", {"message": "Hello, World!"})

        assert result is not None
        assert "Hello, World!" in str(result)

    @pytest.mark.asyncio
    async def test_echo_uppercase(self, client: Client) -> None:
        """Test echo tool with uppercase flag."""
        async with client:
            result = await client.call_tool(
                "echo", {"message": "Hello, World!", "uppercase": True}
            )

        assert result is not None
        assert "HELLO, WORLD!" in str(result)

    @pytest.mark.asyncio
    async def test_echo_messages(
        self, client: Client, sample_messages: list[dict[str, Any]]
    ) -> None:
        """Test echo tool with various messages."""
        async with client:
            for msg_data in sample_messages:
                result = await client.call_tool(
                    "echo",
                    {"message": msg_data["message"], "uppercase": msg_data["uppercase"]},
                )
                assert result is not None
                assert msg_data["expected"] in str(result)


# =============================================================================
# E005: Resource Access Workflow
# =============================================================================


@pytest.mark.e2e
class TestResourceAccessWorkflow:
    """E005: Test complete resource access workflow.

    This tests accessing server resources through the MCP protocol.
    """

    @pytest.mark.asyncio
    async def test_list_resources(self, client: Client) -> None:
        """Test listing available resources."""
        async with client:
            resources = await client.list_resources()

        # Verify the server info resource is available
        resource_uris = [str(r.uri) for r in resources]
        assert any("info://server" in uri for uri in resource_uris)

    @pytest.mark.asyncio
    async def test_read_server_info_resource(self, client: Client) -> None:
        """Test reading the server info resource."""
        async with client:
            result = await client.read_resource("info://server")

        assert result is not None
        result_text = str(result)
        assert "Server:" in result_text or "Version:" in result_text


# =============================================================================
# E006: Prompt Workflow
# =============================================================================


@pytest.mark.e2e
class TestPromptWorkflow:
    """E006: Test complete prompt workflow.

    This tests accessing and using prompts through the MCP protocol.
    """

    @pytest.mark.asyncio
    async def test_list_prompts(self, client: Client) -> None:
        """Test listing available prompts."""
        async with client:
            prompts = await client.list_prompts()

        # Verify the example prompt is available
        prompt_names = [p.name for p in prompts]
        assert "example_prompt" in prompt_names

    @pytest.mark.asyncio
    async def test_get_prompt(self, client: Client) -> None:
        """Test getting a prompt with arguments."""
        async with client:
            result = await client.get_prompt("example_prompt", {"topic": "MCP servers"})

        assert result is not None
        # The prompt should contain the topic
        result_text = str(result)
        assert "MCP servers" in result_text


# =============================================================================
# E007: Error Handling Workflow
# =============================================================================


@pytest.mark.e2e
class TestErrorHandlingWorkflow:
    """E007: Test error handling in MCP workflows.

    This tests that errors are properly propagated through the MCP protocol.
    """

    @pytest.mark.asyncio
    async def test_call_nonexistent_tool(self, client: Client) -> None:
        """Test calling a tool that doesn't exist."""
        async with client:
            with pytest.raises(ToolError):
                await client.call_tool("nonexistent_tool", {})

    @pytest.mark.asyncio
    async def test_call_tool_with_invalid_params(self, client: Client) -> None:
        """Test calling a tool with invalid parameters."""
        async with client:
            # add_numbers requires 'a' and 'b' parameters
            with pytest.raises(ToolError):
                await client.call_tool("add_numbers", {"invalid": "params"})


# =============================================================================
# E008: Multiple Tool Calls Workflow
# =============================================================================


@pytest.mark.e2e
class TestMultipleToolCallsWorkflow:
    """E008: Test multiple sequential tool calls.

    This tests that the server handles multiple tool calls correctly
    within a single session.
    """

    @pytest.mark.asyncio
    async def test_sequential_tool_calls(self, client: Client) -> None:
        """Test making multiple tool calls in sequence."""
        async with client:
            # Call hello
            result1 = await client.call_tool("hello", {"name": "First"})
            assert "First" in str(result1)

            # Call add_numbers
            result2 = await client.call_tool("add_numbers", {"a": 10, "b": 20})
            assert "30" in str(result2)

            # Call echo
            result3 = await client.call_tool("echo", {"message": "test"})
            assert "test" in str(result3)

            # Call hello again
            result4 = await client.call_tool("hello", {"name": "Last"})
            assert "Last" in str(result4)

    @pytest.mark.asyncio
    async def test_mixed_operations(self, client: Client) -> None:
        """Test mixing tool calls with resource and prompt access."""
        async with client:
            # List tools
            tools = await client.list_tools()
            assert len(tools) >= 3

            # Call a tool
            result = await client.call_tool("hello", {"name": "Test"})
            assert "Test" in str(result)

            # List resources
            resources = await client.list_resources()
            assert len(resources) >= 1

            # Read a resource
            info = await client.read_resource("info://server")
            assert info is not None

            # List prompts
            prompts = await client.list_prompts()
            assert len(prompts) >= 1
