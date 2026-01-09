"""Tests for the TopologicalSorter class."""

from __future__ import annotations

import pytest

from monorepo_builder.core.exceptions import CircularDependencyError
from monorepo_builder.graph.dependency import DependencyGraph
from monorepo_builder.graph.topological import TopologicalSorter, topological_sort


class TestTopologicalSortBasics:
    """Test basic topological sort operations."""

    def test_empty_graph(self) -> None:
        """Test sorting an empty graph."""
        graph = DependencyGraph()
        sorter = TopologicalSorter(graph)

        result = sorter.sort()
        assert result == []

    def test_single_project(self) -> None:
        """Test sorting a single project."""
        graph = DependencyGraph()
        graph.add_project("lib-core")

        sorter = TopologicalSorter(graph)
        result = sorter.sort()

        assert result == ["lib-core"]

    def test_independent_projects(self) -> None:
        """Test sorting independent projects (alphabetical order)."""
        graph = DependencyGraph()
        graph.add_project("zebra")
        graph.add_project("alpha")
        graph.add_project("beta")

        sorter = TopologicalSorter(graph)
        result = sorter.sort()

        # Should be alphabetically sorted since no dependencies
        assert result == ["alpha", "beta", "zebra"]

    def test_linear_chain(self) -> None:
        """Test sorting a linear dependency chain."""
        graph = DependencyGraph()
        graph.add_project("lib-base")
        graph.add_project("lib-core", ["lib-base"])
        graph.add_project("app-main", ["lib-core"])

        sorter = TopologicalSorter(graph)
        result = sorter.sort()

        # Dependencies must come before dependents
        assert result.index("lib-base") < result.index("lib-core")
        assert result.index("lib-core") < result.index("app-main")

    def test_diamond_dependency(self) -> None:
        """Test sorting a diamond dependency pattern."""
        graph = DependencyGraph()
        graph.add_project("base")
        graph.add_project("left", ["base"])
        graph.add_project("right", ["base"])
        graph.add_project("top", ["left", "right"])

        sorter = TopologicalSorter(graph)
        result = sorter.sort()

        # base must come first
        assert result[0] == "base"
        # top must come last
        assert result[-1] == "top"
        # left and right must come before top
        assert result.index("left") < result.index("top")
        assert result.index("right") < result.index("top")


class TestTopologicalSortDeterminism:
    """Test that topological sort is deterministic."""

    def test_deterministic_ordering(self) -> None:
        """Test that the same graph always produces the same order."""
        graph = DependencyGraph()
        graph.add_project("c")
        graph.add_project("a")
        graph.add_project("b")

        sorter = TopologicalSorter(graph)

        # Run multiple times
        results = [sorter.sort() for _ in range(10)]

        # All results should be identical
        assert all(r == results[0] for r in results)

    def test_alphabetical_tiebreaker(self) -> None:
        """Test that alphabetical order is used as tiebreaker."""
        graph = DependencyGraph()
        graph.add_project("base")
        graph.add_project("zebra", ["base"])
        graph.add_project("alpha", ["base"])
        graph.add_project("beta", ["base"])

        sorter = TopologicalSorter(graph)
        result = sorter.sort()

        # base first, then alpha, beta, zebra (alphabetical)
        assert result == ["base", "alpha", "beta", "zebra"]


class TestTopologicalSortCycleDetection:
    """Test cycle detection in topological sort."""

    def test_cycle_raises_error(self) -> None:
        """Test that sorting a cyclic graph raises an error."""
        graph = DependencyGraph()
        graph.add_project("a")
        graph.add_project("b", ["a"])

        # Manually create a cycle by modifying internal state
        # (normally add_project would prevent this)
        graph._edges["a"].add("b")
        graph._reverse_edges["b"].add("a")

        sorter = TopologicalSorter(graph)

        with pytest.raises(CircularDependencyError):
            sorter.sort()


