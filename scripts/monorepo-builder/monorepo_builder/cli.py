"""CLI interface for monorepo-builder using Typer."""

from pathlib import Path
from typing import Annotated, Optional

import questionary
import typer
from rich.console import Console
from rich.table import Table

from monorepo_builder import __version__
from monorepo_builder.core.builder import MonorepoBuilder
from monorepo_builder.core.exceptions import (
    GenerationError,
    InvalidConfigurationError,
    MonorepoBuilderError,
    MonorepoNotFoundError,
    SubprojectExistsError,
    TemplateSourceError,
)
from monorepo_builder.core.models import MonorepoConfig, SubprojectConfig
from monorepo_builder.metadata.reader import MetadataReader
from monorepo_builder.prompts import (
    DependencyPrompter,
    MonorepoPrompter,
    SubprojectPrompter,
)
from monorepo_builder.templates import (
    TemplateCategory,
    TemplateDiscovery,
    TemplateSourceDetector,
    TemplateSourceResolver,
)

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
        # Use the templates directory's parent as the Cookiecutters root
        cookiecutters_root = discovery.templates_dir.parent
        default_name = name or "my-monorepo"
        monorepo_name, monorepo_path, environment = monorepo_prompter.prompt_full_config(
            default_name=default_name,
            default_location=output_dir,
            cookiecutters_root=cookiecutters_root,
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
        if not monorepo_prompter.confirm_configuration(monorepo_name, monorepo_path, environment):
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
                console.print("[bold green]✓ Monorepo created successfully![/bold green]")
                console.print()
                console.print(f"Location: [bold]{result.monorepo_path}[/bold]")
                console.print()
                console.print("[bold]Generated files:[/bold]")
                if result.generated_files:
                    console.print(f"  • {result.generated_files.justfile.name}")
                    console.print(f"  • {result.generated_files.pre_commit_config.name}")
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
            public_vars = {k: v for k, v in template.variables.items() if not k.startswith("_")}
            if public_vars:
                console.print("  Variables:")
                for var_name, var_default in public_vars.items():
                    if isinstance(var_default, list):
                        default_display = f"[{', '.join(str(v) for v in var_default)}]"
                    else:
                        default_display = str(var_default)
                    console.print(f"    • {var_name}: {default_display}")


@app.command()
def add(
    monorepo_dir: Annotated[
        Optional[Path],
        typer.Argument(
            help="Path to the existing monorepo directory (defaults to current directory).",
        ),
    ] = None,
    templates_dir: Annotated[
        Optional[Path],
        typer.Option(
            "--templates-dir",
            "-t",
            help=(
                "Path to templates directory. If not specified, auto-detected from "
                ".monorepo.yaml template_source or fallback to "
                "~/.local/share/Cookiecutters/templates."
            ),
        ),
    ] = None,
) -> None:
    """Add a new subproject to an existing monorepo.

    This command detects an existing monorepo and guides you through adding
    a new subproject from a cookiecutter template.

    Template Source Detection:
        1. If --templates-dir is specified, use that path directly.
        2. Otherwise, check .monorepo.yaml for stored template_source.
        3. Fall back to ~/.local/share/Cookiecutters/templates.
    """
    console.print("[bold blue]Monorepo Builder - Add Subproject[/bold blue]")
    console.print()

    try:
        # Determine monorepo path
        monorepo_path = monorepo_dir or Path.cwd()
        monorepo_path = monorepo_path.resolve()

        # First, check if it's a valid monorepo by checking for .monorepo.yaml
        monorepo_yaml = monorepo_path / ".monorepo.yaml"
        if not monorepo_yaml.exists():
            console.print(f"[red]Error:[/red] '{monorepo_path}' is not a valid monorepo.")
            console.print("[dim]A valid monorepo must contain a .monorepo.yaml file.[/dim]")
            console.print()
            console.print("To create a new monorepo, use: [bold]monorepo-builder create[/bold]")
            raise typer.Exit(1)

        # Read existing metadata
        metadata_reader = MetadataReader()
        try:
            metadata = metadata_reader.read(monorepo_path)
        except MonorepoNotFoundError:
            console.print(
                f"[red]Error:[/red] Could not read monorepo metadata from '{monorepo_path}'."
            )
            raise typer.Exit(1) from None

        # Resolve templates directory
        resolved_templates_dir: Path
        if templates_dir is not None:
            # Explicit path provided - use it directly
            resolved_templates_dir = templates_dir.resolve()
            if not resolved_templates_dir.exists():
                console.print(
                    f"[red]Error:[/red] Templates directory does not exist: "
                    f"{resolved_templates_dir}"
                )
                raise typer.Exit(1)
        else:
            # Auto-detect template source from metadata or fallback
            try:
                source_detector = TemplateSourceDetector()
                source_config = source_detector.detect(metadata)

                source_resolver = TemplateSourceResolver()
                resolved_templates_dir = source_resolver.resolve(source_config)

                console.print(f"[dim]Using templates from: {resolved_templates_dir}[/dim]")
                console.print()
            except TemplateSourceError as e:
                console.print(f"[red]Error:[/red] {e.message}")
                console.print()
                if e.suggestions:
                    console.print("[bold]Suggestions:[/bold]")
                    for suggestion in e.suggestions:
                        console.print(f"  • {suggestion}")
                raise typer.Exit(1) from e

        # Initialize template discovery with resolved path
        try:
            discovery = TemplateDiscovery(resolved_templates_dir)
        except FileNotFoundError as e:
            console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(1) from e

        builder = MonorepoBuilder(
            console=console,
            templates_dir=resolved_templates_dir,
            discovery=discovery,
        )

        # Display existing monorepo info
        console.print(f"Monorepo: [bold]{metadata.name}[/bold]")
        console.print(f"Path: {monorepo_path}")
        console.print()

        # Display existing subprojects
        existing_projects = list(metadata.projects.keys())
        if existing_projects:
            console.print("[bold]Existing subprojects:[/bold]")
            for proj_name in existing_projects:
                proj = metadata.projects[proj_name]
                console.print(f"  • [green]{proj_name}[/green] ({proj.template})")
            console.print()
        else:
            console.print("[dim]No existing subprojects.[/dim]")
            console.print()

        # Discover available templates
        available_templates = discovery.discover_templates()

        if not available_templates:
            console.print("[red]Error:[/red] No templates found.")
            raise typer.Exit(1)

        # Initialize prompter with existing names
        subproject_prompter = SubprojectPrompter(
            console=console,
            existing_names=set(existing_projects),
        )

        # Prompt for new subproject configuration
        console.print("[bold]Configure new subproject:[/bold]")
        new_subproject = subproject_prompter.prompt_subproject_config(
            available_templates=available_templates,
            monorepo_path=monorepo_path,
        )

        # Prompt for dependencies on existing projects
        if existing_projects:
            console.print()
            wants_deps = questionary.confirm(
                f"Does '{new_subproject.name}' depend on any existing subprojects?",
                default=False,
            ).ask()

            if wants_deps is None:
                raise KeyboardInterrupt("User cancelled the prompt")

            if wants_deps:
                selected_deps = questionary.checkbox(
                    f"Select dependencies for {new_subproject.name}:",
                    choices=sorted(existing_projects),
                    instruction="(use space to select, enter to confirm)",
                ).ask()

                if selected_deps is None:
                    raise KeyboardInterrupt("User cancelled the prompt")

                if selected_deps:
                    # Create new config with dependencies
                    new_subproject = SubprojectConfig(
                        name=new_subproject.name,
                        template=new_subproject.template,
                        path=new_subproject.path,
                        dependencies=selected_deps,
                        template_context=new_subproject.template_context,
                    )

        # Display summary
        console.print()
        console.print("[bold]New subproject configuration:[/bold]")
        console.print(f"  Name: [green]{new_subproject.name}[/green]")
        console.print(f"  Template: {new_subproject.template}")
        console.print(f"  Path: {new_subproject.path}")
        if new_subproject.dependencies:
            deps_str = ", ".join(new_subproject.dependencies)
            console.print(f"  Dependencies: {deps_str}")
        console.print()

        # Confirm
        confirm = questionary.confirm(
            "Add this subproject to the monorepo?",
            default=True,
        ).ask()

        if confirm is None:
            raise KeyboardInterrupt("User cancelled the prompt")

        if not confirm:
            console.print("[yellow]Operation cancelled.[/yellow]")
            raise typer.Exit(0)

        # Add the subproject
        console.print()
        console.print("[dim]Adding subproject...[/dim]")

        try:
            result = builder.add_subproject(
                monorepo_path=monorepo_path,
                subproject=new_subproject,
            )

            if result.success:
                console.print()
                name = new_subproject.name
                console.print(f"[bold green]✓ Subproject '{name}' added successfully![/bold green]")
                console.print()
                console.print(f"Location: [bold]{monorepo_path / new_subproject.path}[/bold]")
                console.print()
                console.print("[dim]Next steps:[/dim]")
                console.print(f"  cd {monorepo_path}")
                console.print(f"  just {new_subproject.name}::setup")
            else:
                console.print()
                console.print("[bold red]✗ Failed to add subproject[/bold red]")
                for error in result.errors:
                    console.print(f"  [red]• {error}[/red]")
                raise typer.Exit(1)

        except SubprojectExistsError as e:
            console.print()
            console.print(
                f"[bold red]Error:[/bold red] Subproject '{e.name}' already exists at '{e.path}'."
            )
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


@app.command()
def info(
    monorepo_dir: Annotated[
        Optional[Path],
        typer.Argument(
            help="Path to the monorepo directory (defaults to current directory).",
        ),
    ] = None,
) -> None:
    """Display information about an existing monorepo.

    Shows the monorepo configuration, subprojects, and their dependencies.
    """
    # Determine monorepo path
    monorepo_path = monorepo_dir or Path.cwd()
    monorepo_path = monorepo_path.resolve()

    # Read metadata
    metadata_reader = MetadataReader()

    try:
        metadata = metadata_reader.read(monorepo_path)
    except MonorepoNotFoundError:
        console.print(f"[red]Error:[/red] '{monorepo_path}' is not a valid monorepo.")
        console.print("[dim]A valid monorepo must contain a .monorepo.yaml file.[/dim]")
        raise typer.Exit(1) from None
    except InvalidConfigurationError as e:
        console.print(f"[red]Error:[/red] Invalid monorepo configuration: {e.message}")
        raise typer.Exit(1) from e

    # Display monorepo info
    console.print("[bold blue]Monorepo Information[/bold blue]")
    console.print()
    console.print(f"[bold]Name:[/bold] {metadata.name}")
    console.print(f"[bold]Path:[/bold] {monorepo_path}")
    console.print(f"[bold]Version:[/bold] {metadata.version}")
    console.print(f"[bold]Created with:[/bold] {metadata.created_with}")
    console.print(f"[bold]Created at:[/bold] {metadata.created_at.isoformat()}")
    console.print()

    # Display environment settings
    console.print("[bold]Environment:[/bold]")
    console.print(f"  Python version: {metadata.environment.python_version}")
    console.print(f"  Use Spack: {metadata.environment.use_spack}")
    console.print(f"  Use mise: {metadata.environment.use_mise}")
    console.print()

    # Display subprojects
    if metadata.projects:
        console.print("[bold]Subprojects:[/bold]")

        # Create a table for subprojects
        table = Table(show_header=True, header_style="bold")
        table.add_column("Name", style="green")
        table.add_column("Template", style="cyan")
        table.add_column("Path", style="dim")
        table.add_column("Dependencies")

        for name, project in metadata.projects.items():
            deps = ", ".join(project.dependencies) if project.dependencies else "-"
            table.add_row(name, project.template, project.path, deps)

        console.print(table)
        console.print()
        console.print(f"[dim]Total: {len(metadata.projects)} subprojects[/dim]")
    else:
        console.print("[dim]No subprojects configured.[/dim]")


@app.command()
def remove(
    project_name: Annotated[
        Optional[str],
        typer.Argument(
            help="Name of the subproject to remove.",
        ),
    ] = None,
    monorepo_dir: Annotated[
        Optional[Path],
        typer.Option(
            "--monorepo",
            "-m",
            help="Path to the monorepo directory (defaults to current directory).",
        ),
    ] = None,
    delete_directory: Annotated[
        bool,
        typer.Option(
            "--delete",
            "-d",
            help="Delete the subproject directory after removal.",
        ),
    ] = False,
    force: Annotated[
        bool,
        typer.Option(
            "--force",
            "-f",
            help="Skip confirmation prompt.",
        ),
    ] = False,
) -> None:
    """Remove a subproject from an existing monorepo.

    This command removes a subproject from the monorepo metadata and optionally
    deletes its directory. It also cleans up orphaned environment configuration
    files (spack.yaml, mise.toml, environment.yml) if no other projects need them.
    """
    console.print("[bold blue]Monorepo Builder - Remove Subproject[/bold blue]")
    console.print()

    try:
        # Determine monorepo path
        monorepo_path = monorepo_dir or Path.cwd()
        monorepo_path = monorepo_path.resolve()

        # Read existing metadata
        metadata_reader = MetadataReader()
        try:
            metadata = metadata_reader.read(monorepo_path)
        except MonorepoNotFoundError:
            console.print(f"[red]Error:[/red] '{monorepo_path}' is not a valid monorepo.")
            console.print("[dim]A valid monorepo must contain a .monorepo.yaml file.[/dim]")
            raise typer.Exit(1) from None

        # Display existing monorepo info
        console.print(f"Monorepo: [bold]{metadata.name}[/bold]")
        console.print(f"Path: {monorepo_path}")
        console.print()

        # Get list of existing projects
        existing_projects = list(metadata.projects.keys())
        if not existing_projects:
            console.print("[yellow]No subprojects to remove.[/yellow]")
            raise typer.Exit(0)

        # If no project name provided, prompt for selection
        if project_name is None:
            console.print("[bold]Existing subprojects:[/bold]")
            for proj_name in existing_projects:
                proj = metadata.projects[proj_name]
                env_tools = ", ".join(proj.environment.tools) if proj.environment.tools else "none"
                console.print(
                    f"  • [green]{proj_name}[/green] ({proj.template}) - env: {env_tools}"
                )
            console.print()

            project_name = questionary.select(
                "Select subproject to remove:",
                choices=sorted(existing_projects),
            ).ask()

            if project_name is None:
                raise KeyboardInterrupt("User cancelled the prompt")

        # Validate project exists
        if project_name not in existing_projects:
            console.print(f"[red]Error:[/red] Project '{project_name}' not found in monorepo.")
            console.print()
            console.print("[bold]Available projects:[/bold]")
            for proj_name in existing_projects:
                console.print(f"  • {proj_name}")
            raise typer.Exit(1)

        project = metadata.projects[project_name]
        project_path = monorepo_path / project.path

        # Check for dependents (projects that depend on this one)
        dependents = []
        for other_name, other_project in metadata.projects.items():
            if other_name != project_name and project_name in other_project.dependencies:
                dependents.append(other_name)

        if dependents:
            console.print(
                f"[yellow]Warning:[/yellow] The following projects depend on '{project_name}':"
            )
            for dep in dependents:
                console.print(f"  • {dep}")
            console.print()
            console.print("[yellow]Removing this project may break these dependencies.[/yellow]")
            console.print()

        # Show what will be removed
        console.print("[bold]Removal summary:[/bold]")
        console.print(f"  Project: [green]{project_name}[/green]")
        console.print(f"  Template: {project.template}")
        console.print(f"  Path: {project.path}")
        if project.environment.tools:
            console.print(f"  Environment tools: {', '.join(project.environment.tools)}")

        # Check for orphaned environment tools
        from monorepo_builder.environment.remover import EnvironmentRemover

        env_remover = EnvironmentRemover()
        orphaned_tools = env_remover.check_orphaned_tools(metadata, project_name)

        if orphaned_tools:
            console.print()
            console.print(
                "[yellow]The following environment tools will be cleaned up "
                "(no longer needed by other projects):[/yellow]"
            )
            for tool in orphaned_tools:
                console.print(f"  • {tool}")

        if delete_directory:
            console.print()
            if project_path.exists():
                console.print(f"[yellow]Directory will be deleted:[/yellow] {project_path}")
            else:
                console.print(f"[dim]Directory does not exist:[/dim] {project_path}")

        console.print()

        # Confirm removal
        if not force:
            confirm = questionary.confirm(
                f"Remove '{project_name}' from the monorepo?",
                default=False,
            ).ask()

            if confirm is None:
                raise KeyboardInterrupt("User cancelled the prompt")

            if not confirm:
                console.print("[yellow]Operation cancelled.[/yellow]")
                raise typer.Exit(0)

        # Perform removal
        console.print()
        console.print("[dim]Removing subproject...[/dim]")

        builder = MonorepoBuilder(console=console)

        try:
            result = builder.remove_subproject(
                monorepo_path=monorepo_path,
                project_name=project_name,
                delete_directory=delete_directory,
            )

            if result.success:
                console.print()
                console.print(
                    f"[bold green]✓ Subproject '{project_name}' removed successfully![/bold green]"
                )

                if orphaned_tools:
                    console.print()
                    console.print("[bold]Cleaned up environment files:[/bold]")
                    for tool in orphaned_tools:
                        console.print(f"  • {tool}")

                if delete_directory and project_path.exists() is False:
                    console.print()
                    console.print(f"[dim]Deleted directory: {project_path}[/dim]")
            else:
                console.print()
                console.print("[bold red]✗ Failed to remove subproject[/bold red]")
                for error in result.errors:
                    console.print(f"  [red]• {error}[/red]")
                raise typer.Exit(1)

        except InvalidConfigurationError as e:
            console.print()
            console.print(f"[bold red]Error:[/bold red] {e.message}")
            raise typer.Exit(1) from e

        except MonorepoBuilderError as e:
            console.print()
            console.print(f"[bold red]Error:[/bold red] {e.message}")
            raise typer.Exit(1) from e

    except KeyboardInterrupt:
        console.print()
        console.print("[yellow]Operation cancelled by user.[/yellow]")
        raise typer.Exit(130) from None


@app.command(name="list-tools")
def list_tools(
    template: Annotated[
        str,
        typer.Argument(
            help="Template name to list tools for.",
        ),
    ],
    templates_dir: Annotated[
        Optional[Path],
        typer.Option(
            "--templates-dir",
            "-t",
            help="Path to templates directory (auto-detected if not specified).",
        ),
    ] = None,
    output_format: Annotated[
        str,
        typer.Option(
            "--format",
            "-f",
            help="Output format: table, json.",
        ),
    ] = "table",
) -> None:
    """List required tools for a template.

    Shows all tools (with version requirements) that a template needs,
    extracted from cookiecutter.json version variables and template-meta.toml.
    """
    import json

    from monorepo_builder.tools import ToolDiscovery

    try:
        discovery = TemplateDiscovery(templates_dir)
    except FileNotFoundError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1) from e

    # Check if template exists
    template_info = discovery.get_template_info(template)
    if template_info is None:
        console.print(f"[red]Error:[/red] Template '{template}' not found.")
        console.print()
        console.print("[bold]Available templates:[/bold]")
        for t in discovery.discover_templates():
            console.print(f"  • {t.name}")
        raise typer.Exit(1)

    # Get tool requirements
    tool_discovery = ToolDiscovery()
    tools = tool_discovery.get_template_tools(template, discovery.templates_dir)

    if output_format == "json":
        output = [
            {
                "name": t.name,
                "version_constraint": t.version_constraint,
                "description": t.description,
            }
            for t in tools
        ]
        console.print(json.dumps(output, indent=2))
    else:
        if not tools:
            console.print(f"[yellow]No tool requirements found for template '{template}'.[/yellow]")
            raise typer.Exit(0)

        console.print(f"[bold blue]Tools Required by '{template}'[/bold blue]")
        console.print()

        table = Table(show_header=True, header_style="bold")
        table.add_column("Tool", style="cyan")
        table.add_column("Constraint", style="yellow")
        table.add_column("Description", style="dim")

        for tool in tools:
            table.add_row(
                tool.name,
                tool.version_constraint or "any",
                tool.description,
            )

        console.print(table)
        console.print()
        console.print(f"[dim]Total: {len(tools)} tools[/dim]")


