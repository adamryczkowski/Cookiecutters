"""Example MCP tools.

This module demonstrates how to create MCP tools using FastMCP.
Replace these with your actual tool implementations.
"""

from fastmcp import FastMCP


def register_example_tools(mcp: FastMCP) -> None:
    """Register example tools with the MCP server.

    Args:
        mcp: The FastMCP server instance.
    """

    @mcp.tool()
    def hello(name: str = "World") -> str:
        """Say hello to someone.

        This is an example tool that demonstrates the basic structure
        of an MCP tool. Replace this with your actual tools.

        Args:
            name: The name to greet.

        Returns:
            A greeting message.
        """
        return f"Hello, {name}!"

    @mcp.tool()
    def add_numbers(a: float, b: float) -> dict[str, float | str]:
        """Add two numbers together.

        This is another example tool that demonstrates returning
        structured data from an MCP tool.

        Args:
            a: First number.
            b: Second number.

        Returns:
            Dictionary with the result and a formatted message.
        """
        result = a + b
        return {
            "result": result,
            "message": f"{a} + {b} = {result}",
        }

    @mcp.tool()
    def echo(message: str, uppercase: bool = False) -> str:
        """Echo a message back.

        This tool demonstrates optional parameters with defaults.

        Args:
            message: The message to echo.
            uppercase: Whether to convert to uppercase.

        Returns:
            The echoed message.
        """
        if uppercase:
            return message.upper()
        return message
