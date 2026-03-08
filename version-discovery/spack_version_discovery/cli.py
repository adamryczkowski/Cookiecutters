"""Command-line interface for spack-version-discovery."""

import os
import re
import sys
from pathlib import Path
from typing import Annotated

import typer
from packaging.version import Version
from rich.console import Console
from rich.table import Table

from spack_version_discovery import __version__
from spack_version_discovery.major_version import get_major_version
from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.service import VersionDiscoveryService
from spack_version_discovery.sorter import SortingConfig


def is_interactive() -> bool:
    """Check if running in an interactive environment.

    Returns False if:
    - CI environment variable is set
    - GITHUB_ACTIONS environment variable is set
    - GITLAB_CI environment variable is set
    - stdin is not a TTY
    - stderr is not a TTY (interactive prompts go to stderr)

    Note: We check stderr (not stdout) because the CLI is designed so that
    stdout carries parseable data (path:source:version) while stderr carries
    interactive UI. The justfile pipes stdout through `tail -1`, which would
    make stdout non-TTY even in interactive use.
    """
    # Check for CI environment variables
    if os.environ.get("CI"):
        return False
    if os.environ.get("GITHUB_ACTIONS"):
        return False
    if os.environ.get("GITLAB_CI"):
        return False

    # Check for TTY — stdin for input, stderr for interactive prompts
    return sys.stdin.isatty() and sys.stderr.isatty()