@app.command(name="list-versions")
def list_versions(
    tool: Annotated[
        str,
        typer.Argument(
            help="Tool name (e.g., python, gcc, node-js).",
        ),
    ],
    template: Annotated[
        Optional[str],
        typer.Option(
            "--template",
            help="Filter by template requirements.",
        ),
    ] = None,
    constraint: Annotated[
        Optional[str],
        typer.Option(
            "--constraint",
            "-c",
            help="Version constraint (e.g., '>=3.12').",
        ),
    ] = None,
    source: Annotated[
        Optional[str],
        typer.Option(
            "--source",
            help="Filter by source (e.g., system_path, spack_installed, mise).",
        ),
    ] = None,
    installed_only: Annotated[
        bool,
        typer.Option(
            "--installed-only",
            help="Show only installed versions.",
        ),
    ] = False,
    output_format: Annotated[
        str,
        typer.Option(
            "--format",
            "-f",
            help="Output format: table, json.",
        ),
    ] = "table",
    limit: Annotated[
        int,
        typer.Option(
            "--limit",
            "-n",
            help="Maximum versions to show.",
        ),
    ] = 20,
    templates_dir: Annotated[
        Optional[Path],
        typer.Option(
            "--templates-dir",
            "-t",
            help="Path to templates directory (for --template filter).",
        ),
    ] = None,
) -> None:
    """List compatible versions for a tool.

    Shows available versions from various sources (system PATH, Spack, mise, etc.).
    Use --constraint to filter by version requirements.
    """
    import json

    from monorepo_builder.tools import ToolDiscovery

    tool_discovery = ToolDiscovery()

    # If template is specified, get constraint from template
    effective_constraint = constraint
    if template and not constraint:
        try:
            discovery = TemplateDiscovery(templates_dir)
            tools = tool_discovery.get_template_tools(template, discovery.templates_dir)
            for t in tools:
                if t.name == tool:
                    effective_constraint = t.version_constraint
                    break
        except FileNotFoundError:
            pass  # Ignore, use no constraint

    versions = tool_discovery.get_available_versions(
        tool_name=tool,
        constraint=effective_constraint,
        source_filter=source,
        installed_only=installed_only,
        limit=limit,
    )

    if output_format == "json":
        output = [
            {
                "version": v.version,
                "source": v.source,
                "path": v.path,
                "is_installed": v.is_installed,
            }
            for v in versions
        ]
        console.print(json.dumps(output, indent=2))
    else:
        if not versions:
            msg = f"[yellow]No versions found for '{tool}'"
            if effective_constraint:
                msg += f" matching constraint '{effective_constraint}'"
            msg += ".[/yellow]"
            console.print(msg)
            console.print()
            console.print("[dim]Tip: Make sure spack-version-discovery is available.[/dim]")
            raise typer.Exit(0)

        title = f"Available Versions: {tool}"
        if effective_constraint:
            title += f" ({effective_constraint})"
        console.print(f"[bold blue]{title}[/bold blue]")
        console.print()

        table = Table(show_header=True, header_style="bold")
        table.add_column("Version", style="cyan")
        table.add_column("Source", style="blue")
        table.add_column("Installed", style="green")
        table.add_column("Path", style="dim")

        for v in versions:
            table.add_row(
                v.version,
                v.source,
                "✓" if v.is_installed else "",
                v.path or "",
            )

        console.print(table)
        console.print()
        console.print(f"[dim]Total: {len(versions)} versions[/dim]")


