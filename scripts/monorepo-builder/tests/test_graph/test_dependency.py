"""Tests for the DependencyGraph class."""

from __future__ import annotations

import pytest

from monorepo_builder.core.exceptions import CircularDependencyError
from monorepo_builder.graph.dependency import DependencyGraph


class TestDependencyGraphBasics:
    """Test basic DependencyGraph operations."""

    def test_empty_graph(self) -> None:
        """Test that a new graph is empty."""
        graph = DependencyGraph()
        assert len(graph) == 0
        assert graph.projects == set()
        assert graph.edge_count == 0

    def test_add_project_without_dependencies(self) -> None:
        """Test adding a project with no dependencies."""
        graph = DependencyGraph()
        graph.add_project("lib-core")

        assert len(graph) == 1
        assert "lib-core" in graph
        assert graph.has_project("lib-core")
        assert graph.get_dependencies("lib-core") == set()
        assert graph.get_dependents("lib-core") == set()

    def test_add_project_with_dependencies(self) -> None:
        """Test adding a project with dependencies."""
        graph = DependencyGraph()
        graph.add_project("lib-core")
        graph.add_project("app-main", ["lib-core"])

        assert len(graph) == 2
        assert graph.get_dependencies("app-main") == {"lib-core"}
        assert graph.get_dependents("lib-core") == {"app-main"}

    def test_add_project_creates_dependency_nodes(self) -> None:
        """Test that adding a project creates nodes for its dependencies."""
        graph = DependencyGraph()
        graph.add_project("app-main", ["lib-core", "lib-utils"])

        assert len(graph) == 3
        assert "lib-core" in graph
        assert "lib-utils" in graph

    def test_add_multiple_dependencies(self) -> None:
        """Test adding a project with multiple dependencies."""
        graph = DependencyGraph()
        graph.add_project("lib-core")
        graph.add_project("lib-utils")
        graph.add_project("app-main", ["lib-core", "lib-utils"])

        assert graph.get_dependencies("app-main") == {"lib-core", "lib-utils"}
        assert graph.edge_count == 2


class TestDependencyGraphRemoval:
    """Test project removal from DependencyGraph."""

    def test_remove_project(self) -> None:
        """Test removing a project."""
        graph = DependencyGraph()
        graph.add_project("lib-core")
        graph.add_project("app-main", ["lib-core"])

        graph.remove_project("app-main")

        assert len(graph) == 1
        assert "app-main" not in graph
        assert graph.get_dependents("lib-core") == set()

    def test_remove_dependency_project(self) -> None:
        """Test removing a project that others depend on."""
        graph = DependencyGraph()
        graph.add_project("lib-core")
        graph.add_project("app-main", ["lib-core"])

        graph.remove_project("lib-core")

        assert len(graph) == 1
        assert "lib-core" not in graph
        assert graph.get_dependencies("app-main") == set()

    def test_remove_nonexistent_project(self) -> None:
        """Test removing a project that doesn't exist."""
        graph = DependencyGraph()
        graph.add_project("lib-core")

        # Should not raise
        graph.remove_project("nonexistent")
        assert len(graph) == 1


class TestDependencyGraphQueries:
    """Test dependency query methods."""

    def test_get_all_dependencies(self) -> None:
        """Test getting all transitive dependencies."""
        graph = DependencyGraph()
        graph.add_project("lib-base")
        graph.add_project("lib-core", ["lib-base"])
        graph.add_project("app-main", ["lib-core"])

        # app-main depends on lib-core, which depends on lib-base
        all_deps = graph.get_all_dependencies("app-main")
        assert all_deps == {"lib-core", "lib-base"}

    def test_get_all_dependents(self) -> None:
        """Test getting all transitive dependents."""
        graph = DependencyGraph()
        graph.add_project("lib-base")
        graph.add_project("lib-core", ["lib-base"])
        graph.add_project("app-main", ["lib-core"])

        # lib-base is depended on by lib-core, which is depended on by app-main
        all_dependents = graph.get_all_dependents("lib-base")
        assert all_dependents == {"lib-core", "app-main"}

    def test_get_roots(self) -> None:
        """Test getting root projects (no dependencies)."""
        graph = DependencyGraph()
        graph.add_project("lib-base")
        graph.add_project("lib-utils")
        graph.add_project("lib-core", ["lib-base"])
        graph.add_project("app-main", ["lib-core", "lib-utils"])

        roots = graph.get_roots()
        assert roots == {"lib-base", "lib-utils"}

    def test_get_leaves(self) -> None:
        """Test getting leaf projects (no dependents)."""
        graph = DependencyGraph()
        graph.add_project("lib-base")
        graph.add_project("lib-core", ["lib-base"])
        graph.add_project("app-main", ["lib-core"])
        graph.add_project("docs")

        leaves = graph.get_leaves()
        assert leaves == {"app-main", "docs"}


