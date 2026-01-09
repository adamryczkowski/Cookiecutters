"""Topological sort implementation for dependency ordering.

This module provides topological sorting algorithms for ordering
projects based on their dependencies.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from monorepo_builder.core.exceptions import CircularDependencyError

if TYPE_CHECKING:
    from monorepo_builder.graph.dependency import DependencyGraph


class TopologicalSorter:
    """Performs topological sort on a dependency graph.

    This class provides methods to sort projects in dependency order,
    ensuring that dependencies are processed before dependents.

    The implementation uses Kahn's algorithm for topological sorting,
    which provides a stable, deterministic ordering when there are
    multiple valid orderings.
    """

    def __init__(self, graph: DependencyGraph) -> None:
        """Initialize the sorter with a dependency graph.

        Args:
            graph: The dependency graph to sort.
        """
        self._graph = graph

    def sort(self) -> list[str]:
        """Return projects in dependency order (dependencies first).

        Uses Kahn's algorithm to produce a topological ordering.
        When multiple orderings are valid, projects are sorted
        alphabetically for deterministic results.

        Returns:
            List of project names in dependency order.

        Raises:
            CircularDependencyError: If the graph contains a cycle.
        """
        if len(self._graph) == 0:
            return []

        # Check for cycles first
        if self._graph.has_cycle():
            # Find and report the cycle
            cycle = self._find_cycle_for_error()
            raise CircularDependencyError(cycle)

        # Kahn's algorithm
        # Calculate in-degree (number of dependencies) for each node
        in_degree: dict[str, int] = {}
        for project in self._graph:
            in_degree[project] = len(self._graph.get_dependencies(project))

        # Start with projects that have no dependencies (in-degree 0)
        # Sort alphabetically for deterministic ordering
        queue = sorted([p for p, deg in in_degree.items() if deg == 0])
        result: list[str] = []

        while queue:
            # Take the first project (alphabetically smallest)
            project = queue.pop(0)
            result.append(project)

            # For each project that depends on this one, decrease its in-degree
            dependents = sorted(self._graph.get_dependents(project))
            for dependent in dependents:
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    # Insert in sorted order to maintain alphabetical ordering
                    self._insert_sorted(queue, dependent)

        return result

    def sort_reverse(self) -> list[str]:
        """Return projects in reverse dependency order (dependents first).

        This is useful when you want to process projects in the order
        that allows for parallel processing of independent projects.

        Returns:
            List of project names in reverse dependency order.

        Raises:
            CircularDependencyError: If the graph contains a cycle.
        """
        return list(reversed(self.sort()))

    def get_build_order(self) -> list[str]:
        """Get the build order for all projects.

        This is an alias for sort() that makes the intent clearer
        when used in build contexts.

        Returns:
            List of project names in build order.

        Raises:
            CircularDependencyError: If the graph contains a cycle.
        """
        return self.sort()

    def get_parallel_groups(self) -> list[list[str]]:
        """Get projects grouped by parallel execution level.

        Returns groups of projects where all projects in a group
        can be built in parallel (they don't depend on each other).

        Returns:
            List of lists, where each inner list contains projects
            that can be built in parallel.

        Raises:
            CircularDependencyError: If the graph contains a cycle.
        """
        if len(self._graph) == 0:
            return []

        # Check for cycles first
        if self._graph.has_cycle():
            cycle = self._find_cycle_for_error()
            raise CircularDependencyError(cycle)

        # Calculate in-degree for each node
        in_degree: dict[str, int] = {}
        for project in self._graph:
            in_degree[project] = len(self._graph.get_dependencies(project))

        groups: list[list[str]] = []
        remaining = set(self._graph.projects)

        while remaining:
            # Find all projects with in-degree 0 among remaining
            current_group = sorted([p for p in remaining if in_degree[p] == 0])

            if not current_group:
                # This shouldn't happen if we checked for cycles
                break

            groups.append(current_group)

            # Remove current group from remaining and update in-degrees
            for project in current_group:
                remaining.remove(project)
                for dependent in self._graph.get_dependents(project):
                    if dependent in remaining:
                        in_degree[dependent] -= 1

        return groups

    def get_affected_projects(self, changed_projects: list[str]) -> list[str]:
        """Get all projects affected by changes to the given projects.

        This returns the changed projects plus all projects that
        transitively depend on them, in dependency order.

        Args:
            changed_projects: List of project names that have changed.

        Returns:
            List of affected project names in dependency order.
        """
        affected: set[str] = set()

        for project in changed_projects:
            if project in self._graph:
                affected.add(project)
                affected.update(self._graph.get_all_dependents(project))

        # Sort the affected projects in dependency order
        full_order = self.sort()
        return [p for p in full_order if p in affected]

    def _insert_sorted(self, queue: list[str], item: str) -> None:
        """Insert an item into a sorted list maintaining order.

        Args:
            queue: The sorted list to insert into.
            item: The item to insert.
        """
        # Binary search for insertion point
        left, right = 0, len(queue)
        while left < right:
            mid = (left + right) // 2
            if queue[mid] < item:
                left = mid + 1
            else:
                right = mid
        queue.insert(left, item)

    def _find_cycle_for_error(self) -> list[str]:
        """Find a cycle to report in an error.

        Returns:
            List of project names forming a cycle.
        """
        # Use DFS to find a cycle
        white, gray, black = 0, 1, 2
        color: dict[str, int] = {node: white for node in self._graph}
        parent: dict[str, str | None] = {}

        def dfs(node: str) -> list[str] | None:
            color[node] = gray

            for dep in self._graph.get_dependencies(node):
                if color.get(dep, white) == gray:
                    # Found cycle
                    cycle = [dep, node]
                    current = parent.get(node)
                    while current is not None and current != dep:
                        cycle.append(current)
                        current = parent.get(current)
                    cycle.append(dep)
                    return list(reversed(cycle))

                if color.get(dep, white) == white:
                    parent[dep] = node
                    result = dfs(dep)
                    if result:
                        return result

            color[node] = black
            return None

        for node in sorted(self._graph.projects):
            if color[node] == white:
                result = dfs(node)
                if result:
                    return result

        # Fallback - shouldn't reach here if has_cycle() returned True
        return ["unknown"]


def topological_sort(graph: DependencyGraph) -> list[str]:
    """Convenience function to perform topological sort.

    Args:
        graph: The dependency graph to sort.

    Returns:
        List of project names in dependency order.

    Raises:
        CircularDependencyError: If the graph contains a cycle.
    """
    return TopologicalSorter(graph).sort()
