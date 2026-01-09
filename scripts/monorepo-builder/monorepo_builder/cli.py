"""CLI interface for monorepo-builder using Typer."""

from typing import Annotated, Optional

import typer
from rich.console import Console

from monorepo_builder import __version__

app = typer.Typer(
    name="monorepo-builder",
    help="Tool for combining multiple cookiecutter templates into a single monorepo.",
    add_completion=False,
)
console = Console()


def version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        console.print(f"monorepo-builder version {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        Optional[bool],
        typer.Option(
            "--version",
            "-v",
            help="Show version and exit.",
            callback=version_callback,
            is_eager=True,
        ),
    ] = None,
) -> None:
    """Monorepo Builder - Combine cookiecutter templates into monorepos."""


@app.command()
def create(
    output_dir: Annotated[
        Optional[str],
        typer.Option(
            "--output",
            "-o",
            help="Output directory for the monorepo.",
        ),
    ] = None,
    name: Annotated[
        Optional[str],
        typer.Option(
            "--name",
            "-n",
            help="Name of the monorepo.",
        ),
    ] = None,
) -> None:
    """Create a new monorepo from cookiecutter templates.

    This command will guide you through selecting templates and configuring
    subprojects interactively.
    """
    console.print("[bold blue]Monorepo Builder[/bold blue]")
    console.print()

    if name:
        console.print(f"Creating monorepo: [green]{name}[/green]")
    if output_dir:
        console.print(f"Output directory: [green]{output_dir}[/green]")

    # TODO: Implement interactive prompts (Milestone 3)
    # TODO: Implement template discovery (Milestone 2)
    # TODO: Implement template generation (Milestone 5)

    console.print()
    console.print(
        "[yellow]Note:[/yellow] Interactive monorepo creation is not yet implemented."
    )
    console.print("This is a placeholder for Milestone 1 (Project Foundation).")
    console.print()
    console.print("Planned features:")
    console.print("  • Interactive template selection")
    console.print("  • Subproject configuration")
    console.print("  • Dependency specification")
    console.print("  • Root justfile generation")
    console.print("  • .monorepo.yaml metadata")


@app.command(name="list-templates")
def list_templates() -> None:
    """List available cookiecutter templates.

    Shows all templates that can be used to create subprojects in a monorepo.
    """
    console.print("[bold blue]Available Templates[/bold blue]")
    console.print()

    # TODO: Implement template discovery (Milestone 2)
    console.print("[yellow]Note:[/yellow] Template discovery is not yet implemented.")
    console.print("This is a placeholder for Milestone 2 (Template Discovery).")
    console.print()
    console.print("Expected templates:")
    console.print("  • simple-python-1 - Simple Python project with Poetry")
    console.print("  • mcp-server-python - MCP server in Python")
    console.print("  • simple-cpp23 - C++23 project with CMake")
    console.print("  • nanobind-cpp23-poetry - Python bindings for C++23")
    console.print("  • bash - Bash script project")
    console.print("  • asciidoc-framework - AsciiDoc documentation")
    console.print("  • slidev-presentation - Slidev presentation")
    console.print("  • flutter-cpp-ffi - Flutter with C++ FFI")


if __name__ == "__main__":
    app()