@app.command(name="list-args")
def list_args(
    template: Annotated[
        str,
        typer.Argument(
            help="Template name to list arguments for.",
        ),
    ],
    templates_dir: Annotated[
        Optional[Path],
        typer.Option(
            "--templates-dir",
            "-t",
            help="Path to templates directory (auto-detected if not specified).",
        ),
    ] = None,
    include_private: Annotated[
        bool,
        typer.Option(
            "--include-private",
            help="Include private variables (prefixed with _).",
        ),
    ] = False,
    output_format: Annotated[
        str,
        typer.Option(
            "--format",
            "-f",
            help="Output format: table, json.",
        ),
    ] = "table",
) -> None:
    """List cookiecutter arguments for a template.

    Shows all configurable arguments that can be passed to the template,
    along with their default values and descriptions.
    """
    import json

    from monorepo_builder.tools import TemplateRequirements

    try:
        discovery = TemplateDiscovery(templates_dir)
    except FileNotFoundError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1) from e

    # Check if template exists
    template_info = discovery.get_template_info(template)
    if template_info is None:
        console.print(f"[red]Error:[/red] Template '{template}' not found.")
        console.print()
        console.print("[bold]Available templates:[/bold]")
        for t in discovery.discover_templates():
            console.print(f"  • {t.name}")
        raise typer.Exit(1)

    requirements = TemplateRequirements(discovery.templates_dir)
    arguments = requirements.get_arguments(template, include_private=include_private)

    if output_format == "json":
        output = [
            {
                "name": arg.name,
                "default_value": arg.default_value,
                "description": arg.description,
                "is_private": arg.is_private,
            }
            for arg in arguments
        ]
        console.print(json.dumps(output, indent=2))
    else:
        if not arguments:
            msg = f"[yellow]No arguments found for template '{template}'"
            if not include_private:
                msg += " (use --include-private to see private variables)"
            msg += ".[/yellow]"
            console.print(msg)
            raise typer.Exit(0)

        title = f"Arguments for '{template}'"
        if include_private:
            title += " (including private)"
        console.print(f"[bold blue]{title}[/bold blue]")
        console.print()

        table = Table(show_header=True, header_style="bold")
        table.add_column("Argument", style="cyan")
        table.add_column("Default", style="yellow")
        table.add_column("Description", style="dim")
        if include_private:
            table.add_column("Private", style="magenta")

        for arg in arguments:
            # Format default value
            if isinstance(arg.default_value, list):
                default_display = f"[{', '.join(str(v) for v in arg.default_value)}]"
            elif isinstance(arg.default_value, bool):
                default_display = "true" if arg.default_value else "false"
            else:
                default_display = str(arg.default_value)

            # Truncate long defaults
            if len(default_display) > 40:
                default_display = default_display[:37] + "..."

            if include_private:
                table.add_row(
                    arg.name,
                    default_display,
                    arg.description,
                    "✓" if arg.is_private else "",
                )
            else:
                table.add_row(
                    arg.name,
                    default_display,
                    arg.description,
                )

        console.print(table)
        console.print()
        public_count = len([a for a in arguments if not a.is_private])
        private_count = len([a for a in arguments if a.is_private])
        if include_private:
            console.print(
                f"[dim]Total: {len(arguments)} arguments "
                f"({public_count} public, {private_count} private)[/dim]"
            )
        else:
            console.print(f"[dim]Total: {len(arguments)} public arguments[/dim]")