class TestReverseSort:
    """Test reverse topological sort."""

    def test_reverse_sort(self) -> None:
        """Test reverse sorting (dependents first)."""
        graph = DependencyGraph()
        graph.add_project("lib-base")
        graph.add_project("lib-core", ["lib-base"])
        graph.add_project("app-main", ["lib-core"])

        sorter = TopologicalSorter(graph)
        result = sorter.sort_reverse()

        # Reverse order: dependents before dependencies
        assert result.index("app-main") < result.index("lib-core")
        assert result.index("lib-core") < result.index("lib-base")


class TestBuildOrder:
    """Test build order method."""

    def test_get_build_order(self) -> None:
        """Test that get_build_order is an alias for sort."""
        graph = DependencyGraph()
        graph.add_project("lib-core")
        graph.add_project("app-main", ["lib-core"])

        sorter = TopologicalSorter(graph)

        assert sorter.get_build_order() == sorter.sort()


class TestParallelGroups:
    """Test parallel execution groups."""

    def test_single_group(self) -> None:
        """Test that independent projects form a single group."""
        graph = DependencyGraph()
        graph.add_project("a")
        graph.add_project("b")
        graph.add_project("c")

        sorter = TopologicalSorter(graph)
        groups = sorter.get_parallel_groups()

        assert len(groups) == 1
        assert set(groups[0]) == {"a", "b", "c"}

    def test_linear_chain_groups(self) -> None:
        """Test that a linear chain has one project per group."""
        graph = DependencyGraph()
        graph.add_project("a")
        graph.add_project("b", ["a"])
        graph.add_project("c", ["b"])

        sorter = TopologicalSorter(graph)
        groups = sorter.get_parallel_groups()

        assert len(groups) == 3
        assert groups[0] == ["a"]
        assert groups[1] == ["b"]
        assert groups[2] == ["c"]

    def test_diamond_groups(self) -> None:
        """Test parallel groups for diamond dependency."""
        graph = DependencyGraph()
        graph.add_project("base")
        graph.add_project("left", ["base"])
        graph.add_project("right", ["base"])
        graph.add_project("top", ["left", "right"])

        sorter = TopologicalSorter(graph)
        groups = sorter.get_parallel_groups()

        assert len(groups) == 3
        assert groups[0] == ["base"]
        assert set(groups[1]) == {"left", "right"}
        assert groups[2] == ["top"]

    def test_complex_groups(self) -> None:
        """Test parallel groups for complex dependency graph."""
        graph = DependencyGraph()
        graph.add_project("lib-a")
        graph.add_project("lib-b")
        graph.add_project("lib-c", ["lib-a"])
        graph.add_project("lib-d", ["lib-b"])
        graph.add_project("app", ["lib-c", "lib-d"])

        sorter = TopologicalSorter(graph)
        groups = sorter.get_parallel_groups()

        assert len(groups) == 3
        # First group: lib-a and lib-b (no dependencies)
        assert set(groups[0]) == {"lib-a", "lib-b"}
        # Second group: lib-c and lib-d
        assert set(groups[1]) == {"lib-c", "lib-d"}
        # Third group: app
        assert groups[2] == ["app"]


