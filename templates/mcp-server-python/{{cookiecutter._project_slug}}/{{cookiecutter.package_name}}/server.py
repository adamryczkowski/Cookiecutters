"""MCP Server implementation using FastMCP.

This module defines the MCP server with its tools, resources, and prompts.
"""

from fastmcp import FastMCP

from .config import settings
from .tools import register_tools

# Create the MCP server instance
mcp = FastMCP(
    name=settings.mcp_server_name,
    instructions="""{{ cookiecutter.project_description }}

This MCP server provides tools for [describe your server's purpose].
""",
)

# Register all tools with the server
register_tools(mcp)


# =============================================================================
# Resources
# =============================================================================


@mcp.resource("info://server")
def get_server_info() -> str:
    """Get information about this MCP server.

    Returns:
        Server information including name, version, and description.
    """
    from . import __version__

    return f"""Server: {settings.mcp_server_name}
Version: {__version__}
Description: {{ cookiecutter.project_description }}
"""


# =============================================================================
# Prompts
# =============================================================================


@mcp.prompt()
def example_prompt(topic: str) -> str:
    """Generate a prompt template for a given topic.

    Args:
        topic: The topic to generate a prompt for.

    Returns:
        A formatted prompt template.
    """
    return f"""Please help me with the following topic: {topic}

Provide a detailed explanation with examples where appropriate.
"""


# =============================================================================
# Server Entry Point
# =============================================================================


def run_server(
    transport: str = "stdio",
    host: str = "127.0.0.1",
    port: int = {{ cookiecutter.mcp_server_port }},
) -> None:
    """Run the MCP server with the specified transport.

    Args:
        transport: Transport type - "stdio" or "streamable-http"
        host: Host address for HTTP transport
        port: Port number for HTTP transport
    """
    if transport == "stdio":
        mcp.run()
    elif transport == "streamable-http":
        mcp.run(transport="streamable-http", host=host, port=port)
    else:
        msg = f"Unknown transport: {transport}. Use 'stdio' or 'streamable-http'"
        raise ValueError(msg)


# Allow running directly with: python -m {{ cookiecutter.package_name }}.server
if __name__ == "__main__":
    run_server()