@app.command()
def init(
    directory: Annotated[
        Path,
        typer.Argument(
            help="Path to create the monorepo (must not exist unless --force is used).",
        ),
    ],
    name: Annotated[
        Optional[str],
        typer.Option(
            "--name",
            "-n",
            help="Monorepo name (defaults to directory name).",
        ),
    ] = None,
    python_version: Annotated[
        str,
        typer.Option(
            "--python-version",
            help="Python version to use.",
        ),
    ] = "3.12",
    use_spack: Annotated[
        bool,
        typer.Option(
            "--use-spack",
            help="Enable Spack for environment management.",
        ),
    ] = False,
    use_mise: Annotated[
        bool,
        typer.Option(
            "--use-mise",
            help="Enable mise for environment management.",
        ),
    ] = True,
    templates_dir: Annotated[
        Optional[Path],
        typer.Option(
            "--templates-dir",
            "-t",
            help="Path to templates directory.",
        ),
    ] = None,
    force: Annotated[
        bool,
        typer.Option(
            "--force",
            "-f",
            help="Overwrite if directory exists.",
        ),
    ] = False,
) -> None:
    """Initialize an empty monorepo structure.

    Creates a new monorepo directory with all the necessary root files
    (justfile, .pre-commit-config.yaml, .gitignore, .editorconfig,
    .monorepo.yaml, README.md) but no subprojects.

    Use 'monorepo-builder add' or 'monorepo-builder add-project' to add
    subprojects after initialization.
    """
    from monorepo_builder.noninteractive import NonInteractiveCommands

    console.print("[bold blue]Monorepo Builder - Initialize[/bold blue]")
    console.print()

    try:
        commands = NonInteractiveCommands(console=console)
        monorepo_path = commands.init_monorepo(
            directory=directory,
            name=name,
            python_version=python_version,
            use_spack=use_spack,
            use_mise=use_mise,
            templates_dir=templates_dir,
            force=force,
        )

        console.print()
        console.print("[bold green]✓ Monorepo initialized successfully![/bold green]")
        console.print()
        console.print(f"Location: [bold]{monorepo_path}[/bold]")
        console.print()
        console.print("[bold]Generated files:[/bold]")
        console.print("  • justfile")
        console.print("  • .pre-commit-config.yaml")
        console.print("  • .gitignore")
        console.print("  • .editorconfig")
        console.print("  • .monorepo.yaml")
        console.print("  • scripts/common.just")
        console.print("  • README.md")
        console.print()
        console.print("[dim]Next steps:[/dim]")
        console.print(f"  cd {monorepo_path}")
        console.print("  git init")
        console.print("  monorepo-builder add  # Add subprojects interactively")
        console.print("  # or: monorepo-builder add-project --template <template> --name <name>")

    except InvalidConfigurationError as e:
        console.print()
        console.print(f"[bold red]Error:[/bold red] {e.message}")
        raise typer.Exit(1) from e

    except MonorepoBuilderError as e:
        console.print()
        console.print(f"[bold red]Error:[/bold red] {e.message}")
        raise typer.Exit(1) from e

    except KeyboardInterrupt:
        console.print()
        console.print("[yellow]Operation cancelled by user.[/yellow]")
        raise typer.Exit(130) from None


