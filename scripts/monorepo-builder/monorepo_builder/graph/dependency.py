"""Dependency graph representation and operations.

This module provides a directed graph representation for managing
dependencies between subprojects in a monorepo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from monorepo_builder.core.exceptions import CircularDependencyError

if TYPE_CHECKING:
    from collections.abc import Iterator


@dataclass
class DependencyGraph:
    """Represents dependencies between subprojects.

    This class provides a directed graph where nodes are project names
    and edges represent dependencies (an edge from A to B means A depends on B).

    The graph supports:
    - Adding projects with their dependencies
    - Detecting circular dependencies
    - Querying dependents and dependencies
    - Iterating over projects in dependency order

    Attributes:
        _nodes: Set of all project names in the graph.
        _edges: Dictionary mapping each project to its dependencies.
        _reverse_edges: Dictionary mapping each project to its dependents.
    """

    _nodes: set[str] = field(default_factory=set)
    _edges: dict[str, set[str]] = field(default_factory=dict)
    _reverse_edges: dict[str, set[str]] = field(default_factory=dict)

    def add_project(self, name: str, dependencies: list[str] | None = None) -> None:
        """Add a project with its dependencies.

        Args:
            name: Name of the project to add.
            dependencies: List of project names this project depends on.
                         If None, the project has no dependencies.

        Raises:
            CircularDependencyError: If adding this project would create a cycle.
        """
        dependencies = dependencies or []

        # Add the node
        self._nodes.add(name)
        if name not in self._edges:
            self._edges[name] = set()
        if name not in self._reverse_edges:
            self._reverse_edges[name] = set()

        # Add dependencies (edges from this project to its dependencies)
        for dep in dependencies:
            # Ensure dependency node exists
            if dep not in self._nodes:
                self._nodes.add(dep)
            if dep not in self._edges:
                self._edges[dep] = set()
            if dep not in self._reverse_edges:
                self._reverse_edges[dep] = set()

            # Add the edge
            self._edges[name].add(dep)
            self._reverse_edges[dep].add(name)

        # Check for cycles after adding
        cycle = self._find_cycle()
        if cycle:
            # Rollback the changes
            for dep in dependencies:
                self._edges[name].discard(dep)
                self._reverse_edges[dep].discard(name)
            raise CircularDependencyError(cycle)

    def remove_project(self, name: str) -> None:
        """Remove a project from the graph.

        This also removes all edges to and from this project.

        Args:
            name: Name of the project to remove.
        """
        if name not in self._nodes:
            return

        # Remove edges from this project
        for dep in list(self._edges.get(name, [])):
            self._reverse_edges[dep].discard(name)
        self._edges.pop(name, None)

        # Remove edges to this project
        for dependent in list(self._reverse_edges.get(name, [])):
            self._edges[dependent].discard(name)
        self._reverse_edges.pop(name, None)

        # Remove the node
        self._nodes.discard(name)

    def has_project(self, name: str) -> bool:
        """Check if a project exists in the graph.

        Args:
            name: Name of the project to check.

        Returns:
            True if the project exists, False otherwise.
        """
        return name in self._nodes

    def get_dependencies(self, name: str) -> set[str]:
        """Get the direct dependencies of a project.

        Args:
            name: Name of the project.

        Returns:
            Set of project names that this project directly depends on.
        """
        return self._edges.get(name, set()).copy()

    def get_dependents(self, name: str) -> set[str]:
        """Get all projects that directly depend on the given project.

        Args:
            name: Name of the project.

        Returns:
            Set of project names that directly depend on this project.
        """
        return self._reverse_edges.get(name, set()).copy()

    def get_all_dependencies(self, name: str) -> set[str]:
        """Get all transitive dependencies of a project.

        This returns all projects that must be built before this project,
        including indirect dependencies.

        Args:
            name: Name of the project.

        Returns:
            Set of all project names this project depends on (directly or indirectly).
        """
        result: set[str] = set()
        stack = list(self._edges.get(name, []))

        while stack:
            dep = stack.pop()
            if dep not in result:
                result.add(dep)
                stack.extend(self._edges.get(dep, []))

        return result

    def get_all_dependents(self, name: str) -> set[str]:
        """Get all projects that transitively depend on the given project.

        This returns all projects that would be affected if this project changes.

        Args:
            name: Name of the project.

        Returns:
            Set of all project names that depend on this project
            (directly or indirectly).
        """
        result: set[str] = set()
        stack = list(self._reverse_edges.get(name, []))

        while stack:
            dependent = stack.pop()
            if dependent not in result:
                result.add(dependent)
                stack.extend(self._reverse_edges.get(dependent, []))

        return result

    def has_cycle(self) -> bool:
        """Check if the graph has any circular dependencies.

        Returns:
            True if a cycle exists, False otherwise.
        """
        return self._find_cycle() is not None

    def _find_cycle(self) -> list[str] | None:
        """Find a cycle in the graph if one exists.

        Uses DFS with coloring to detect cycles:
        - WHITE (0): Not visited
        - GRAY (1): Currently being processed (in recursion stack)
        - BLACK (2): Completely processed

        Returns:
            A list of project names forming the cycle (first and last are the same),
            or None if no cycle exists.
        """
        white, gray, black = 0, 1, 2
        color: dict[str, int] = {node: white for node in self._nodes}
        parent: dict[str, str | None] = {node: None for node in self._nodes}

        def dfs(node: str) -> list[str] | None:
            color[node] = gray

            for neighbor in self._edges.get(node, []):
                if color.get(neighbor, white) == gray:
                    # Found a cycle - reconstruct it
                    cycle = [neighbor, node]
                    current = parent.get(node)
                    while current is not None and current != neighbor:
                        cycle.append(current)
                        current = parent.get(current)
                    cycle.append(neighbor)
                    return list(reversed(cycle))

                if color.get(neighbor, white) == white:
                    parent[neighbor] = node
                    result = dfs(neighbor)
                    if result:
                        return result

            color[node] = black
            return None

        for node in self._nodes:
            if color[node] == white:
                result = dfs(node)
                if result:
                    return result

        return None

    def get_roots(self) -> set[str]:
        """Get all root projects (projects with no dependencies).

        Returns:
            Set of project names that have no dependencies.
        """
        return {name for name in self._nodes if not self._edges.get(name)}

    def get_leaves(self) -> set[str]:
        """Get all leaf projects (projects with no dependents).

        Returns:
            Set of project names that no other project depends on.
        """
        return {name for name in self._nodes if not self._reverse_edges.get(name)}

    def __len__(self) -> int:
        """Return the number of projects in the graph."""
        return len(self._nodes)

    def __iter__(self) -> Iterator[str]:
        """Iterate over project names in the graph."""
        return iter(self._nodes)

    def __contains__(self, name: str) -> bool:
        """Check if a project is in the graph."""
        return name in self._nodes

    @property
    def projects(self) -> set[str]:
        """Get all project names in the graph."""
        return self._nodes.copy()

    @property
    def edge_count(self) -> int:
        """Get the total number of dependency edges."""
        return sum(len(deps) for deps in self._edges.values())

    def to_dict(self) -> dict[str, list[str]]:
        """Convert the graph to a dictionary representation.

        Returns:
            Dictionary mapping project names to their list of dependencies.
        """
        return {name: sorted(deps) for name, deps in self._edges.items()}

    @classmethod
    def from_dict(cls, data: dict[str, list[str]]) -> DependencyGraph:
        """Create a graph from a dictionary representation.

        Args:
            data: Dictionary mapping project names to their dependencies.

        Returns:
            A new DependencyGraph instance.

        Raises:
            CircularDependencyError: If the data contains circular dependencies.
        """
        graph = cls()
        for name, deps in data.items():
            graph.add_project(name, deps)
        return graph

    def validate_dependencies(self, available_projects: set[str]) -> list[str]:
        """Validate that all dependencies reference existing projects.

        Args:
            available_projects: Set of project names that are available.

        Returns:
            List of error messages for missing dependencies.
        """
        errors: list[str] = []

        for name, deps in self._edges.items():
            for dep in deps:
                if dep not in available_projects:
                    errors.append(
                        f"Project '{name}' depends on '{dep}', which does not exist"
                    )

        return errors

    def __repr__(self) -> str:
        """Return a string representation of the graph."""
        return (
            f"DependencyGraph(projects={sorted(self._nodes)}, edges={self.edge_count})"
        )