class TestCircularDependencyDetection:
    """Test circular dependency detection."""

    def test_no_cycle_in_linear_chain(self) -> None:
        """Test that a linear chain has no cycle."""
        graph = DependencyGraph()
        graph.add_project("a")
        graph.add_project("b", ["a"])
        graph.add_project("c", ["b"])

        assert not graph.has_cycle()

    def test_no_cycle_in_diamond(self) -> None:
        """Test that a diamond dependency has no cycle."""
        graph = DependencyGraph()
        graph.add_project("base")
        graph.add_project("left", ["base"])
        graph.add_project("right", ["base"])
        graph.add_project("top", ["left", "right"])

        assert not graph.has_cycle()

    def test_detect_direct_cycle(self) -> None:
        """Test detecting a direct cycle (A -> B -> A)."""
        graph = DependencyGraph()
        graph.add_project("a")
        graph.add_project("b", ["a"])

        with pytest.raises(CircularDependencyError) as exc_info:
            graph.add_project("a", ["b"])

        assert "a" in exc_info.value.cycle
        assert "b" in exc_info.value.cycle

    def test_detect_self_cycle(self) -> None:
        """Test detecting a self-referential cycle (A -> A)."""
        graph = DependencyGraph()

        with pytest.raises(CircularDependencyError) as exc_info:
            graph.add_project("a", ["a"])

        assert "a" in exc_info.value.cycle

    def test_detect_indirect_cycle(self) -> None:
        """Test detecting an indirect cycle (A -> B -> C -> A)."""
        graph = DependencyGraph()
        graph.add_project("a")
        graph.add_project("b", ["a"])
        graph.add_project("c", ["b"])

        with pytest.raises(CircularDependencyError) as exc_info:
            graph.add_project("a", ["c"])

        cycle = exc_info.value.cycle
        assert len(cycle) >= 3
        # Cycle should contain all three nodes
        assert set(cycle[:-1]) == {"a", "b", "c"}

    def test_cycle_detection_rollback(self) -> None:
        """Test that failed cycle addition is rolled back."""
        graph = DependencyGraph()
        graph.add_project("a")
        graph.add_project("b", ["a"])

        original_deps = graph.get_dependencies("a").copy()

        with pytest.raises(CircularDependencyError):
            graph.add_project("a", ["b"])

        # Graph should be unchanged
        assert graph.get_dependencies("a") == original_deps


class TestDependencyGraphSerialization:
    """Test serialization and deserialization."""

    def test_to_dict(self) -> None:
        """Test converting graph to dictionary."""
        graph = DependencyGraph()
        graph.add_project("lib-core")
        graph.add_project("lib-utils")
        graph.add_project("app-main", ["lib-core", "lib-utils"])

        result = graph.to_dict()

        assert result == {
            "lib-core": [],
            "lib-utils": [],
            "app-main": ["lib-core", "lib-utils"],
        }

    def test_from_dict(self) -> None:
        """Test creating graph from dictionary."""
        data = {
            "lib-core": [],
            "lib-utils": [],
            "app-main": ["lib-core", "lib-utils"],
        }

        graph = DependencyGraph.from_dict(data)

        assert len(graph) == 3
        assert graph.get_dependencies("app-main") == {"lib-core", "lib-utils"}

    def test_from_dict_with_cycle_raises(self) -> None:
        """Test that from_dict raises on cyclic data."""
        data = {
            "a": ["b"],
            "b": ["c"],
            "c": ["a"],
        }

        with pytest.raises(CircularDependencyError):
            DependencyGraph.from_dict(data)

    def test_roundtrip(self) -> None:
        """Test that to_dict and from_dict are inverses."""
        graph = DependencyGraph()
        graph.add_project("lib-base")
        graph.add_project("lib-core", ["lib-base"])
        graph.add_project("app-main", ["lib-core"])

        data = graph.to_dict()
        restored = DependencyGraph.from_dict(data)

        assert restored.to_dict() == data


class TestDependencyGraphValidation:
    """Test dependency validation."""

    def test_validate_all_exist(self) -> None:
        """Test validation when all dependencies exist."""
        graph = DependencyGraph()
        graph.add_project("lib-core")
        graph.add_project("app-main", ["lib-core"])

        errors = graph.validate_dependencies({"lib-core", "app-main"})
        assert errors == []

    def test_validate_missing_dependency(self) -> None:
        """Test validation with missing dependency."""
        graph = DependencyGraph()
        graph.add_project("app-main", ["lib-core"])

        errors = graph.validate_dependencies({"app-main"})

        assert len(errors) == 1
        assert "lib-core" in errors[0]
        assert "does not exist" in errors[0]


class TestDependencyGraphIteration:
    """Test iteration and containment."""

    def test_iter(self) -> None:
        """Test iterating over projects."""
        graph = DependencyGraph()
        graph.add_project("a")
        graph.add_project("b")
        graph.add_project("c")

        projects = set(graph)
        assert projects == {"a", "b", "c"}

    def test_contains(self) -> None:
        """Test containment check."""
        graph = DependencyGraph()
        graph.add_project("a")

        assert "a" in graph
        assert "b" not in graph

    def test_repr(self) -> None:
        """Test string representation."""
        graph = DependencyGraph()
        graph.add_project("a")
        graph.add_project("b", ["a"])

        repr_str = repr(graph)
        assert "DependencyGraph" in repr_str
        assert "a" in repr_str
        assert "b" in repr_str