def format_version_for_output(version_str: str, tool_name: str, source: str = "") -> str:
    """Format version string based on tool's major version rules.

    For tools where only the major version matters (like protoc, gcc, node),
    truncate the version to just the major version. For tools where major.minor
    matters (like python, cmake), keep both components.

    IMPORTANT: For Spack sources (spack_installed, spack_repository, spack_buildcache),
    always preserve the full version string because Spack requires exact version
    matches for installation (e.g., cmake@=4.2.0 not cmake@=4.2).

    Args:
        version_str: Full version string (e.g., "33.1", "3.12.5")
        tool_name: Tool name for determining format rules
        source: Version source (e.g., "spack_installed", "system_path")

    Returns:
        Formatted version string
    """
    # For Spack sources, always preserve the full version
    # Spack requires exact version matches for installation
    spack_sources = {"spack_installed", "spack_repository", "spack_buildcache"}
    if source in spack_sources:
        return version_str

    # Get the major version tuple for this tool
    # Parse version into tuple of integers
    parts = re.findall(r"\d+", version_str)
    if not parts:
        return version_str

    version_tuple = tuple(int(p) for p in parts)
    major_tuple = get_major_version(tool_name, version_tuple)

    # Format the major version tuple back to a string
    if len(major_tuple) == 1:
        # Major only (e.g., protoc, gcc, node)
        return str(major_tuple[0])
    elif len(major_tuple) >= 2:
        # Major.minor (e.g., python, cmake)
        return f"{major_tuple[0]}.{major_tuple[1]}"
    else:
        return version_str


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
                if (
                    major_minor not in spack_installed_by_minor
                    or parsed > spack_installed_by_minor[major_minor]
                ):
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

            # Skip if spack_installed has higher/equal patch for this (major, minor)
            if (
                major_minor in spack_installed_by_minor
                and parsed <= spack_installed_by_minor[major_minor]
            ):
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
        report, _errors = service.process_metafile(metafile)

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
        versions, _errors = service.discover_versions(requirement)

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
        available = service.get_available_sources()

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
        typer.Option(
            "--allow-install",
            "-i",
            help="Allow selecting versions that need installation.",
        ),
    ] = True,
    blacklist: Annotated[
        list[str],
        typer.Option(
            "--blacklist",
            "-b",
            help="Exclude package manager source (repeatable).",
        ),
    ] = [],
    prefer: Annotated[
        list[str],
        typer.Option(
            "--prefer",
            "-p",
            help="Prefer package manager source (repeatable, order matters).",
        ),
    ] = [],
    all_versions: Annotated[
        bool,
        typer.Option(
            "--all-versions",
            help="Show all minor versions (disable major version filtering).",
        ),
    ] = False,
    auto: Annotated[
        bool,
        typer.Option(
            "--auto",
            help="Auto-select highest matching version (non-interactive mode).",
        ),
    ] = False,
    strict: Annotated[
        bool,
        typer.Option(
            "--strict",
            help="Fail on any source errors (for CI). Default: warn and continue.",
        ),
    ] = False,
) -> None:
    """Interactively select a tool version.

    Outputs the selected version in format: path:source:version
    This can be parsed by shell scripts. All interactive output goes to stderr
    so that stdout can be piped/captured.

    Use --blacklist to exclude sources (e.g., --blacklist spack_repository).
    Use --prefer to prioritize sources (e.g., --prefer mise --prefer pyenv).
    Use --auto to automatically select the highest matching version without prompting.
    Use --strict to fail on any source errors (useful for CI).
    """
    # Determine if we should run in non-interactive mode
    effective_auto = auto or not is_interactive()

    service = VersionDiscoveryService()
    requirement = ToolRequirement(name=tool, version_constraint=constraint)

    # Build sorting configuration from CLI options
    sorting_config = SortingConfig(
        blacklist=set(blacklist),
        preferred_sources=list(prefer),
        only_major_versions=not all_versions,
    )

    with stderr_console.status(f"[bold green]Discovering {tool} versions..."):
        versions, errors = service.discover_versions(requirement)

    # Display errors as warnings (or fail in strict mode)
    if errors:
        for error in errors:
            if strict:
                stderr_console.print(f"[red]ERROR:[/red] {error}")
            else:
                stderr_console.print(f"[yellow]WARNING:[/yellow] {error}")

        if strict:
            raise typer.Exit(code=1)

    if not versions:
        stderr_console.print(
            f"[red]No {tool} versions found matching constraint '{constraint}'[/red]"
        )
        raise typer.Exit(1)

    # Use new sorting logic with configuration
    versions = service.get_sorted_versions(versions, requirement, sorting_config)

    if not versions:
        stderr_console.print(f"[red]No {tool} versions found after filtering[/red]")
        raise typer.Exit(1)

    # Filter to only installed versions if not allowing install
    if not allow_install:
        versions = [v for v in versions if v.is_installed]
        if not versions:
            msg = f"[red]No installed {tool} versions found. "
            msg += "Use --allow-install to see installable versions.[/red]"
            stderr_console.print(msg)
            raise typer.Exit(1)

    # Auto-select mode: pick the first (highest priority) version
    if effective_auto:
        selected = versions[0]

        # Output in parseable format: path:source:version
        path = str(selected.path) if selected.path else ""
        source = selected.source.value

        # For spack_repository, indicate it needs installation
        if selected.source.value == "spack_repository":
            source = "spack-install"

        # Print to stderr for human-readable output
        stderr_console.print(
            f"[green]Auto-selected:[/green] {selected.version} from {source}",
            highlight=False,
        )
        if path:
            stderr_console.print(f"[green]Path:[/green] {path}", highlight=False)

        # Print to stdout in parseable format (for shell scripts)
        print(f"{path}:{source}:{selected.version}")
        return

    # Pagination settings
    page_size = 20
    current_page = 0
    total_pages = (len(versions) + page_size - 1) // page_size

    selected = None
    while selected is None:
        # Calculate page bounds
        start_idx = current_page * page_size
        end_idx = min(start_idx + page_size, len(versions))
        page_versions = versions[start_idx:end_idx]

        # Build menu options (output to stderr for piping)
        stderr_console.print(f"\n[bold]Available {tool} versions:[/bold]")
        if total_pages > 1:
            stderr_console.print(
                f"[dim](Page {current_page + 1} of {total_pages}, "
                f"showing {start_idx + 1}-{end_idx} of {len(versions)})[/dim]"
            )
        stderr_console.print()

        for i, v in enumerate(page_versions, 1):
            display_num = start_idx + i
            installed_marker = (
                "[green]✓ installed[/green]" if v.is_installed else "[dim](can be installed)[/dim]"
            )
            path_info = f" @ {v.path}" if v.path else ""
            stderr_console.print(
                f"  \\[{display_num}] {v.version} ({v.source.value}) {installed_marker}{path_info}"
            )

        stderr_console.print()

        # Show navigation options if there are multiple pages
        if total_pages > 1:
            nav_hints = []
            if current_page < total_pages - 1:
                nav_hints.append("'n' = next")
            if current_page > 0:
                nav_hints.append("'p' = previous")
            if nav_hints:
                stderr_console.print(f"  [dim]Navigation: {', '.join(nav_hints)}[/dim]")

        stderr_console.print("  [0] Cancel\n")

        # Get user selection (prompt to stderr, read from stdin)
        default_choice = str(start_idx + 1)
        while True:
            try:
                # Write prompt to stderr
                sys.stderr.write(f"Select option [{default_choice}]: ")
                sys.stderr.flush()
                # Read from stdin
                choice = sys.stdin.readline().strip()
                if not choice:
                    choice = default_choice

                # Handle navigation commands
                if choice.lower() == "n" and current_page < total_pages - 1:
                    current_page += 1
                    break  # Break inner loop to redraw menu
                elif choice.lower() == "p" and current_page > 0:
                    current_page -= 1
                    break  # Break inner loop to redraw menu
                elif choice == "0":
                    stderr_console.print("[yellow]Cancelled[/yellow]")
                    raise typer.Exit(0)
                else:
                    choice_num = int(choice)
                    if 1 <= choice_num <= len(versions):
                        selected = versions[choice_num - 1]
                        break  # Break inner loop with selection
                    stderr_console.print(
                        f"[red]Please enter a number between 1 and {len(versions)}, "
                        "or 'n'/'p' for navigation[/red]"
                    )
            except ValueError:
                stderr_console.print("[red]Please enter a valid number or 'n'/'p'[/red]")

    # Output in parseable format: path:source:version
    # Use empty string for path if not available (will be installed via Spack)
    path = str(selected.path) if selected.path else ""
    source = selected.source.value

    # For remote/repository sources, indicate they need installation
    if selected.source.value == "spack_repository":
        source = "spack-install"
    elif selected.source.value == "brew_remote":
        source = "brew-install"

    # Print to stderr for human-readable output
    stderr_console.print(
        f"\n[green]Selected:[/green] {selected.version} from {source}", highlight=False
    )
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
        result, _errors = service.discover_and_select(requirement)

    if result.selected:
        console.print(
            f"[green]✓[/green] {tool} {constraint or 'any'}: "
            f"[cyan]{result.selected.version}[/cyan] "
            f"from [blue]{result.selected.source.value}[/blue]"
        )
        if result.selected.path:
            console.print(f"  Path: {result.selected.path}")
    else:
        console.print(f"[red]✗[/red] {tool} {constraint or 'any'}: No matching version found")
        raise typer.Exit(1)