@app.command(name="add-project")
def add_project(
    monorepo_dir: Annotated[
        Path,
        typer.Argument(
            help="Path to the existing monorepo directory.",
        ),
    ],
    template: Annotated[
        Optional[str],
        typer.Option(
            "--template",
            "-T",
            help="Template name (required unless --config is provided).",
        ),
    ] = None,
    name: Annotated[
        Optional[str],
        typer.Option(
            "--name",
            "-n",
            help="Subproject name (required unless --config is provided).",
        ),
    ] = None,
    path: Annotated[
        Optional[str],
        typer.Option(
            "--path",
            "-p",
            help="Subproject path within the monorepo (defaults to name).",
        ),
    ] = None,
    arg: Annotated[
        Optional[list[str]],
        typer.Option(
            "--arg",
            help="Template argument in KEY=VALUE format (repeatable).",
        ),
    ] = None,
    tool_version: Annotated[
        Optional[list[str]],
        typer.Option(
            "--tool-version",
            help="Tool version in TOOL=VERSION format (repeatable).",
        ),
    ] = None,
    tool_source: Annotated[
        Optional[list[str]],
        typer.Option(
            "--tool-source",
            help="Tool source preference in TOOL=SOURCE format (repeatable).",
        ),
    ] = None,
    config: Annotated[
        Optional[Path],
        typer.Option(
            "--config",
            "-c",
            help="TOML configuration file for this subproject.",
        ),
    ] = None,
    run_update_prek: Annotated[
        bool,
        typer.Option(
            "--run-update-prek",
            help="Run 'just update-prek' after generation.",
        ),
    ] = False,
    run_validate: Annotated[
        bool,
        typer.Option(
            "--run-validate",
            help="Run 'just validate' after generation.",
        ),
    ] = False,
    no_hooks: Annotated[
        bool,
        typer.Option(
            "--no-hooks",
            help="Skip cookiecutter hooks.",
        ),
    ] = False,
    depends_on: Annotated[
        Optional[list[str]],
        typer.Option(
            "--depends-on",
            help="Dependency on another subproject (repeatable).",
        ),
    ] = None,
    templates_dir: Annotated[
        Optional[Path],
        typer.Option(
            "--templates-dir",
            "-t",
            help="Path to templates directory.",
        ),
    ] = None,
) -> None:
    """Add a subproject to an existing monorepo non-interactively.

    This command adds a new subproject using command-line arguments or a
    configuration file, without interactive prompts.

    Examples:
        # Add using CLI arguments
        monorepo-builder add-project ./my-monorepo \\
            --template simple-python-1 \\
            --name my-lib \\
            --arg project_description="My library"

        # Add using a config file
        monorepo-builder add-project ./my-monorepo --config subproject.toml

        # Add with dependencies
        monorepo-builder add-project ./my-monorepo \\
            --template simple-python-1 \\
            --name my-app \\
            --depends-on my-lib
    """
    from monorepo_builder.noninteractive import NonInteractiveCommands

    console.print("[bold blue]Monorepo Builder - Add Project (Non-Interactive)[/bold blue]")
    console.print()

    try:
        # Parse KEY=VALUE arguments
        parsed_args = _parse_key_value_list(arg or [])
        parsed_tool_versions = _parse_key_value_list(tool_version or [])
        parsed_tool_sources = _parse_key_value_list(tool_source or [])

        commands = NonInteractiveCommands(console=console)
        subproject_path = commands.add_project(
            monorepo_dir=monorepo_dir,
            template=template,
            name=name,
            path=path,
            args=parsed_args,
            tool_versions=parsed_tool_versions,
            tool_sources=parsed_tool_sources,
            run_update_prek=run_update_prek,
            run_validate=run_validate,
            no_hooks=no_hooks,
            dependencies=depends_on or [],
            templates_dir=templates_dir,
            config_file=config,
        )

        console.print()
        console.print("[bold green]✓ Subproject added successfully![/bold green]")
        console.print()
        console.print(f"Location: [bold]{subproject_path}[/bold]")
        console.print()
        console.print("[dim]Next steps:[/dim]")
        console.print(f"  cd {monorepo_dir}")
        if name:
            console.print(f"  just {name}::setup")

    except InvalidConfigurationError as e:
        console.print()
        console.print(f"[bold red]Error:[/bold red] {e.message}")
        raise typer.Exit(1) from e

    except MonorepoNotFoundError as e:
        console.print()
        console.print(f"[bold red]Error:[/bold red] '{e.path}' is not a valid monorepo.")
        console.print("[dim]A valid monorepo must contain a .monorepo.yaml file.[/dim]")
        console.print()
        console.print("To create a new monorepo, use: [bold]monorepo-builder init[/bold]")
        raise typer.Exit(1) from e

    except MonorepoBuilderError as e:
        console.print()
        console.print(f"[bold red]Error:[/bold red] {e.message}")
        raise typer.Exit(1) from e

    except KeyboardInterrupt:
        console.print()
        console.print("[yellow]Operation cancelled by user.[/yellow]")
        raise typer.Exit(130) from None