class TestAffectedProjects:
    """Test affected projects calculation."""

    def test_no_affected_projects(self) -> None:
        """Test with no changed projects."""
        graph = DependencyGraph()
        graph.add_project("a")
        graph.add_project("b", ["a"])

        sorter = TopologicalSorter(graph)
        affected = sorter.get_affected_projects([])

        assert affected == []

    def test_leaf_project_affected(self) -> None:
        """Test that changing a leaf affects only itself."""
        graph = DependencyGraph()
        graph.add_project("lib-core")
        graph.add_project("app-main", ["lib-core"])

        sorter = TopologicalSorter(graph)
        affected = sorter.get_affected_projects(["app-main"])

        assert affected == ["app-main"]

    def test_base_project_affects_all(self) -> None:
        """Test that changing a base project affects all dependents."""
        graph = DependencyGraph()
        graph.add_project("lib-base")
        graph.add_project("lib-core", ["lib-base"])
        graph.add_project("app-main", ["lib-core"])

        sorter = TopologicalSorter(graph)
        affected = sorter.get_affected_projects(["lib-base"])

        # All projects are affected, in dependency order
        assert affected == ["lib-base", "lib-core", "app-main"]

    def test_multiple_changed_projects(self) -> None:
        """Test with multiple changed projects."""
        graph = DependencyGraph()
        graph.add_project("lib-a")
        graph.add_project("lib-b")
        graph.add_project("app-a", ["lib-a"])
        graph.add_project("app-b", ["lib-b"])

        sorter = TopologicalSorter(graph)
        affected = sorter.get_affected_projects(["lib-a", "lib-b"])

        # All projects are affected
        assert set(affected) == {"lib-a", "lib-b", "app-a", "app-b"}

    def test_nonexistent_project_ignored(self) -> None:
        """Test that nonexistent projects are ignored."""
        graph = DependencyGraph()
        graph.add_project("a")

        sorter = TopologicalSorter(graph)
        affected = sorter.get_affected_projects(["nonexistent"])

        assert affected == []


class TestConvenienceFunction:
    """Test the convenience function."""

    def test_topological_sort_function(self) -> None:
        """Test the topological_sort convenience function."""
        graph = DependencyGraph()
        graph.add_project("lib-core")
        graph.add_project("app-main", ["lib-core"])

        result = topological_sort(graph)

        assert result == ["lib-core", "app-main"]

    def test_topological_sort_function_with_cycle(self) -> None:
        """Test that the convenience function raises on cycles."""
        graph = DependencyGraph()
        graph.add_project("a")
        graph.add_project("b", ["a"])

        # Manually create a cycle
        graph._edges["a"].add("b")
        graph._reverse_edges["b"].add("a")

        with pytest.raises(CircularDependencyError):
            topological_sort(graph)


class TestComplexScenarios:
    """Test complex real-world scenarios."""

    def test_monorepo_scenario(self) -> None:
        """Test a realistic monorepo dependency structure."""
        graph = DependencyGraph()

        # Core libraries (no dependencies)
        graph.add_project("lib-utils")
        graph.add_project("lib-config")

        # Mid-level libraries
        graph.add_project("lib-database", ["lib-utils", "lib-config"])
        graph.add_project("lib-api", ["lib-utils"])

        # Applications
        graph.add_project("app-backend", ["lib-database", "lib-api"])
        graph.add_project("app-worker", ["lib-database"])

        # Documentation
        graph.add_project("docs")

        sorter = TopologicalSorter(graph)
        result = sorter.sort()

        # Verify ordering constraints
        assert result.index("lib-utils") < result.index("lib-database")
        assert result.index("lib-config") < result.index("lib-database")
        assert result.index("lib-utils") < result.index("lib-api")
        assert result.index("lib-database") < result.index("app-backend")
        assert result.index("lib-api") < result.index("app-backend")
        assert result.index("lib-database") < result.index("app-worker")

        # Verify parallel groups
        groups = sorter.get_parallel_groups()
        assert len(groups) >= 3

        # First group should be the independent projects
        assert set(groups[0]) == {"docs", "lib-config", "lib-utils"}

    def test_wide_dependency_tree(self) -> None:
        """Test a wide dependency tree (many projects depending on one)."""
        graph = DependencyGraph()
        graph.add_project("core")

        for i in range(10):
            graph.add_project(f"module-{i:02d}", ["core"])

        sorter = TopologicalSorter(graph)
        result = sorter.sort()

        # Core must be first
        assert result[0] == "core"

        # All modules should come after core
        for i in range(10):
            assert result.index(f"module-{i:02d}") > 0

        # Modules should be in alphabetical order
        modules = [p for p in result if p.startswith("module-")]
        assert modules == sorted(modules)