@app.command(name="find-compatible")
def find_compatible(
    tool: Annotated[
        str,
        typer.Argument(help="Tool name to find compatible version for."),
    ],
    requested_version: Annotated[
        str,
        typer.Argument(help="Requested version (e.g., '3.12', '15.2.0', '21')."),
    ],
    installed_only: Annotated[
        bool,
        typer.Option("--installed-only", "-i", help="Only check installed versions."),
    ] = True,
) -> None:
    """Find a compatible installed version for a tool.

    This command checks if a compatible version is already installed.
    Compatibility rules are tool-specific:
    - gcc/llvm/clang: major version match is enough (e.g., 21.1.4 is compatible with 21)
    - python: major.minor must match (e.g., 3.12.5 is compatible with 3.12)
    - node/openjdk: major version match is enough
    - others: major.minor must match

    Exit codes:
    - 0: Compatible version found (outputs version info)
    - 1: No compatible version found

    Output format (stdout): version:source:path
    """

    service = VersionDiscoveryService()
    requirement = ToolRequirement(name=tool, version_constraint=f">={requested_version}")

    with stderr_console.status(f"[bold green]Finding compatible {tool} version..."):
        versions, _errors = service.discover_versions(requirement)

    # Filter to installed versions only if requested
    if installed_only:
        versions = [v for v in versions if v.is_installed]

    if not versions:
        stderr_console.print(f"[red]No installed {tool} versions found[/red]")
        raise typer.Exit(1)

    # Parse requested version tuple
    requested_tuple = service.selector._version_tuple(requested_version)

    # Find compatible version using the selector's compatibility logic
    compatible = None
    for v in versions:
        v_tuple = service.selector._version_tuple(v.version)
        if service.selector._is_version_compatible(v_tuple, requested_tuple, tool):
            if compatible is None:
                compatible = v
            else:
                # Prefer higher version among compatible ones
                if service.selector._version_tuple(v.version) > service.selector._version_tuple(
                    compatible.version
                ):
                    compatible = v

    if not compatible:
        stderr_console.print(
            f"[red]No compatible {tool} version found for {requested_version}[/red]"
        )
        raise typer.Exit(1)

    # Output in parseable format
    path = str(compatible.path) if compatible.path else ""
    source = compatible.source.value

    stderr_console.print(
        f"[green]Found compatible:[/green] {compatible.version} ({source})",
        highlight=False,
    )
    if path:
        stderr_console.print(f"[green]Path:[/green] {path}", highlight=False)

    # Print to stdout in parseable format
    print(f"{compatible.version}:{source}:{path}")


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

    This command implements an algorithm optimized for CI/testing that prioritizes
    using already-available versions to minimize build time:

    Algorithm:
    1. Find the most stable recent version compatible with the constraint
    2. Compatibility rules are tool-specific:
       - gcc/llvm/clang: major version match is enough (e.g., 21.x matches 21)
       - python: major.minor must match (e.g., 3.12.x matches 3.12)
       - node/openjdk: major version match is enough
       - cmake/ninja/ruby: major.minor must match
       - others: major.minor must match (default)
    3. If a compatible version is available locally (system_path or spack_installed),
       use it regardless of minor/patch version differences
    4. Otherwise, find from spack_installed + buildcache combined, pick the newest
       compatible one (quick install without building)
    5. If none found, use the latest stable from spack_repository (requires build)

    This algorithm is different from the interactive selection which shows all
    versions sorted by preference for user choice.

    Outputs the selected version in format: path:source:version
    This can be parsed by shell scripts. All interactive output goes to stderr.
    """

    service = VersionDiscoveryService()
    requirement = ToolRequirement(name=tool, version_constraint=constraint)

    with stderr_console.status(f"[bold green]Auto-selecting {tool} version..."):
        versions, _errors = service.discover_versions(requirement)

    if constraint:
        versions = service.selector.filter_by_constraint(versions, constraint)

    if not versions:
        stderr_console.print(
            f"[red]No {tool} versions found matching constraint '{constraint}'[/red]"
        )
        raise typer.Exit(1)

    # Use the auto-select algorithm
    selected = service.selector.auto_select(versions, requirement, tool)

    if not selected:
        stderr_console.print(f"[red]Could not auto-select a {tool} version[/red]")
        raise typer.Exit(1)

    # Output in parseable format: path:source:version
    path = str(selected.path) if selected.path else ""
    source = selected.source.value

    # For remote/repository sources, indicate they need installation
    if selected.source == VersionSource.SPACK_REPOSITORY:
        source = "spack-install"
    elif selected.source == VersionSource.BREW_REMOTE:
        source = "brew-install"

    # Print to stderr for human-readable output
    stderr_console.print(
        f"\n[green]Auto-selected:[/green] {selected.version} from {source}",
        highlight=False,
    )
    if path:
        stderr_console.print(f"[green]Path:[/green] {path}", highlight=False)

    # Print to stdout in parseable format (for shell scripts)
    print(f"{path}:{source}:{selected.version}")


def _get_spack_safe_versions(tool_name: str) -> set[str]:
    """Get the set of versions that have checksums in Spack.

    Uses `spack versions --safe <package>` to get versions with checksums.
    This is critical for security - we should never install unsigned packages.

    Args:
        tool_name: The tool name (will be mapped to Spack package name)

    Returns:
        Set of version strings that have Spack checksums
    """
    import subprocess

    from spack_version_discovery.sources.spack_installed import find_spack_command

    spack_cmd = find_spack_command()
    if not spack_cmd:
        return set()

    # Map tool names to Spack package names
    name_map = {
        "protoc": "protobuf",
        "protobuf": "protobuf",
        "node": "node-js",
        "nodejs": "node-js",
    }
    package_name = name_map.get(tool_name, tool_name)

    try:
        result = subprocess.run(
            [spack_cmd, "versions", "--safe", package_name],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            return set()

        versions = set()
        for line in result.stdout.strip().split("\n"):
            line = line.strip()
            if not line or line.startswith("=") or line.startswith("Safe"):
                continue
            # Extract version (first word on line)
            parts = line.split()
            if parts and parts[0][0].isdigit():
                versions.add(parts[0])
        return versions
    except (subprocess.TimeoutExpired, OSError):
        return set()


def _is_version_in_spack_safe(version: str, safe_versions: set[str], tool_name: str) -> bool:
    """Check if a version is compatible with any Spack safe version.

    For tools where only major version matters (gcc, llvm, node, openjdk),
    we check if there's a safe version with the same major version.

    For tools where major.minor matters (python, ruby, cmake),
    we check if there's a safe version with the same major.minor.

    Args:
        version: The version to check (may be truncated like "3.4" or "21")
        safe_versions: Set of Spack safe versions
        tool_name: Tool name for compatibility rules

    Returns:
        True if the version is compatible with a Spack safe version
    """
    # Parse the version into tuple
    parts = re.findall(r"\d+", version)
    if not parts:
        return False
    version_tuple = tuple(int(p) for p in parts)

    # Tools where only major version matters
    major_only_tools = (
        "gcc",
        "llvm",
        "clang",
        "node",
        "node-js",
        "nodejs",
        "openjdk",
        "java",
        "jdk",
    )

    for safe_ver in safe_versions:
        safe_parts = re.findall(r"\d+", safe_ver)
        if not safe_parts:
            continue
        safe_tuple = tuple(int(p) for p in safe_parts)

        if tool_name in major_only_tools:
            # Major version match is enough
            if version_tuple[0] == safe_tuple[0]:
                return True
        else:
            # Major.minor must match
            if len(version_tuple) >= 2 and len(safe_tuple) >= 2:
                if version_tuple[:2] == safe_tuple[:2]:
                    return True
            elif version_tuple[0] == safe_tuple[0]:
                return True

    return False


def _find_best_spack_safe_version(
    version: str, safe_versions: set[str], tool_name: str
) -> str | None:
    """Find the best Spack safe version compatible with the requested version.

    Returns the highest patch version that matches the major.minor (or major)
    of the requested version.

    Args:
        version: The requested version (may be truncated)
        safe_versions: Set of Spack safe versions
        tool_name: Tool name for compatibility rules

    Returns:
        The best matching safe version, or None if no match
    """
    # Parse the version into tuple
    parts = re.findall(r"\d+", version)
    if not parts:
        return None
    version_tuple = tuple(int(p) for p in parts)

    # Tools where only major version matters
    major_only_tools = (
        "gcc",
        "llvm",
        "clang",
        "node",
        "node-js",
        "nodejs",
        "openjdk",
        "java",
        "jdk",
    )

    compatible = []
    for safe_ver in safe_versions:
        safe_parts = re.findall(r"\d+", safe_ver)
        if not safe_parts:
            continue
        safe_tuple = tuple(int(p) for p in safe_parts)

        if tool_name in major_only_tools:
            # Major version match is enough
            if version_tuple[0] == safe_tuple[0]:
                compatible.append((safe_tuple, safe_ver))
        else:
            # Major.minor must match
            if len(version_tuple) >= 2 and len(safe_tuple) >= 2:
                if version_tuple[:2] == safe_tuple[:2]:
                    compatible.append((safe_tuple, safe_ver))
            elif version_tuple[0] == safe_tuple[0]:
                compatible.append((safe_tuple, safe_ver))

    if not compatible:
        return None

    # Return the highest compatible version
    compatible.sort(reverse=True)
    return compatible[0][1]


@app.command(name="template-versions")
def template_versions(
    template_path: Annotated[
        Path,
        typer.Argument(
            help="Path to the template directory containing cookiecutter.json.",
            exists=True,
            file_okay=False,
            dir_okay=True,
            readable=True,
        ),
    ],
    output_format: Annotated[
        str,
        typer.Option(
            "--format",
            "-f",
            help="Output format: 'shell' (default), 'json', or 'full'.",
        ),
    ] = "shell",
    include_source: Annotated[
        bool,
        typer.Option(
            "--include-source",
            "-s",
            help="Include source info in shell output (always true for shell format).",
        ),
    ] = False,
) -> None:
    """Auto-select versions for all tools in a cookiecutter template.

    Reads the template's cookiecutter.json and finds the best available versions
    for all _*_version variables. Uses tool-specific compatibility rules.

    The command also reads _*_use_system variables to determine if a tool should
    prefer system PATH versions (for endpoint tools like node-js, ruby) or
    Spack-managed versions (for dependency tools like gcc, python).

    SECURITY: When a template uses Spack for environment management (as indicated
    in template-meta.toml), this command validates that selected versions have
    Spack checksums. This prevents installing unsigned packages which could be
    a security risk.

    Additionally outputs:
    - _*_source: The source of each selected version (system_path, spack_installed, etc.)
    - _use_spack: Boolean indicating whether Spack is needed for any tool

    When _use_spack=false, the generated project can skip Spack setup entirely
    and use system tools via deps/bin symlinks.

    Output formats:
    - shell: Space-separated key=value pairs for cookiecutter extra_context
    - json: JSON object with version selections
    - full: JSON object with version, source, path, and use_spack info

    Example:
        spack-version-discovery template-versions templates/simple-cpp23
        # Output: _gcc_version=15.2.0 _gcc_source=spack_installed _use_spack=true ...

        spack-version-discovery template-versions templates/slidev-presentation
        # Output: _node_version=25.2.1 _node_source=system_path _use_spack=false
    """
    import json as json_module

    try:
        import tomllib
    except ImportError:
        import tomli as tomllib  # type: ignore[import-not-found]

    cookiecutter_json = template_path / "cookiecutter.json"
    if not cookiecutter_json.exists():
        stderr_console.print(f"[red]Error: {cookiecutter_json} not found[/red]")
        raise typer.Exit(1)

    # Read cookiecutter.json
    with open(cookiecutter_json) as f:
        config = json_module.load(f)

    # Read template-meta.toml if it exists (for version constraints and environment info)
    template_meta: dict = {}
    template_meta_path = template_path / "template-meta.toml"
    if template_meta_path.exists():
        with open(template_meta_path, "rb") as f:
            template_meta = tomllib.load(f)
        stderr_console.print(
            f"[dim]Reading version constraints from {template_meta_path.name}[/dim]"
        )

    # Check if template uses Spack/Brew for environment management
    # This is critical for security - we must validate versions have checksums
    env_tools = template_meta.get("environment", {}).get("tools", [])
    template_uses_spack = "spack" in env_tools
    template_uses_brew = "brew" in env_tools
    template_uses_mamba = "mamba" in env_tools
    template_uses_mise = "mise" in env_tools
    template_uses_vcpkg = "vcpkg" in env_tools
    if template_uses_spack:
        stderr_console.print("[dim]Template uses Spack - validating versions have checksums[/dim]")
    if template_uses_brew:
        stderr_console.print("[dim]Template uses Brew - brew integration enabled[/dim]")
    if template_uses_mamba:
        stderr_console.print("[dim]Template uses Mamba - mamba integration enabled[/dim]")
    if template_uses_mise:
        stderr_console.print("[dim]Template uses Mise - mise integration enabled[/dim]")
    if template_uses_vcpkg:
        stderr_console.print("[dim]Template uses vcpkg - vcpkg integration enabled[/dim]")

    # Build preferred_sources list for auto_select based on template's package managers.
    # When a template supports brew, prefer brew/brew_remote over spack to avoid
    # build failures (e.g., cairo with GCC 15+ fails in Spack but works via brew).
    preferred_sources: list[VersionSource] = []
    if template_uses_brew:
        preferred_sources.extend([VersionSource.BREW, VersionSource.BREW_REMOTE])
    if template_uses_mise:
        preferred_sources.extend([VersionSource.MISE, VersionSource.MISE_REMOTE])
    if template_uses_mamba:
        preferred_sources.extend([VersionSource.MAMBA, VersionSource.MAMBA_REMOTE])
    if template_uses_vcpkg:
        preferred_sources.extend([VersionSource.VCPKG, VersionSource.VCPKG_REMOTE])

    # Extract tool constraints from template-meta.toml [tools.<name>] sections
    tool_constraints: dict[str, str] = {}
    tools_section = template_meta.get("tools", {})
    for tool_name, tool_config in tools_section.items():
        if isinstance(tool_config, dict) and "version_constraint" in tool_config:
            tool_constraints[tool_name] = tool_config["version_constraint"]

    # Find all _*_version variables
    version_vars = {k: v for k, v in config.items() if k.startswith("_") and k.endswith("_version")}

    if not version_vars:
        stderr_console.print("[yellow]No version variables found in cookiecutter.json[/yellow]")
        raise typer.Exit(0)

    # Find all _*_use_system variables (for endpoint tools)
    use_system_vars = {
        k: v for k, v in config.items() if k.startswith("_") and k.endswith("_use_system")
    }

    # Map variable names to tool names and settings
    # e.g., _gcc_version -> gcc, _python_version -> python
    tool_mapping = {}
    for var_name, default_version in version_vars.items():
        # Extract tool name: _gcc_version -> gcc
        tool_name = var_name[1:-8]  # Remove leading _ and trailing _version

        # Check if there's a corresponding _*_use_system variable
        use_system_var = f"_{tool_name}_use_system"
        use_system = use_system_vars.get(use_system_var, False)
        if isinstance(use_system, str):
            use_system = use_system.lower() in ("true", "yes", "1")

        # Check for version constraint in template-meta.toml
        meta_constraint = tool_constraints.get(tool_name)

        tool_mapping[var_name] = {
            "tool_name": tool_name,
            "default_version": default_version,
            "use_system": use_system,
            "meta_constraint": meta_constraint,
        }

    # Pre-fetch Spack safe versions for all tools if template uses Spack
    spack_safe_versions: dict[str, set[str]] = {}
    if template_uses_spack:
        for var_name, tool_info in tool_mapping.items():
            tool_name = tool_info["tool_name"]
            stderr_console.print(f"[dim]  Fetching Spack checksums for {tool_name}...[/dim]")
            spack_safe_versions[tool_name] = _get_spack_safe_versions(tool_name)
            if spack_safe_versions[tool_name]:
                stderr_console.print(
                    f"[dim]    Found {len(spack_safe_versions[tool_name])} safe versions[/dim]"
                )
            else:
                stderr_console.print(f"[dim]    No Spack package found for {tool_name}[/dim]")

    service = VersionDiscoveryService()
    results = {}

    for var_name, tool_info in tool_mapping.items():
        tool_name = tool_info["tool_name"]
        default_version = tool_info["default_version"]
        use_system = tool_info["use_system"]
        meta_constraint = tool_info.get("meta_constraint")

        use_system_marker = " [use_system]" if use_system else ""
        constraint_marker = f" [constraint: {meta_constraint}]" if meta_constraint else ""
        msg = f"[dim]Selecting {tool_name} version (default: {default_version})"
        msg += f"{use_system_marker}{constraint_marker}...[/dim]"
        stderr_console.print(msg)

        # Use constraint from template-meta.toml if available, otherwise use default
        # The meta_constraint takes precedence as it's explicitly configured
        if meta_constraint:
            constraint = meta_constraint
        else:
            # For partial versions like "3.12", use >= constraint
            constraint = f">={default_version}"

        requirement = ToolRequirement(
            name=tool_name,
            version_constraint=constraint,
            use_system=use_system,
        )

        try:
            versions, _errors = service.discover_versions(requirement)
            versions = service.selector.filter_by_constraint(versions, constraint)

            if versions:
                # Use auto_select algorithm, passing preferred sources from template config
                selected = service.selector.auto_select(
                    versions,
                    requirement,
                    tool_name,
                    preferred_sources=preferred_sources or None,
                )
                if selected:
                    # Format version based on tool's major version rules
                    # e.g., protoc 33.1 -> 33, python 3.12.5 -> 3.12
                    # For Spack sources, preserve full version for exact match installs
                    formatted_version = format_version_for_output(
                        selected.version, tool_name, selected.source.value
                    )

                    # SECURITY: If template uses Spack AND the tool has a Spack package,
                    # validate the version has a checksum.
                    #
                    # We check this for ALL sources (including mise_remote) because:
                    # 1. The template's spack.yaml will try to install the version via Spack
                    # 2. Even if discovered from mise, the actual install happens via Spack
                    # 3. Only spack_installed versions are already verified and installed
                    #
                    # Sources that need Spack checksum validation:
                    # - spack_repository, spack_buildcache: obviously need Spack
                    # - mise_remote, pyenv_remote, etc.: version discovered but will be
                    #   installed via Spack when template uses Spack
                    #
                    # Sources that DON'T need validation (already installed):
                    # - spack_installed: already installed with verified checksum
                    # - system_path: system-installed, not managed by Spack
                    # - mise (local): already installed via mise
                    already_installed_sources = {
                        VersionSource.SPACK_INSTALLED,
                        VersionSource.SYSTEM_PATH,
                        VersionSource.MISE,
                        VersionSource.PYENV,
                        VersionSource.MAMBA,
                        VersionSource.BREW,
                    }
                    needs_spack_install = selected.source not in already_installed_sources

                    if (
                        template_uses_spack
                        and needs_spack_install
                        and tool_name in spack_safe_versions
                    ):
                        safe_versions = spack_safe_versions[tool_name]
                        if safe_versions:
                            # Find the best Spack safe version to ensure we use
                            # the full version string (e.g., 21.0.3_9 instead of just 21)
                            safe_version = _find_best_spack_safe_version(
                                formatted_version, safe_versions, tool_name
                            )
                            if safe_version:
                                if safe_version != formatted_version:
                                    stderr_console.print(
                                        f"  [yellow]![/yellow] {tool_name}: using Spack version "
                                        f"{safe_version} (compatible with {formatted_version})"
                                    )
                                formatted_version = safe_version
                                # Update source to indicate it will be installed via Spack
                                results[var_name] = {
                                    "version": formatted_version,
                                    "source": "spack_repository",
                                    "path": None,
                                    "use_system": use_system,
                                }
                                stderr_console.print(
                                    f"  [green]✓[/green] {tool_name}: {formatted_version} "
                                    "(spack_repository)"
                                )
                                continue
                            else:
                                # No safe version found - this is a security issue
                                # Refuse to install unsigned packages
                                stderr_console.print(
                                    f"  [red]✗[/red] {tool_name}: {formatted_version} "
                                    f"lacks Spack checksum - refusing to install unsigned package"
                                )
                                stderr_console.print(
                                    f"      Using default {default_version} instead"
                                )
                                results[var_name] = {
                                    "version": default_version,
                                    "source": "default",
                                    "path": None,
                                    "use_system": use_system,
                                }
                                continue
                        else:
                            # No Spack package found for this tool - refuse to install
                            stderr_console.print(
                                f"  [red]✗[/red] {tool_name}: no Spack package found "
                                f"- cannot verify checksums"
                            )
                            stderr_console.print(f"      Using default {default_version} instead")
                            results[var_name] = {
                                "version": default_version,
                                "source": "default",
                                "path": None,
                                "use_system": use_system,
                            }
                            continue

                    results[var_name] = {
                        "version": formatted_version,
                        "source": selected.source.value,
                        "path": str(selected.path) if selected.path else None,
                        "use_system": use_system,
                    }
                    src = selected.source.value
                    stderr_console.print(
                        f"  [green]✓[/green] {tool_name}: {formatted_version} ({src})"
                    )
                else:
                    # Fall back to default
                    results[var_name] = {
                        "version": default_version,
                        "source": "default",
                        "path": None,
                        "use_system": use_system,
                    }
                    stderr_console.print(
                        f"  [yellow]![/yellow] {tool_name}: using default {default_version}"
                    )
            else:
                # No versions found, use default
                results[var_name] = {
                    "version": default_version,
                    "source": "default",
                    "path": None,
                    "use_system": use_system,
                }
                msg = f"  [yellow]![/yellow] {tool_name}: no versions found, "
                msg += f"using default {default_version}"
                stderr_console.print(msg)
        except Exception as e:
            stderr_console.print(f"  [red]✗[/red] {tool_name}: error - {e}")
            results[var_name] = {
                "version": default_version,
                "source": "default",
                "path": None,
                "use_system": use_system,
            }

    # Determine if each package manager is needed based on ACTUAL tool sources.
    # A manager is needed only if at least one tool was resolved from that manager.
    # Note: template_uses_* indicates the template SUPPORTS a manager, but the
    # USE_* flags should reflect what was actually selected, not what's supported.
    spack_sources = {"spack_installed", "spack_buildcache", "spack_repository"}
    use_spack = any(info["source"] in spack_sources for info in results.values())

    brew_sources = {"brew", "brew_remote"}
    use_brew = any(info["source"] in brew_sources for info in results.values())

    mamba_sources = {"mamba", "mamba_remote"}
    use_mamba = any(info["source"] in mamba_sources for info in results.values())

    mise_sources = {"mise", "mise_remote"}
    use_mise = any(info["source"] in mise_sources for info in results.values())

    vcpkg_sources = {"vcpkg", "vcpkg_remote"}
    use_vcpkg = any(info["source"] in vcpkg_sources for info in results.values())

    # Log the decisions
    if use_spack:
        stderr_console.print("\n[blue]Spack required:[/blue] Some tools need Spack installation")
    else:
        stderr_console.print(
            "\n[green]Spack not required:[/green] All tools available from system PATH"
        )
    if use_brew:
        stderr_console.print("[blue]Brew required:[/blue] Some tools need Brew installation")
    else:
        stderr_console.print("[green]Brew not required:[/green] No tools require Brew")
    if use_mamba:
        stderr_console.print("[blue]Mamba required:[/blue] Some tools need Mamba installation")
    else:
        stderr_console.print("[green]Mamba not required:[/green] No tools require Mamba")
    if use_mise:
        stderr_console.print("[blue]Mise required:[/blue] Some tools need Mise installation")
    else:
        stderr_console.print("[green]Mise not required:[/green] No tools require Mise")
    if use_vcpkg:
        stderr_console.print("[blue]vcpkg required:[/blue] Some tools need vcpkg installation")
    else:
        stderr_console.print("[green]vcpkg not required:[/green] No tools require vcpkg")

    # Determine package manager preference order based on what resolved the tools.
    # Count how many tools each manager resolved to decide preference order.
    source_counts: dict[str, int] = {}
    for info in results.values():
        src = info["source"]
        # Map source names to manager names
        if src in ("brew", "brew_remote"):
            source_counts["brew"] = source_counts.get("brew", 0) + 1
        elif src in spack_sources:
            source_counts["spack"] = source_counts.get("spack", 0) + 1
        elif src in ("mamba", "mamba_remote"):
            source_counts["mamba"] = source_counts.get("mamba", 0) + 1
        elif src in ("mise", "mise_remote"):
            source_counts["mise"] = source_counts.get("mise", 0) + 1
        elif src in ("vcpkg", "vcpkg_remote"):
            source_counts["vcpkg"] = source_counts.get("vcpkg", 0) + 1
    # Sort managers by count (descending) to determine preference
    pkg_manager_preference = ",".join(
        mgr for mgr, _ in sorted(source_counts.items(), key=lambda x: -x[1])
    )
    if not pkg_manager_preference:
        pkg_manager_preference = "system"

    # Output results
    if output_format == "json":
        output = {k: v["version"] for k, v in results.items()}
        output["_use_spack"] = use_spack
        output["_use_brew"] = use_brew
        output["_use_mamba"] = use_mamba
        output["_use_mise"] = use_mise
        output["_use_vcpkg"] = use_vcpkg
        print(json_module.dumps(output, indent=2))
    elif output_format == "full":
        full_output = {
            "tools": results,
            "_use_spack": use_spack,
            "_use_brew": use_brew,
            "_use_mamba": use_mamba,
            "_use_mise": use_mise,
            "_use_vcpkg": use_vcpkg,
            "_package_manager_preference": pkg_manager_preference,
        }
        print(json_module.dumps(full_output, indent=2))
    else:
        # Shell format: space-separated key=value pairs
        # Always include source info for shell format (needed for downstream decisions)
        pairs = [f"{k}={v['version']}" for k, v in results.items()]
        # Also output source variables and external prefix for non-Spack sources
        for var_name, info in results.items():
            # _gcc_version -> _gcc_source
            source_var = var_name.replace("_version", "_source")
            pairs.append(f"{source_var}={info['source']}")

            # For mise/system_path/spack_installed/brew sources, output external prefix
            # This tells the package manager to use the tool as an external package
            external_sources = {"mise", "system_path", "spack_installed", "brew", "mamba", "vcpkg"}
            if info["source"] in external_sources and info.get("path"):
                # Extract prefix from path (e.g., /path/to/ruby/bin/ruby -> /path/to/ruby)
                path = Path(info["path"])
                if path.is_dir():
                    # Path is a directory (e.g., Cellar path for library-only packages)
                    # The directory itself is the prefix
                    prefix = str(path)
                elif path.parent.name == "bin":
                    # Go up from bin/executable to the prefix directory
                    prefix = str(path.parent.parent)
                else:
                    # Some tools might not be in bin/, use parent as prefix
                    prefix = str(path.parent)
                prefix_var = var_name.replace("_version", "_external_prefix")
                pairs.append(f"{prefix_var}={prefix}")
        # Add _use_spack and _use_brew flags
        pairs.append(f"_use_spack={'true' if use_spack else 'false'}")
        pairs.append(f"_use_brew={'true' if use_brew else 'false'}")
        pairs.append(f"_use_mamba={'true' if use_mamba else 'false'}")
        pairs.append(f"_use_mise={'true' if use_mise else 'false'}")
        pairs.append(f"_use_vcpkg={'true' if use_vcpkg else 'false'}")
        print(" ".join(pairs))


if __name__ == "__main__":
    app()
