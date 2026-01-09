"""CLI interface for monorepo-builder using Typer."""

from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.table import Table

from monorepo_builder import __version__
from monorepo_builder.core.builder import MonorepoBuilder
from monorepo_builder.core.exceptions import (
    GenerationError,
    InvalidConfigurationError,
    MonorepoBuilderError,
)
from monorepo_builder.core.models import MonorepoConfig
from monorepo_builder.prompts import (
    DependencyPrompter,
    MonorepoPrompter,
    SubprojectPrompter,
)
from monorepo_builder.templates import TemplateCategory, TemplateDiscovery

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
    templates_dir: Annotated[
        Optional[Path],
        typer.Option(
            "--templates-dir",
            "-t",
            help="Path to templates directory (auto-detected if not specified).",
        ),
    ] = None,
) -> None:
    """Create a new monorepo from cookiecutter templates.

    This command will guide you through selecting templates and configuring
    subprojects interactively.
    """
    console.print("[bold blue]Monorepo Builder[/bold blue]")
    console.print()

    try:
        # Discover available templates
        try:
            discovery = TemplateDiscovery(templates_dir)
        except FileNotFoundError as e:
            console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(1) from e

        available_templates = discovery.discover_templates()

        if not available_templates:
            console.print("[red]Error:[/red] No templates found.")
            raise typer.Exit(1)

        # Initialize prompters
        monorepo_prompter = MonorepoPrompter(console=console)
        subproject_prompter = SubprojectPrompter(console=console)

        # Prompt for monorepo configuration
        default_name = name or "my-monorepo"
        monorepo_name, monorepo_path, environment = (
            monorepo_prompter.prompt_full_config(
                default_name=default_name,
                default_location=output_dir,
            )
        )

        # Prompt for subprojects
        subprojects = subproject_prompter.prompt_multiple_subprojects(
            available_templates=available_templates,
            monorepo_path=monorepo_path,
            min_subprojects=1,
        )

        # Prompt for dependencies if there are multiple subprojects
        if len(subprojects) > 1:
            dependency_prompter = DependencyPrompter(console=console)
            subprojects = dependency_prompter.prompt_and_update_subprojects(subprojects)

        # Display summary
        subproject_prompter.display_subprojects_summary(subprojects)

        # Confirm configuration
        if not monorepo_prompter.confirm_configuration(
            monorepo_name, monorepo_path, environment
        ):
            console.print("[yellow]Monorepo creation cancelled.[/yellow]")
            raise typer.Exit(0)

        # Create the MonorepoConfig
        config = MonorepoConfig(
            name=monorepo_name,
            path=monorepo_path,
            subprojects=subprojects,
            environment=environment,
        )

        # Display final configuration
        console.print()
        console.print("[bold green]Configuration complete![/bold green]")
        console.print()
        console.print(f"Monorepo: [bold]{config.name}[/bold]")
        console.print(f"Path: {config.path}")
        console.print(f"Subprojects: {len(config.subprojects)}")
        console.print()

        # Create the monorepo using the builder
        builder = MonorepoBuilder(
            console=console,
            templates_dir=templates_dir,
            discovery=discovery,
        )

        try:
            result = builder.create_monorepo(config, show_progress=True)

            if result.success:
                console.print()
                console.print(
                    "[bold green]✓ Monorepo created successfully![/bold green]"
                )
                console.print()
                console.print(f"Location: [bold]{result.monorepo_path}[/bold]")
                console.print()
                console.print("[bold]Generated files:[/bold]")
                if result.generated_files:
                    console.print(f"  • {result.generated_files.justfile.name}")
                    console.print(
                        f"  • {result.generated_files.pre_commit_config.name}"
                    )
                    console.print(f"  • {result.generated_files.gitignore.name}")
                    console.print(f"  • {result.generated_files.editorconfig.name}")
                    console.print(f"  • {result.generated_files.monorepo_yaml.name}")
                    console.print(f"  • {result.generated_files.readme.name}")
                console.print()
                console.print("[bold]Subprojects:[/bold]")
                for name, gen_result in result.subproject_results.items():
                    if gen_result.success:
                        console.print(f"  • [green]{name}[/green] ✓")
                    else:
                        console.print(f"  • [red]{name}[/red] ✗ {gen_result.error}")
                console.print()
                console.print("[dim]Next steps:[/dim]")
                console.print(f"  cd {result.monorepo_path}")
                console.print("  git init")
                console.print("  just setup")
            else:
                console.print()
                console.print("[bold red]✗ Monorepo creation failed[/bold red]")
                for error in result.errors:
                    console.print(f"  [red]• {error}[/red]")
                raise typer.Exit(1)

        except InvalidConfigurationError as e:
            console.print()
            console.print(f"[bold red]Configuration error:[/bold red] {e.message}")
            raise typer.Exit(1) from e

        except GenerationError as e:
            console.print()
            console.print(f"[bold red]Generation error:[/bold red] {e.message}")
            raise typer.Exit(1) from e

        except MonorepoBuilderError as e:
            console.print()
            console.print(f"[bold red]Error:[/bold red] {e.message}")
            raise typer.Exit(1) from e

    except KeyboardInterrupt:
        console.print()
        console.print("[yellow]Operation cancelled by user.[/yellow]")
        raise typer.Exit(130) from None


