"""Command-line interface for the MCP server.

This module provides the CLI entry point for running the MCP server.
"""

import click

from . import __version__


@click.group()
@click.version_option(version=__version__, prog_name="{{ cookiecutter._project_slug }}")
def main() -> None:
    """{{ cookiecutter.project_description }}"""


@main.command()
@click.option(
    "--transport",
    type=click.Choice(["stdio", "streamable-http"]),
    default="stdio",
    help="Transport protocol to use",
)
@click.option(
    "--host",
    default="127.0.0.1",
    help="Host address for HTTP transport",
)
@click.option(
    "--port",
    default={{ cookiecutter.mcp_server_port }},
    type=int,
    help="Port number for HTTP transport",
)
def serve(transport: str, host: str, port: int) -> None:
    """Start the MCP server.

    By default, runs with stdio transport for use with AI agents.
    Use --transport streamable-http for shared HTTP mode.
    """
    from .server import run_server

    run_server(transport=transport, host=host, port=port)


@main.command()
def info() -> None:
    """Display server information."""
    from .config import settings

    click.echo(f"Server: {settings.mcp_server_name}")
    click.echo(f"Version: {__version__}")
    click.echo(f"Description: {{ cookiecutter.project_description }}")


if __name__ == "__main__":
    main()
