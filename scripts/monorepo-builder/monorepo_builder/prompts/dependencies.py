"""Dependency specification interactive prompts.

This module provides interactive prompts for specifying dependencies
between subprojects in a monorepo.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import questionary
from rich.console import Console
from rich.table import Table

from monorepo_builder.core.exceptions import CircularDependencyError
from monorepo_builder.graph.dependency import DependencyGraph
from monorepo_builder.graph.topological import TopologicalSorter

if TYPE_CHECKING:
    from monorepo_builder.core.models import SubprojectConfig


class DependencyPrompter:
    """Handles interactive prompts for dependency specification.

    This class provides methods to interactively prompt users for
    dependencies between subprojects, with validation for circular
    dependencies.

    Attributes:
        console: Rich console for styled output.
    """

    def __init__(self, console: Console | None = None) -> None:
        """Initialize the prompter.

        Args:
            console: Optional Rich console for output.
        """
        self.console = console or Console()

    def prompt_dependencies(
        self,
        subprojects: list[SubprojectConfig],
    ) -> dict[str, list[str]]:
        """Prompt for dependencies between subprojects.

        Displays the current subprojects and allows the user to specify
        dependencies for each one. Validates for circular dependencies
        after each specification.

        Args:
            subprojects: List of subproject configurations.

        Returns:
            Dictionary mapping subproject names to their dependencies.

        Raises:
            KeyboardInterrupt: If the user cancels the prompt.
        """
        if len(subprojects) < 2:
            # No dependencies possible with fewer than 2 subprojects
            return {sp.name: [] for sp in subprojects}

        self.console.print()
        self.console.print("[bold blue]Dependency Configuration[/bold blue]")
        self.console.print()
        self.console.print(
            "[dim]Specify dependencies between subprojects. "
            "Dependencies determine build order.[/dim]"
        )

        # Display current subprojects
        self._display_subprojects(subprojects)

        # Ask if user wants to specify dependencies
        if not self._prompt_configure_dependencies():
            return {sp.name: [] for sp in subprojects}

        # Build dependency graph interactively
        graph = DependencyGraph()
        dependencies: dict[str, list[str]] = {}

        # Initialize all projects in the graph
        for sp in subprojects:
            graph.add_project(sp.name)
            dependencies[sp.name] = []

        # Prompt for each subproject's dependencies
        for sp in subprojects:
            other_projects = [s.name for s in subprojects if s.name != sp.name]

            if not other_projects:
                continue

            deps = self._prompt_project_dependencies(
                project_name=sp.name,
                available_projects=other_projects,
                graph=graph,
            )

            if deps:
                dependencies[sp.name] = deps

        # Display final dependency summary
        self._display_dependency_summary(dependencies, graph)

        return dependencies

    def _prompt_configure_dependencies(self) -> bool:
        """Ask if user wants to configure dependencies.

        Returns:
            True if user wants to configure dependencies, False otherwise.

        Raises:
            KeyboardInterrupt: If the user cancels the prompt.
        """
        result = questionary.confirm(
            "Do you want to specify dependencies between subprojects?",
            default=False,
        ).ask()

        if result is None:
            raise KeyboardInterrupt("User cancelled the prompt")

        return result

    def _prompt_project_dependencies(
        self,
        project_name: str,
        available_projects: list[str],
        graph: DependencyGraph,
    ) -> list[str]:
        """Prompt for dependencies of a single project.

        Args:
            project_name: Name of the project to configure.
            available_projects: List of available project names to depend on.
            graph: The dependency graph to validate against.

        Returns:
            List of selected dependency names.

        Raises:
            KeyboardInterrupt: If the user cancels the prompt.
        """
        self.console.print()
        self.console.print(
            f"[bold]Dependencies for [green]{project_name}[/green]:[/bold]"
        )

        # Filter out projects that would create a cycle
        valid_projects = self._filter_valid_dependencies(
            project_name, available_projects, graph
        )

        if not valid_projects:
            self.console.print(
                "[dim]  No valid dependencies available "
                "(all would create circular dependencies)[/dim]"
            )
            return []

        # Show which projects are excluded due to cycle prevention
        excluded = set(available_projects) - set(valid_projects)
        if excluded:
            self.console.print(
                f"[dim]  (Excluded to prevent cycles: {', '.join(sorted(excluded))})[/dim]"
            )

        result = questionary.checkbox(
            f"Select dependencies for {project_name}:",
            choices=sorted(valid_projects),
            instruction="(use space to select, enter to confirm)",
        ).ask()

        if result is None:
            raise KeyboardInterrupt("User cancelled the prompt")

        # Add dependencies to graph
        for dep in result:
            try:
                # Temporarily add to check for cycles
                graph.add_project(
                    project_name, list(graph.get_dependencies(project_name)) + [dep]
                )
            except CircularDependencyError:
                self.console.print(
                    f"[yellow]Warning: Skipping {dep} - would create circular dependency[/yellow]"
                )
                result.remove(dep)

        return result

    def _filter_valid_dependencies(
        self,
        project_name: str,
        available_projects: list[str],
        graph: DependencyGraph,
    ) -> list[str]:
        """Filter projects that can be dependencies without creating cycles.

        Args:
            project_name: Name of the project being configured.
            available_projects: List of potential dependency names.
            graph: The current dependency graph.

        Returns:
            List of project names that can be safely added as dependencies.
        """
        valid: list[str] = []

        for candidate in available_projects:
            # Check if adding this dependency would create a cycle
            # A cycle would occur if the candidate already depends on project_name
            # (directly or transitively)
            if project_name in graph.get_all_dependencies(candidate):
                continue

            # Also check if candidate depends on project_name
            if project_name in graph.get_all_dependents(candidate):
                continue

            valid.append(candidate)

        return valid

    def _display_subprojects(self, subprojects: list[SubprojectConfig]) -> None:
        """Display a table of current subprojects.

        Args:
            subprojects: List of subproject configurations.
        """
        table = Table(title="Subprojects")
        table.add_column("Name", style="green")
        table.add_column("Template", style="cyan")
        table.add_column("Path", style="dim")

        for sp in subprojects:
            table.add_row(sp.name, sp.template, str(sp.path))

        self.console.print()
        self.console.print(table)

    def _display_dependency_summary(
        self,
        dependencies: dict[str, list[str]],
        graph: DependencyGraph,
    ) -> None:
        """Display a summary of configured dependencies.

        Args:
            dependencies: Dictionary of project dependencies.
            graph: The dependency graph.
        """
        self.console.print()
        self.console.print("[bold]Dependency Summary:[/bold]")

        has_dependencies = any(deps for deps in dependencies.values())

        if not has_dependencies:
            self.console.print("  [dim]No dependencies configured[/dim]")
            return

        # Display dependencies
        for name, deps in sorted(dependencies.items()):
            if deps:
                deps_str = ", ".join(sorted(deps))
                self.console.print(f"  [green]{name}[/green] depends on: {deps_str}")
            else:
                self.console.print(
                    f"  [green]{name}[/green] [dim](no dependencies)[/dim]"
                )

        # Display build order
        try:
            sorter = TopologicalSorter(graph)
            build_order = sorter.sort()

            self.console.print()
            self.console.print("[bold]Build Order:[/bold]")
            for i, name in enumerate(build_order, 1):
                self.console.print(f"  {i}. {name}")

            # Display parallel groups
            groups = sorter.get_parallel_groups()
            if len(groups) > 1:
                self.console.print()
                self.console.print("[bold]Parallel Execution Groups:[/bold]")
                for i, group in enumerate(groups, 1):
                    self.console.print(f"  Level {i}: {', '.join(group)}")

        except CircularDependencyError as e:
            self.console.print()
            self.console.print(f"[red]Error: {e.message}[/red]")

    def validate_and_update_subprojects(
        self,
        subprojects: list[SubprojectConfig],
        dependencies: dict[str, list[str]],
    ) -> list[SubprojectConfig]:
        """Update subprojects with their dependencies.

        Creates new SubprojectConfig instances with the specified dependencies.

        Args:
            subprojects: Original list of subproject configurations.
            dependencies: Dictionary mapping names to dependencies.

        Returns:
            New list of SubprojectConfig with dependencies set.
        """
        from monorepo_builder.core.models import SubprojectConfig as SPConfig

        updated: list[SubprojectConfig] = []

        for sp in subprojects:
            deps = dependencies.get(sp.name, [])
            # Create a new config with dependencies
            new_config = SPConfig(
                name=sp.name,
                template=sp.template,
                path=sp.path,
                dependencies=deps,
                template_context=sp.template_context,
            )
            updated.append(new_config)

        return updated

    def prompt_and_update_subprojects(
        self,
        subprojects: list[SubprojectConfig],
    ) -> list[SubprojectConfig]:
        """Prompt for dependencies and update subprojects.

        This is a convenience method that combines prompting and updating.

        Args:
            subprojects: List of subproject configurations.

        Returns:
            Updated list of SubprojectConfig with dependencies.

        Raises:
            KeyboardInterrupt: If the user cancels the prompt.
        """
        dependencies = self.prompt_dependencies(subprojects)
        return self.validate_and_update_subprojects(subprojects, dependencies)
