"""Graph module for dependency management.

This module provides dependency graph representation and topological sorting
for managing inter-project dependencies in a monorepo.
"""

from monorepo_builder.graph.dependency import DependencyGraph
from monorepo_builder.graph.topological import TopologicalSorter

__all__ = ["DependencyGraph", "TopologicalSorter"]
