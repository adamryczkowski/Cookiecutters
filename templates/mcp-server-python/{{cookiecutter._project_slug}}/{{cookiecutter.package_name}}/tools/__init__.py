"""MCP Tools package.

This package contains all MCP tool implementations.
Tools are the primary way for AI agents to interact with your server.
"""

from fastmcp import FastMCP

from .example import register_example_tools

__all__ = ["register_tools"]


def register_tools(mcp: FastMCP) -> None:
    """Register all tools with the MCP server.

    Args:
        mcp: The FastMCP server instance.
    """
    register_example_tools(mcp)
    # Add more tool registrations here as you create them
    # register_your_tools(mcp)
