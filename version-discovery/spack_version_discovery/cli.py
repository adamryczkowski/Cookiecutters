"""Command-line interface for spack-version-discovery."""

import asyncio
from pathlib import Path
from typing import Annotated

import typer
from packaging.version import Version
from rich.console import Console
from rich.table import Table

from spack_version_discovery import __version__
from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.service import VersionDiscoveryService


def normalize_version_string(version_str: str) -> str:
    """Normalize version string for parsing.

    Handles special cases like OpenJDK versions (e.g., 21.0.3_9 -> 21.0.3.9)
    where underscores are used as separators.
    """
    # Replace underscores with dots for OpenJDK-style versions
    return version_str.replace("_", ".")


def version_sort_key(v: VersionInfo) -> tuple[bool, int, Version]:
    """Sort key for versions: installed first, then by priority, then by version.

    Returns a tuple where:
    - First element: True for installed (True > False, so installed first when reversed)
    - Second element: priority (higher priority first when reversed)
    - Third element: parsed version (higher version first when reversed)
    """
    try:
        # Normalize version string to handle special formats like OpenJDK (21.0.3_9)
        normalized = normalize_version_string(v.version)
        parsed_version = Version(normalized)
    except Exception:
        # Fallback for unparseable versions
        parsed_version = Version("0.0.0")
    # When sorted with reverse=True:
    # - Installed (True) comes before not installed (False) because True > False
    # - Higher priority comes first
    # - Higher version comes first
    return (v.is_installed, v.priority, parsed_version)


def filter_latest_patch_versions(versions: list[VersionInfo]) -> list[VersionInfo]:
    """Filter versions to keep only the latest patch for each (major, minor) pair.

    For spack_repository versions, only keep the highest patch version for each
    (major, minor) combination. Also excludes repository versions if a higher or
    equal patch version is already installed via Spack. Other sources are kept as-is.

    Note: We only exclude repository versions if there's a spack_installed version
    with higher or equal patch. System path versions don't count because users may
    want to install a Spack-managed version even if they have a system version.

    Args:
        versions: List of version infos

    Returns:
        Filtered list with only latest patch versions for spack_repository
    """
    # First, collect spack_installed versions and find the highest patch for each (major, minor)
    # Only track spack_installed versions, not system_path versions
    spack_installed_versions: set[str] = set()
    spack_installed_by_minor: dict[tuple[int, int], Version] = {}

    for v in versions:
        if v.source == VersionSource.SPACK_INSTALLED:
            spack_installed_versions.add(v.version)
            try:
                normalized = normalize_version_string(v.version)
                parsed = Version(normalized)
                major_minor = (parsed.major, parsed.minor)
                if major_minor not in spack_installed_by_minor or parsed > spack_installed_by_minor[major_minor]:
                    spack_installed_by_minor[major_minor] = parsed
            except Exception:
                pass

    result = []
    seen_minor_versions: dict[tuple[int, int], VersionInfo] = {}

    for v in versions:
        # Keep all non-repository versions
        if v.source != VersionSource.SPACK_REPOSITORY:
            result.append(v)
            continue

        # For repository versions, check if we should include it
        try:
            normalized = normalize_version_string(v.version)
            parsed = Version(normalized)
            major_minor = (parsed.major, parsed.minor)

            # Skip if this exact version is already installed via Spack
            if v.version in spack_installed_versions:
                continue

            # Skip if there's a spack_installed version with higher or equal patch for this (major, minor)
            if major_minor in spack_installed_by_minor and parsed <= spack_installed_by_minor[major_minor]:
                continue

            # Track the latest patch for each (major, minor)
            if major_minor not in seen_minor_versions:
                seen_minor_versions[major_minor] = v
            else:
                # Compare and keep the higher patch version
                existing = seen_minor_versions[major_minor]
                existing_normalized = normalize_version_string(existing.version)
                existing_parsed = Version(existing_normalized)
                if parsed > existing_parsed:
                    seen_minor_versions[major_minor] = v
        except Exception:
            # If version can't be parsed, include it anyway
            result.append(v)

    # Add the filtered repository versions
    result.extend(seen_minor_versions.values())

    return result