def _get_category_style(category: TemplateCategory) -> str:
    """Get Rich style for a template category."""
    styles = {
        TemplateCategory.PYTHON: "green",
        TemplateCategory.CPP: "blue",
        TemplateCategory.MIXED: "magenta",
        TemplateCategory.DOCUMENTATION: "cyan",
        TemplateCategory.PRESENTATION: "yellow",
        TemplateCategory.SHELL: "red",
        TemplateCategory.MOBILE: "bright_blue",
    }
    return styles.get(category, "white")


@app.command(name="list-templates")
def list_templates(
    templates_dir: Annotated[
        Optional[Path],
        typer.Option(
            "--templates-dir",
            "-t",
            help="Path to templates directory (auto-detected if not specified).",
        ),
    ] = None,
    show_excluded: Annotated[
        bool,
        typer.Option(
            "--show-excluded",
            "-e",
            help="Show templates that are excluded from monorepo building.",
        ),
    ] = False,
    category: Annotated[
        Optional[str],
        typer.Option(
            "--category",
            "-c",
            help="Filter by category (python, cpp, documentation, etc.).",
        ),
    ] = None,
    verbose: Annotated[
        bool,
        typer.Option(
            "--verbose",
            "-V",
            help="Show additional details including cookiecutter variables.",
        ),
    ] = False,
) -> None:
    """List available cookiecutter templates.

    Shows all templates that can be used to create subprojects in a monorepo.
    Templates are discovered from the templates/ directory in the Cookiecutters
    repository.
    """
    try:
        discovery = TemplateDiscovery(templates_dir)
    except FileNotFoundError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1) from e

    templates = discovery.discover_templates(include_excluded=show_excluded)

    # Filter by category if specified
    if category:
        try:
            cat_filter = TemplateCategory(category.lower())
            templates = [t for t in templates if t.category == cat_filter]
        except ValueError:
            valid_categories = ", ".join(c.value for c in TemplateCategory)
            console.print(
                f"[red]Error:[/red] Invalid category '{category}'. "
                f"Valid categories: {valid_categories}"
            )
            raise typer.Exit(1) from None

    if not templates:
        console.print("[yellow]No templates found.[/yellow]")
        if category:
            console.print(f"No templates match category: {category}")
        raise typer.Exit(0)

    console.print("[bold blue]Available Templates[/bold blue]")
    console.print()

    # Create a table for template display
    table = Table(show_header=True, header_style="bold")
    table.add_column("Template", style="bold white")
    table.add_column("Category")
    table.add_column("Description")
    if show_excluded:
        table.add_column("Status")

    for template in templates:
        cat_style = _get_category_style(template.category)
        category_display = f"[{cat_style}]{template.category.value}[/{cat_style}]"

        if show_excluded:
            if template.excluded:
                status = f"[red]Excluded: {template.exclusion_reason}[/red]"
            else:
                status = "[green]Available[/green]"
            table.add_row(
                template.name,
                category_display,
                template.description,
                status,
            )
        else:
            table.add_row(
                template.name,
                category_display,
                template.description,
            )

    console.print(table)

    # Show summary
    console.print()
    available_count = len([t for t in templates if not t.excluded])
    excluded_count = len([t for t in templates if t.excluded])

    if show_excluded:
        console.print(
            f"[dim]Total: {len(templates)} templates "
            f"({available_count} available, {excluded_count} excluded)[/dim]"
        )
    else:
        console.print(f"[dim]Total: {available_count} templates available[/dim]")

    # Show verbose details if requested
    if verbose:
        console.print()
        console.print("[bold]Template Details:[/bold]")
        for template in templates:
            console.print()
            console.print(f"[bold]{template.name}[/bold]")
            console.print(f"  Path: {template.path}")
            console.print(f"  Category: {template.category.value}")

            # Show non-private variables
            public_vars = {
                k: v for k, v in template.variables.items() if not k.startswith("_")
            }
            if public_vars:
                console.print("  Variables:")
                for var_name, var_default in public_vars.items():
                    if isinstance(var_default, list):
                        default_display = f"[{', '.join(str(v) for v in var_default)}]"
                    else:
                        default_display = str(var_default)
                    console.print(f"    • {var_name}: {default_display}")


if __name__ == "__main__":
    app()