@app.command()
def build(
    config_file: Annotated[
        Path,
        typer.Argument(
            help="Path to the monorepo configuration file (TOML).",
        ),
    ],
    output: Annotated[
        Optional[Path],
        typer.Option(
            "--output",
            "-o",
            help="Output directory (overrides config file setting).",
        ),
    ] = None,
    templates_dir: Annotated[
        Optional[Path],
        typer.Option(
            "--templates-dir",
            "-t",
            help="Templates directory (overrides config file setting).",
        ),
    ] = None,
    force: Annotated[
        bool,
        typer.Option(
            "--force",
            "-f",
            help="Overwrite existing directory.",
        ),
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option(
            "--dry-run",
            help="Show what would be created without creating.",
        ),
    ] = False,
) -> None:
    """Build a complete monorepo from a configuration file.

    This command reads a TOML configuration file that describes the entire
    monorepo structure including all subprojects, their dependencies, and
    tool requirements. It then creates the monorepo with all subprojects
    in the correct dependency order.

    Example configuration file (monorepo.toml):

        [monorepo]
        name = "my-monorepo"
        output_directory = "/path/to/output"

        [environment]
        python_version = "3.12"
        use_mise = true

        [[subproject]]
        template = "simple-python-1"
        name = "core-lib"

        [[subproject]]
        template = "simple-python-1"
        name = "api-service"
        dependencies = ["core-lib"]

    Examples:
        # Build from config file
        monorepo-builder build monorepo.toml

        # Build with custom output directory
        monorepo-builder build monorepo.toml --output /tmp/my-monorepo

        # Preview what would be created
        monorepo-builder build monorepo.toml --dry-run
    """
    from monorepo_builder.noninteractive import (
        ConfigParseError,
        ConfigParser,
        NonInteractiveCommands,
    )

    console.print("[bold blue]Monorepo Builder - Build from Configuration[/bold blue]")
    console.print()

    try:
        # Parse configuration file
        parser = ConfigParser()
        try:
            config = parser.parse_monorepo_config(config_file)
        except ConfigParseError as e:
            console.print(f"[bold red]Configuration error:[/bold red] {e.message}")
            if e.errors:
                for error in e.errors:
                    console.print(f"  [red]• {error}[/red]")
            raise typer.Exit(1) from e

        # Build the monorepo
        commands = NonInteractiveCommands(console=console)
        result = commands.build_monorepo(
            config=config,
            output_dir=output,
            templates_dir=templates_dir,
            force=force,
            dry_run=dry_run,
        )

        if dry_run:
            # Dry run output is handled by build_monorepo
            raise typer.Exit(0)

        console.print()
        if result.success:
            console.print("[bold green]✓ Monorepo built successfully![/bold green]")
            console.print()
            console.print(f"Location: [bold]{result.monorepo_path}[/bold]")
            console.print()
            console.print(f"[bold]Subprojects created ({len(result.subprojects_created)}):[/bold]")
            for name in result.subprojects_created:
                console.print(f"  • [green]{name}[/green]")
            console.print()
            console.print("[dim]Next steps:[/dim]")
            console.print(f"  cd {result.monorepo_path}")
            console.print("  git init")
            console.print("  just setup")
        else:
            console.print("[bold red]✗ Monorepo build failed[/bold red]")
            console.print()
            if result.subprojects_created:
                console.print(
                    f"[bold]Subprojects created ({len(result.subprojects_created)}):[/bold]"
                )
                for name in result.subprojects_created:
                    console.print(f"  • [green]{name}[/green]")
            if result.subprojects_failed:
                console.print(
                    f"[bold]Subprojects failed ({len(result.subprojects_failed)}):[/bold]"
                )
                for name in result.subprojects_failed:
                    console.print(f"  • [red]{name}[/red]")
            if result.errors:
                console.print()
                console.print("[bold]Errors:[/bold]")
                for error in result.errors:
                    console.print(f"  [red]• {error}[/red]")
            raise typer.Exit(1)

    except InvalidConfigurationError as e:
        console.print()
        console.print(f"[bold red]Error:[/bold red] {e.message}")
        raise typer.Exit(1) from e

    except MonorepoBuilderError as e:
        console.print()
        console.print(f"[bold red]Error:[/bold red] {e.message}")
        raise typer.Exit(1) from e

    except KeyboardInterrupt:
        console.print()
        console.print("[yellow]Operation cancelled by user.[/yellow]")
        raise typer.Exit(130) from None


def _parse_key_value_list(items: list[str]) -> dict[str, str]:
    """Parse a list of KEY=VALUE strings into a dictionary."""
    result: dict[str, str] = {}
    for item in items:
        if "=" not in item:
            raise InvalidConfigurationError(
                f"Invalid format: '{item}'. Expected KEY=VALUE.",
                field="argument",
                value=item,
            )
        key, value = item.split("=", 1)
        result[key.strip()] = value.strip()
    return result


if __name__ == "__main__":
    app()