app = typer.Typer(
    name="spack-version-discovery",
    help="Discover and select tool versions from Spack and system PATH.",
    add_completion=False,
)
console = Console()
# Console for interactive output that should go to stderr (for piping)
stderr_console = Console(stderr=True)


def version_callback(value: bool) -> None:
    """Show version and exit."""
    if value:
        console.print(f"spack-version-discovery {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            "-V",
            help="Show version and exit.",
            callback=version_callback,
            is_eager=True,
        ),
    ] = False,
) -> None:
    """Spack Version Discovery - Discover tool versions from multiple sources."""
    pass


@app.command()
def discover(
    metafile: Annotated[
        Path,
        typer.Argument(
            help="Path to the template metafile (TOML format).",
            exists=True,
            file_okay=True,
            dir_okay=False,
            readable=True,
        ),
    ],
    verbose: Annotated[
        bool,
        typer.Option("--verbose", "-v", help="Show verbose output."),
    ] = False,
    show_all: Annotated[
        bool,
        typer.Option("--all", "-a", help="Show all available versions."),
    ] = False,
) -> None:
    """Discover versions for all tools in a template metafile."""
    service = VersionDiscoveryService()

    with console.status("[bold green]Discovering versions..."):
        report = asyncio.run(service.process_metafile(metafile))

    # Display results
    table = Table(title=f"Version Discovery Report: {metafile.name}")
    table.add_column("Tool", style="cyan")
    table.add_column("Constraint", style="yellow")
    table.add_column("Selected", style="green")
    table.add_column("Source", style="blue")
    table.add_column("Alternatives", style="dim")
    table.add_column("Status", style="magenta")

    for name, result in report.results.items():
        constraint = result.requirement.version_constraint or "any"
        if result.selected:
            selected = result.selected.version
            source = result.selected.source.value
            status = "✓" if result.is_satisfied else "✗"
            # Show alternative versions (installed ones first, then by version descending)
            alternatives = []
            sorted_versions = sorted(
                result.versions,
                key=version_sort_key,
                reverse=True,  # Reverse to get highest versions first
            )
            for v in sorted_versions:
                if v != result.selected:
                    if v.is_installed:
                        alternatives.append(f"{v.version} ({v.source.value}) [installed]")
                    else:
                        alternatives.append(f"{v.version} ({v.source.value})")
            # Show first 3 alternatives by default
            if alternatives:
                if len(alternatives) > 3 and not show_all:
                    alt_str = ", ".join(alternatives[:3]) + f" (+{len(alternatives) - 3} more)"
                else:
                    alt_str = ", ".join(alternatives[:10] if not show_all else alternatives)
            else:
                alt_str = "-"
        else:
            selected = "-"
            source = "-"
            alt_str = "-"
            status = "✗" if result.requirement.required else "○"

        table.add_row(name, constraint, selected, source, alt_str, status)

    console.print(table)

    if verbose:
        console.print("\n[bold]Detailed Results:[/bold]")
        for name, result in report.results.items():
            console.print(f"\n[cyan]{name}[/cyan]:")
            if result.versions:
                for v in sorted(result.versions, key=lambda x: -x.priority):
                    marker = "→" if v == result.selected else " "
                    console.print(
                        f"  {marker} {v.version} ({v.source.value})"
                        f"{' [installed]' if v.is_installed else ''}"
                    )
            else:
                console.print("  No versions found")

    if not report.all_satisfied:
        console.print(
            f"\n[red]Unsatisfied requirements: {', '.join(report.unsatisfied_requirements)}[/red]"
        )
        raise typer.Exit(1)


@app.command()
def show(
    tool: Annotated[
        str,
        typer.Argument(help="Tool name to show versions for."),
    ],
    constraint: Annotated[
        str,
        typer.Option("--constraint", "-c", help="Version constraint to filter by."),
    ] = "",
    limit: Annotated[
        int,
        typer.Option("--limit", "-n", help="Maximum number of versions to show."),
    ] = 20,
) -> None:
    """Show available versions for a specific tool."""
    service = VersionDiscoveryService()
    requirement = ToolRequirement(name=tool, version_constraint=constraint)

    with console.status(f"[bold green]Discovering versions for {tool}..."):
        versions = asyncio.run(service.discover_versions(requirement))

    if constraint:
        versions = service.selector.filter_by_constraint(versions, constraint)

    # Sort by priority and version
    versions = sorted(versions, key=lambda v: (-v.priority, v.version), reverse=False)

    if limit > 0:
        versions = versions[:limit]

    table = Table(title=f"Available Versions: {tool}")
    table.add_column("Version", style="cyan")
    table.add_column("Source", style="blue")
    table.add_column("Installed", style="green")
    table.add_column("Priority", style="yellow")

    for v in versions:
        table.add_row(
            v.version,
            v.source.value,
            "✓" if v.is_installed else "",
            str(v.priority),
        )

    console.print(table)
    console.print(f"\nTotal: {len(versions)} versions")


@app.command()
def sources() -> None:
    """Show available version sources."""
    service = VersionDiscoveryService()

    with console.status("[bold green]Checking sources..."):
        available = asyncio.run(service.get_available_sources())

    table = Table(title="Version Sources")
    table.add_column("Source", style="cyan")
    table.add_column("Type", style="blue")
    table.add_column("Priority", style="yellow")
    table.add_column("Available", style="green")

    for source in service.sources:
        is_available = source in available
        table.add_row(
            source.__class__.__name__,
            source.source_type.value,
            str(source.priority),
            "✓" if is_available else "✗",
        )

    console.print(table)


@app.command()
def select(
    tool: Annotated[
        str,
        typer.Argument(help="Tool name to select version for."),
    ],
    constraint: Annotated[
        str,
        typer.Option("--constraint", "-c", help="Version constraint to filter by."),
    ] = "",
    allow_install: Annotated[
        bool,
        typer.Option("--allow-install", "-i", help="Allow selecting versions that need installation."),
    ] = True,
) -> None:
    """Interactively select a tool version.

    Outputs the selected version in format: path:source:version
    This can be parsed by shell scripts. All interactive output goes to stderr
    so that stdout can be piped/captured.
    """
    import sys

    service = VersionDiscoveryService()
    requirement = ToolRequirement(name=tool, version_constraint=constraint)

    with stderr_console.status(f"[bold green]Discovering {tool} versions..."):
        versions = asyncio.run(service.discover_versions(requirement))

    if constraint:
        versions = service.selector.filter_by_constraint(versions, constraint)

    if not versions:
        stderr_console.print(f"[red]No {tool} versions found matching constraint '{constraint}'[/red]")
        raise typer.Exit(1)

    # Filter to only show latest patch version for each (major, minor) from spack_repository
    versions = filter_latest_patch_versions(versions)

    # Sort: installed first, then by priority, then by version descending
    versions = sorted(versions, key=version_sort_key, reverse=True)

    # Filter to only installed versions if not allowing install
    if not allow_install:
        versions = [v for v in versions if v.is_installed]
        if not versions:
            stderr_console.print(f"[red]No installed {tool} versions found. Use --allow-install to see installable versions.[/red]")
            raise typer.Exit(1)

    # Build menu options (output to stderr for piping)
    stderr_console.print(f"\n[bold]Available {tool} versions:[/bold]\n")
    for i, v in enumerate(versions[:20], 1):  # Limit to 20 options
        installed_marker = "[green]✓ installed[/green]" if v.is_installed else "[dim](can be installed)[/dim]"
        path_info = f" @ {v.path}" if v.path else ""
        stderr_console.print(f"  \\[{i}] {v.version} ({v.source.value}) {installed_marker}{path_info}")

    if len(versions) > 20:
        stderr_console.print(f"\n  [dim]... and {len(versions) - 20} more versions[/dim]")

    stderr_console.print(f"\n  [0] Cancel\n")

    # Get user selection (prompt to stderr, read from stdin)
    while True:
        try:
            # Write prompt to stderr
            sys.stderr.write("Select option [1]: ")
            sys.stderr.flush()
            # Read from stdin
            choice = sys.stdin.readline().strip()
            if not choice:
                choice = "1"
            choice_num = int(choice)
            if choice_num == 0:
                stderr_console.print("[yellow]Cancelled[/yellow]")
                raise typer.Exit(0)
            if 1 <= choice_num <= min(20, len(versions)):
                selected = versions[choice_num - 1]
                break
            stderr_console.print(f"[red]Please enter a number between 0 and {min(20, len(versions))}[/red]")
        except ValueError:
            stderr_console.print("[red]Please enter a valid number[/red]")

    # Output in parseable format: path:source:version
    # Use empty string for path if not available (will be installed via Spack)
    path = str(selected.path) if selected.path else ""
    source = selected.source.value

    # For spack_repository, indicate it needs installation
    if selected.source.value == "spack_repository":
        source = "spack-install"

    # Print to stderr for human-readable output
    stderr_console.print(f"\n[green]Selected:[/green] {selected.version} from {source}", highlight=False)
    if path:
        stderr_console.print(f"[green]Path:[/green] {path}", highlight=False)

    # Print to stdout in parseable format (for shell scripts)
    print(f"{path}:{source}:{selected.version}")


@app.command()
def check(
    tool: Annotated[
        str,
        typer.Argument(help="Tool name to check."),
    ],
    constraint: Annotated[
        str,
        typer.Option("--constraint", "-c", help="Version constraint to satisfy."),
    ] = "",
) -> None:
    """Check if a tool version requirement can be satisfied."""
    service = VersionDiscoveryService()
    requirement = ToolRequirement(name=tool, version_constraint=constraint)

    with console.status(f"[bold green]Checking {tool}..."):
        result = asyncio.run(service.discover_and_select(requirement))

    if result.selected:
        console.print(
            f"[green]✓[/green] {tool} {constraint or 'any'}: "
            f"[cyan]{result.selected.version}[/cyan] "
            f"from [blue]{result.selected.source.value}[/blue]"
        )
        if result.selected.path:
            console.print(f"  Path: {result.selected.path}")
    else:
        console.print(
            f"[red]✗[/red] {tool} {constraint or 'any'}: "
            "No matching version found"
        )
        raise typer.Exit(1)


@app.command(name="auto-select")
def auto_select(
    tool: Annotated[
        str,
        typer.Argument(help="Tool name to auto-select version for."),
    ],
    constraint: Annotated[
        str,
        typer.Option("--constraint", "-c", help="Version constraint to filter by."),
    ] = "",
) -> None:
    """Auto-select a tool version for testing/CI purposes.

    This command implements an algorithm optimized for CI/testing:

    1. Find the most stable recent version compatible with the constraint
    2. Version matching rules:
       - gcc/llvm: major version match is enough
       - python: major.minor must match
       - other tools: prefer stable versions
    3. If a compatible version is available locally (system or spack-installed),
       use it regardless of minor version differences
    4. Otherwise, find from spack-installed + buildcache, pick the oldest
       compatible one (to minimize build time/issues)
    5. If none found, use the latest stable from spack repository

    Outputs the selected version in format: path:source:version
    This can be parsed by shell scripts. All interactive output goes to stderr.
    """
    import sys

    service = VersionDiscoveryService()
    requirement = ToolRequirement(name=tool, version_constraint=constraint)

    with stderr_console.status(f"[bold green]Auto-selecting {tool} version..."):
        versions = asyncio.run(service.discover_versions(requirement))

    if constraint:
        versions = service.selector.filter_by_constraint(versions, constraint)

    if not versions:
        stderr_console.print(f"[red]No {tool} versions found matching constraint '{constraint}'[/red]")
        raise typer.Exit(1)

    # Use the auto-select algorithm
    selected = service.selector.auto_select(versions, requirement, tool)

    if not selected:
        stderr_console.print(f"[red]Could not auto-select a {tool} version[/red]")
        raise typer.Exit(1)

    # Output in parseable format: path:source:version
    path = str(selected.path) if selected.path else ""
    source = selected.source.value

    # For spack_repository, indicate it needs installation
    if selected.source == VersionSource.SPACK_REPOSITORY:
        source = "spack-install"

    # Print to stderr for human-readable output
    stderr_console.print(f"\n[green]Auto-selected:[/green] {selected.version} from {source}", highlight=False)
    if path:
        stderr_console.print(f"[green]Path:[/green] {path}", highlight=False)

    # Print to stdout in parseable format (for shell scripts)
    print(f"{path}:{source}:{selected.version}")


if __name__ == "__main__":
    app()
