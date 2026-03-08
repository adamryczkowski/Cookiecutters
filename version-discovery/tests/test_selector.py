"""Tests for the selector module."""

import pytest
from spack_version_discovery.models import (
    ToolRequirement,
    VersionInfo,
    VersionSource,
)
from spack_version_discovery.selector import VersionSelector


class TestVersionSelector:
    """Tests for VersionSelector class."""

    @pytest.fixture
    def selector(self) -> VersionSelector:
        """Create a VersionSelector instance."""
        return VersionSelector()

    @pytest.fixture
    def sample_versions(self) -> list[VersionInfo]:
        """Create sample versions for testing."""
        return [
            VersionInfo(
                version="3.9.0",
                source=VersionSource.SYSTEM_PATH,
                priority=100,
            ),
            VersionInfo(
                version="3.10.0",
                source=VersionSource.SYSTEM_PATH,
                priority=100,
            ),
            VersionInfo(
                version="3.10.5",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
            VersionInfo(
                version="3.11.0",
                source=VersionSource.SPACK_BUILDCACHE,
                priority=70,
                is_installed=False,
            ),
            VersionInfo(
                version="3.12.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
        ]

    def test_filter_by_constraint_gte(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test filtering with >= constraint."""
        filtered = selector.filter_by_constraint(sample_versions, ">=3.10")
        versions = [v.version for v in filtered]
        assert "3.9.0" not in versions
        assert "3.10.0" in versions
        assert "3.10.5" in versions
        assert "3.11.0" in versions
        assert "3.12.0" in versions

    def test_filter_by_constraint_gt(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test filtering with > constraint."""
        filtered = selector.filter_by_constraint(sample_versions, ">3.10.0")
        versions = [v.version for v in filtered]
        assert "3.9.0" not in versions
        assert "3.10.0" not in versions
        assert "3.10.5" in versions
        assert "3.11.0" in versions

    def test_filter_by_constraint_lte(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test filtering with <= constraint."""
        filtered = selector.filter_by_constraint(sample_versions, "<=3.10.5")
        versions = [v.version for v in filtered]
        assert "3.9.0" in versions
        assert "3.10.0" in versions
        assert "3.10.5" in versions
        assert "3.11.0" not in versions

    def test_filter_by_constraint_lt(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test filtering with < constraint."""
        filtered = selector.filter_by_constraint(sample_versions, "<3.11.0")
        versions = [v.version for v in filtered]
        assert "3.9.0" in versions
        assert "3.10.0" in versions
        assert "3.10.5" in versions
        assert "3.11.0" not in versions

    def test_filter_by_constraint_eq(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test filtering with == constraint."""
        filtered = selector.filter_by_constraint(sample_versions, "==3.10.0")
        versions = [v.version for v in filtered]
        assert len(versions) == 1
        assert "3.10.0" in versions

    def test_filter_by_constraint_compatible(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test filtering with ~= (compatible) constraint."""
        filtered = selector.filter_by_constraint(sample_versions, "~=3.10.0")
        versions = [v.version for v in filtered]
        # ~=3.10.0 means >=3.10.0, <3.11.0
        assert "3.9.0" not in versions
        assert "3.10.0" in versions
        assert "3.10.5" in versions
        assert "3.11.0" not in versions

    def test_filter_by_constraint_caret(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test filtering with ^ (caret) constraint."""
        filtered = selector.filter_by_constraint(sample_versions, "^3.10.0")
        versions = [v.version for v in filtered]
        # ^3.10.0 means >=3.10.0, <4.0.0
        assert "3.9.0" not in versions
        assert "3.10.0" in versions
        assert "3.10.5" in versions
        assert "3.11.0" in versions
        assert "3.12.0" in versions

    def test_filter_by_constraint_compound(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test filtering with compound constraint."""
        filtered = selector.filter_by_constraint(sample_versions, ">=3.10,<3.12")
        versions = [v.version for v in filtered]
        assert "3.9.0" not in versions
        assert "3.10.0" in versions
        assert "3.10.5" in versions
        assert "3.11.0" in versions
        assert "3.12.0" not in versions

    def test_select_prefers_installed(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test that select prefers installed versions."""
        requirement = ToolRequirement(
            name="python",
            version_constraint=">=3.10",
            prefer_installed=True,
        )
        selected = selector.select(sample_versions, requirement)
        assert selected is not None
        assert selected.version == "3.10.5"  # Installed version
        assert selected.is_installed is True

    def test_select_by_priority(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test that select uses priority when prefer_installed is False."""
        requirement = ToolRequirement(
            name="python",
            version_constraint=">=3.10",
            prefer_installed=False,
        )
        selected = selector.select(sample_versions, requirement)
        assert selected is not None
        # Should select highest priority among matching versions
        # 3.10.0 has priority 100, which is highest
        assert selected.version == "3.10.0"

    def test_select_no_matching_versions(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test select returns None when no versions match."""
        requirement = ToolRequirement(
            name="python",
            version_constraint=">=4.0",
        )
        selected = selector.select(sample_versions, requirement)
        assert selected is None

    def test_select_empty_versions(self, selector: VersionSelector) -> None:
        """Test select returns None for empty version list."""
        requirement = ToolRequirement(
            name="python",
            version_constraint=">=3.10",
        )
        selected = selector.select([], requirement)
        assert selected is None

    def test_select_highest_version_on_tie(self, selector: VersionSelector) -> None:
        """Test that highest version is selected on priority tie."""
        versions = [
            VersionInfo(
                version="3.10.0",
                source=VersionSource.SYSTEM_PATH,
                priority=100,
                is_installed=True,
            ),
            VersionInfo(
                version="3.11.0",
                source=VersionSource.SYSTEM_PATH,
                priority=100,
                is_installed=True,
            ),
        ]
        requirement = ToolRequirement(
            name="python",
            version_constraint=">=3.10",
            prefer_installed=True,
        )
        selected = selector.select(versions, requirement)
        assert selected is not None
        assert selected.version == "3.11.0"

    def test_filter_empty_constraint(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test filtering with empty constraint returns all versions."""
        filtered = selector.filter_by_constraint(sample_versions, "")
        assert len(filtered) == len(sample_versions)

    def test_filter_whitespace_constraint(
        self, selector: VersionSelector, sample_versions: list[VersionInfo]
    ) -> None:
        """Test filtering with whitespace constraint returns all versions."""
        filtered = selector.filter_by_constraint(sample_versions, "   ")
        assert len(filtered) == len(sample_versions)


class TestVersionTuple:
    """Tests for version tuple conversion."""

    @pytest.fixture
    def selector(self) -> VersionSelector:
        """Create a VersionSelector instance."""
        return VersionSelector()

    def test_version_tuple_simple(self, selector: VersionSelector) -> None:
        """Test converting simple version strings."""
        assert selector._version_tuple("3.10.0") == (3, 10, 0)
        assert selector._version_tuple("3.10") == (3, 10)
        assert selector._version_tuple("3") == (3,)

    def test_version_tuple_with_prerelease(self, selector: VersionSelector) -> None:
        """Test converting version strings with prerelease."""
        # Only numeric parts are extracted
        assert selector._version_tuple("3.10.0rc1") == (3, 10, 0, 1)
        assert selector._version_tuple("3.10.0a1") == (3, 10, 0, 1)
        assert selector._version_tuple("3.10.0b2") == (3, 10, 0, 2)

    def test_version_tuple_comparison(self, selector: VersionSelector) -> None:
        """Test that version tuples compare correctly."""
        assert selector._version_tuple("3.10.0") > selector._version_tuple("3.9.0")
        assert selector._version_tuple("3.10.0") < selector._version_tuple("3.11.0")
        assert selector._version_tuple("3.10.0") == selector._version_tuple("3.10.0")
        assert selector._version_tuple("3.10.1") > selector._version_tuple("3.10.0")


class TestVersionCompatibility:
    """Tests for version compatibility checking."""

    @pytest.fixture
    def selector(self) -> VersionSelector:
        """Create a VersionSelector instance."""
        return VersionSelector()

    def test_gcc_major_version_compatibility(self, selector: VersionSelector) -> None:
        """Test that GCC only requires major version match."""
        # Same major version is compatible
        assert selector._is_version_compatible((15, 2, 0), (15,), "gcc")
        assert selector._is_version_compatible((15, 1, 0), (15, 2, 0), "gcc")
        assert selector._is_version_compatible((15,), (15, 2, 0), "gcc")

        # Different major version is not compatible
        assert not selector._is_version_compatible((14, 2, 0), (15,), "gcc")
        assert not selector._is_version_compatible((16, 0, 0), (15, 2, 0), "gcc")

    def test_llvm_major_version_compatibility(self, selector: VersionSelector) -> None:
        """Test that LLVM only requires major version match."""
        # Same major version is compatible
        assert selector._is_version_compatible((21, 1, 4), (21,), "llvm")
        assert selector._is_version_compatible((21, 0, 0), (21, 1, 8), "llvm")

        # Different major version is not compatible
        assert not selector._is_version_compatible((20, 1, 8), (21,), "llvm")
        assert not selector._is_version_compatible((22, 0, 0), (21, 1, 8), "llvm")

    def test_python_major_minor_compatibility(self, selector: VersionSelector) -> None:
        """Test that Python requires major.minor match."""
        # Same major.minor is compatible
        assert selector._is_version_compatible((3, 12, 5), (3, 12), "python")
        assert selector._is_version_compatible((3, 12, 0), (3, 12, 5), "python")

        # Different minor version is not compatible
        assert not selector._is_version_compatible((3, 11, 5), (3, 12), "python")
        assert not selector._is_version_compatible((3, 13, 0), (3, 12, 5), "python")

    def test_node_major_version_compatibility(self, selector: VersionSelector) -> None:
        """Test that Node.js only requires major version match."""
        assert selector._is_version_compatible((20, 10, 0), (20,), "node")
        assert selector._is_version_compatible((20, 5, 0), (20, 10, 0), "node-js")
        assert not selector._is_version_compatible((18, 0, 0), (20,), "nodejs")

    def test_openjdk_major_version_compatibility(self, selector: VersionSelector) -> None:
        """Test that OpenJDK only requires major version match."""
        assert selector._is_version_compatible((21, 0, 3), (21,), "openjdk")
        assert selector._is_version_compatible((21, 0, 1), (21, 0, 3), "java")
        assert not selector._is_version_compatible((17, 0, 0), (21,), "jdk")

    def test_cmake_major_minor_compatibility(self, selector: VersionSelector) -> None:
        """Test that CMake requires major.minor match (default behavior)."""
        assert selector._is_version_compatible((3, 28, 3), (3, 28), "cmake")
        assert selector._is_version_compatible((3, 28, 0), (3, 28, 3), "cmake")
        assert not selector._is_version_compatible((3, 27, 0), (3, 28), "cmake")


class TestAutoSelect:
    """Tests for the auto_select algorithm."""

    @pytest.fixture
    def selector(self) -> VersionSelector:
        """Create a VersionSelector instance."""
        return VersionSelector()

    def test_auto_select_prefers_local_compatible(self, selector: VersionSelector) -> None:
        """Test that auto_select prefers local compatible versions."""
        versions = [
            VersionInfo(
                version="21.1.4",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
            VersionInfo(
                version="21.1.8",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
            VersionInfo(
                version="20.1.8",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
        ]
        requirement = ToolRequirement(name="llvm", version_constraint=">=20")

        # Should select the installed 21.1.4 even though 21.1.8 is available in repo
        selected = selector.auto_select(versions, requirement, "llvm")
        assert selected is not None
        assert selected.version == "21.1.4"
        assert selected.source == VersionSource.SPACK_INSTALLED

    def test_auto_select_excludes_system_path(self, selector: VersionSelector) -> None:
        """Test that auto_select excludes system_path versions (not reproducible).

        DESIGN DECISION: auto_select is for non-interactive/CI purposes and
        should NEVER use system PATH versions because they are not reproducible.
        System versions vary between machines and can change unexpectedly.
        """
        versions = [
            VersionInfo(
                version="15.1.0",
                source=VersionSource.SYSTEM_PATH,
                priority=100,
                is_installed=True,
            ),
            VersionInfo(
                version="15.2.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
        ]
        requirement = ToolRequirement(name="gcc", version_constraint=">=15")

        # Should select repository version, NOT system_path (system_path is excluded)
        selected = selector.auto_select(versions, requirement, "gcc")
        assert selected is not None
        assert selected.version == "15.2.0"
        assert selected.source == VersionSource.SPACK_REPOSITORY

    def test_auto_select_falls_back_to_buildcache(self, selector: VersionSelector) -> None:
        """Test that auto_select falls back to buildcache when no local version."""
        versions = [
            VersionInfo(
                version="3.12.5",
                source=VersionSource.SPACK_BUILDCACHE,
                priority=70,
                is_installed=False,
            ),
            VersionInfo(
                version="3.12.8",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
        ]
        requirement = ToolRequirement(name="python", version_constraint=">=3.12")

        # Should select buildcache version (quick install)
        selected = selector.auto_select(versions, requirement, "python")
        assert selected is not None
        assert selected.version == "3.12.5"
        assert selected.source == VersionSource.SPACK_BUILDCACHE

    def test_auto_select_falls_back_to_repository(self, selector: VersionSelector) -> None:
        """Test that auto_select falls back to repository when nothing else available."""
        versions = [
            VersionInfo(
                version="3.28.3",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
        ]
        requirement = ToolRequirement(name="cmake", version_constraint=">=3.28")

        # Should select repository version
        selected = selector.auto_select(versions, requirement, "cmake")
        assert selected is not None
        assert selected.version == "3.28.3"
        assert selected.source == VersionSource.SPACK_REPOSITORY

    def test_auto_select_filters_prerelease(self, selector: VersionSelector) -> None:
        """Test that auto_select filters out pre-release versions."""
        versions = [
            VersionInfo(
                version="3.13.0alpha1",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
            VersionInfo(
                version="3.12.5",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
        ]
        requirement = ToolRequirement(name="python", version_constraint=">=3.12")

        # Should select stable version, not alpha
        selected = selector.auto_select(versions, requirement, "python")
        assert selected is not None
        assert selected.version == "3.12.5"

    def test_auto_select_respects_constraint(self, selector: VersionSelector) -> None:
        """Test that auto_select respects version constraints."""
        versions = [
            VersionInfo(
                version="3.11.5",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
            VersionInfo(
                version="3.12.5",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
        ]
        requirement = ToolRequirement(name="python", version_constraint=">=3.12")

        # Should not select 3.11.5 even though it's installed (doesn't match constraint)
        selected = selector.auto_select(versions, requirement, "python")
        assert selected is not None
        assert selected.version == "3.12.5"

    def test_auto_select_empty_versions(self, selector: VersionSelector) -> None:
        """Test that auto_select returns None for empty version list."""
        requirement = ToolRequirement(name="python", version_constraint=">=3.12")
        selected = selector.auto_select([], requirement, "python")
        assert selected is None

    def test_auto_select_no_matching_constraint(self, selector: VersionSelector) -> None:
        """Test that auto_select returns None when no versions match constraint."""
        versions = [
            VersionInfo(
                version="3.11.5",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
        ]
        requirement = ToolRequirement(name="python", version_constraint=">=3.12")
        selected = selector.auto_select(versions, requirement, "python")
        assert selected is None

    def test_auto_select_picks_highest_compatible_local(self, selector: VersionSelector) -> None:
        """Test that auto_select picks highest compatible version among local versions."""
        versions = [
            VersionInfo(
                version="21.0.0",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
            VersionInfo(
                version="21.1.4",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
            VersionInfo(
                version="20.1.8",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
        ]
        requirement = ToolRequirement(name="llvm", version_constraint=">=20")

        # Should select highest compatible version (21.1.4)
        selected = selector.auto_select(versions, requirement, "llvm")
        assert selected is not None
        assert selected.version == "21.1.4"


class TestSafeRepositoryVersion:
    """Tests for _find_safe_repository_version method."""

    @pytest.fixture
    def selector(self) -> VersionSelector:
        """Create a VersionSelector instance."""
        return VersionSelector()

    def test_safe_repo_version_skips_highest_major_for_node(
        self, selector: VersionSelector
    ) -> None:
        """Test that safe repo version skips the highest major group for node-js."""
        versions = [
            VersionInfo(
                version="25.2.1",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
            VersionInfo(
                version="25.1.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
            VersionInfo(
                version="24.2.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
            VersionInfo(
                version="24.1.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
        ]
        # For node-js, groups by major version
        # Should skip 25.x (highest major) and return highest from 24.x
        selected = selector._find_safe_repository_version(versions, "node-js")
        assert selected is not None
        assert selected.version == "24.2.0"

    def test_safe_repo_version_single_minor_returns_second_highest(
        self, selector: VersionSelector
    ) -> None:
        """Test that with single major.minor group, returns second-highest version."""
        versions = [
            VersionInfo(
                version="3.4.7",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
            VersionInfo(
                version="3.4.5",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
            VersionInfo(
                version="3.4.3",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
        ]
        # Should return second-highest (3.4.5)
        selected = selector._find_safe_repository_version(versions, "ruby")
        assert selected is not None
        assert selected.version == "3.4.5"

    def test_safe_repo_version_single_version_returns_it(self, selector: VersionSelector) -> None:
        """Test that with only one version, returns it."""
        versions = [
            VersionInfo(
                version="3.4.7",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
        ]
        selected = selector._find_safe_repository_version(versions, "ruby")
        assert selected is not None
        assert selected.version == "3.4.7"

    def test_safe_repo_version_empty_returns_none(self, selector: VersionSelector) -> None:
        """Test that empty list returns None."""
        selected = selector._find_safe_repository_version([], "ruby")
        assert selected is None

    def test_safe_repo_version_filters_prerelease(self, selector: VersionSelector) -> None:
        """Test that prerelease versions are filtered out."""
        versions = [
            VersionInfo(
                version="25.0.0-beta",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
            VersionInfo(
                version="24.2.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
            VersionInfo(
                version="24.1.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
        ]
        # Should skip beta and return from 24.x (second group after filtering)
        # Since 25.0.0-beta is filtered, 24.x becomes the only group
        # With only one group, return second-highest (24.1.0)
        selected = selector._find_safe_repository_version(versions, "node-js")
        assert selected is not None
        assert selected.version == "24.1.0"

    def test_auto_select_uses_safe_repo_version(self, selector: VersionSelector) -> None:
        """Test that auto_select uses safe repo version when no installed versions."""
        versions = [
            VersionInfo(
                version="25.2.1",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
            VersionInfo(
                version="24.2.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
            VersionInfo(
                version="24.1.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
            ),
        ]
        requirement = ToolRequirement(name="node-js", version_constraint=">=24")
        # Should use safe repo version (24.2.0) instead of highest (25.2.1)
        selected = selector.auto_select(versions, requirement, "node-js")
        assert selected is not None
        assert selected.version == "24.2.0"


class TestUseSystemFlag:
    """Tests for the use_system flag behavior.

    DESIGN DECISION (2026-01-19):
    =============================
    auto_select is for non-interactive/CI purposes and NEVER uses system PATH
    versions because they are not reproducible. System versions vary between
    machines and can change unexpectedly (e.g., OS updates, user modifications).

    The `use_system` flag is ONLY for interactive mode where the user explicitly
    chooses to use a system version. In auto_select, we ignore this flag and
    always exclude system versions.

    These tests verify that auto_select correctly ignores the use_system flag
    and always excludes system_path versions.
    """

    @pytest.fixture
    def selector(self) -> VersionSelector:
        """Create a VersionSelector instance."""
        return VersionSelector()

    def test_use_system_true_ignored_by_auto_select(self, selector: VersionSelector) -> None:
        """Test that use_system=True is ignored by auto_select (uses spack_installed)."""
        versions = [
            VersionInfo(
                version="25.2.1",
                source=VersionSource.SYSTEM_PATH,
                priority=100,
                is_installed=True,
            ),
            VersionInfo(
                version="24.2.0",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
        ]
        # use_system=True is ignored by auto_select - should use spack_installed
        requirement = ToolRequirement(
            name="node-js",
            version_constraint=">=24",
            use_system=True,
        )
        selected = selector.auto_select(versions, requirement, "node-js")
        assert selected is not None
        # auto_select excludes system_path, so uses spack_installed
        assert selected.version == "24.2.0"
        assert selected.source == VersionSource.SPACK_INSTALLED

    def test_use_system_false_prefers_spack_installed(self, selector: VersionSelector) -> None:
        """Test that use_system=False prefers spack_installed over system_path."""
        versions = [
            VersionInfo(
                version="25.2.1",
                source=VersionSource.SYSTEM_PATH,
                priority=100,
                is_installed=True,
            ),
            VersionInfo(
                version="24.2.0",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
        ]
        # With use_system=False (default), should prefer spack_installed (24.2.0)
        requirement = ToolRequirement(
            name="node-js",
            version_constraint=">=24",
            use_system=False,
        )
        selected = selector.auto_select(versions, requirement, "node-js")
        assert selected is not None
        assert selected.version == "24.2.0"
        assert selected.source == VersionSource.SPACK_INSTALLED

    def test_use_system_default_is_false(self, selector: VersionSelector) -> None:
        """Test that use_system defaults to False."""
        requirement = ToolRequirement(name="python", version_constraint=">=3.12")
        assert requirement.use_system is False

    def test_use_system_true_falls_back_to_spack_installed(self, selector: VersionSelector) -> None:
        """Test that use_system=True falls back to spack_installed when no system_path."""
        versions = [
            VersionInfo(
                version="24.2.0",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
            VersionInfo(
                version="25.0.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
        ]
        requirement = ToolRequirement(
            name="node-js",
            version_constraint=">=24",
            use_system=True,
        )
        # No system_path available, should use spack_installed
        selected = selector.auto_select(versions, requirement, "node-js")
        assert selected is not None
        assert selected.version == "24.2.0"
        assert selected.source == VersionSource.SPACK_INSTALLED

    def test_auto_select_returns_none_when_only_system_path(
        self, selector: VersionSelector
    ) -> None:
        """Test that auto_select returns None when only system_path is available."""
        versions = [
            VersionInfo(
                version="25.2.1",
                source=VersionSource.SYSTEM_PATH,
                priority=100,
                is_installed=True,
            ),
        ]
        requirement = ToolRequirement(
            name="node-js",
            version_constraint=">=24",
            use_system=False,
        )
        # Only system_path available - auto_select returns None (not reproducible)
        selected = selector.auto_select(versions, requirement, "node-js")
        assert selected is None

    def test_auto_select_uses_buildcache_over_system_path(self, selector: VersionSelector) -> None:
        """Test that auto_select uses buildcache, excluding system_path."""
        versions = [
            VersionInfo(
                version="24.2.0",
                source=VersionSource.SYSTEM_PATH,
                priority=100,
                is_installed=True,
            ),
            VersionInfo(
                version="25.0.0",
                source=VersionSource.SPACK_BUILDCACHE,
                priority=70,
                is_installed=False,
            ),
        ]
        requirement = ToolRequirement(
            name="node-js",
            version_constraint=">=24",
            use_system=True,  # Ignored by auto_select
        )
        # auto_select excludes system_path, uses buildcache
        selected = selector.auto_select(versions, requirement, "node-js")
        assert selected is not None
        assert selected.version == "25.0.0"
        assert selected.source == VersionSource.SPACK_BUILDCACHE

    def test_auto_select_uses_spack_installed_ignoring_system(
        self, selector: VersionSelector
    ) -> None:
        """Test that auto_select uses spack_installed, ignoring system_path."""
        # Scenario: User has node 25.2.1 via mise, Spack has 24.2.0 installed
        # auto_select should use spack_installed (reproducible) not system_path
        versions = [
            VersionInfo(
                version="25.2.1",
                source=VersionSource.SYSTEM_PATH,
                priority=100,
                is_installed=True,
            ),
            VersionInfo(
                version="24.2.0",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
            VersionInfo(
                version="25.0.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
        ]
        # use_system=True is ignored by auto_select
        requirement = ToolRequirement(
            name="node-js",
            version_constraint=">=24",
            use_system=True,
        )
        selected = selector.auto_select(versions, requirement, "node-js")
        assert selected is not None
        # auto_select excludes system_path, uses spack_installed
        assert selected.version == "24.2.0"
        assert selected.source == VersionSource.SPACK_INSTALLED

    def test_use_system_dependency_tool_scenario(self, selector: VersionSelector) -> None:
        """Test realistic scenario for dependency tool (gcc for Spack builds)."""
        # Scenario: User has gcc 14 from system, Spack has gcc 15 installed
        # For dependency tools, we want to use the Spack version for consistency
        versions = [
            VersionInfo(
                version="14.2.0",
                source=VersionSource.SYSTEM_PATH,
                priority=100,
                is_installed=True,
            ),
            VersionInfo(
                version="15.2.0",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
        ]
        # Dependency tool with use_system=False (default)
        requirement = ToolRequirement(
            name="gcc",
            version_constraint=">=14",
            use_system=False,
        )
        selected = selector.auto_select(versions, requirement, "gcc")
        assert selected is not None
        assert selected.version == "15.2.0"
        assert selected.source == VersionSource.SPACK_INSTALLED


class TestAutoSelectPreferredSources:
    """Tests for auto_select with preferred_sources parameter.

    When a template declares it uses a particular package manager (e.g., brew),
    the preferred_sources parameter tells auto_select to try those sources first.
    This prevents selecting a source that may fail to build (e.g., Spack cairo
    with GCC 15+) when a working alternative (brew) is available.
    """

    @pytest.fixture()
    def selector(self) -> VersionSelector:
        return VersionSelector()

    def test_preferred_brew_installed_over_spack_installed(self, selector: VersionSelector) -> None:
        """When brew is preferred, brew installed wins over spack installed."""
        versions = [
            VersionInfo(
                version="1.18.4",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
            VersionInfo(
                version="1.18.2",
                source=VersionSource.BREW,
                priority=82,
                is_installed=True,
            ),
        ]
        requirement = ToolRequirement(name="cairo", version_constraint=">=1.16")

        # Without preferred_sources: spack wins (higher version)
        selected = selector.auto_select(versions, requirement, "cairo")
        assert selected is not None
        assert selected.source == VersionSource.SPACK_INSTALLED

        # With preferred_sources=[BREW]: brew wins
        selected = selector.auto_select(
            versions,
            requirement,
            "cairo",
            preferred_sources=[VersionSource.BREW, VersionSource.BREW_REMOTE],
        )
        assert selected is not None
        assert selected.source == VersionSource.BREW
        assert selected.version == "1.18.2"

    def test_preferred_brew_remote_over_spack_repository(self, selector: VersionSelector) -> None:
        """Brew preferred, nothing installed: brew_remote wins over spack_repository."""
        versions = [
            VersionInfo(
                version="1.18.4",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
            VersionInfo(
                version="1.18.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
            VersionInfo(
                version="1.18.2",
                source=VersionSource.BREW_REMOTE,
                priority=72,
                is_installed=False,
            ),
        ]
        requirement = ToolRequirement(name="cairo", version_constraint=">=1.16")

        # With preferred_sources=[BREW, BREW_REMOTE]: brew_remote wins
        selected = selector.auto_select(
            versions,
            requirement,
            "cairo",
            preferred_sources=[VersionSource.BREW, VersionSource.BREW_REMOTE],
        )
        assert selected is not None
        assert selected.source == VersionSource.BREW_REMOTE
        assert selected.version == "1.18.2"

    def test_preferred_sources_falls_through_when_no_match(self, selector: VersionSelector) -> None:
        """When preferred sources have no versions, falls through to normal algorithm."""
        versions = [
            VersionInfo(
                version="1.18.4",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
        ]
        requirement = ToolRequirement(name="cairo", version_constraint=">=1.16")

        # Prefer brew, but only spack is available - should fall through to spack
        selected = selector.auto_select(
            versions,
            requirement,
            "cairo",
            preferred_sources=[VersionSource.BREW, VersionSource.BREW_REMOTE],
        )
        assert selected is not None
        assert selected.source == VersionSource.SPACK_INSTALLED
        assert selected.version == "1.18.4"

    def test_no_preferred_sources_backward_compatible(self, selector: VersionSelector) -> None:
        """Without preferred_sources, behavior is identical to before."""
        versions = [
            VersionInfo(
                version="1.18.4",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
            VersionInfo(
                version="1.18.2",
                source=VersionSource.BREW,
                priority=82,
                is_installed=True,
            ),
        ]
        requirement = ToolRequirement(name="cairo", version_constraint=">=1.16")

        # No preferred_sources: highest version wins (spack 1.18.4)
        selected = selector.auto_select(versions, requirement, "cairo")
        assert selected is not None
        assert selected.source == VersionSource.SPACK_INSTALLED
        assert selected.version == "1.18.4"

    def test_preferred_sources_none_is_same_as_omitted(self, selector: VersionSelector) -> None:
        """Passing preferred_sources=None is same as not passing it."""
        versions = [
            VersionInfo(
                version="1.18.4",
                source=VersionSource.SPACK_INSTALLED,
                priority=90,
                is_installed=True,
            ),
        ]
        requirement = ToolRequirement(name="cairo", version_constraint=">=1.16")

        selected = selector.auto_select(versions, requirement, "cairo", preferred_sources=None)
        assert selected is not None
        assert selected.source == VersionSource.SPACK_INSTALLED

    def test_cairo_scenario_brew_over_spack_repository(self, selector: VersionSelector) -> None:
        """Reproduce the real cairo scenario: spack_repository fails, brew should win.

        This is the exact scenario from the bug report: cairo is available from
        both spack_repository and brew_remote, but spack can't build it with GCC 15+.
        When the template supports brew, brew_remote should be preferred.
        """
        versions = [
            # Spack has multiple versions but can't build with GCC 15+
            VersionInfo(
                version="1.18.4",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
            VersionInfo(
                version="1.16.0",
                source=VersionSource.SPACK_REPOSITORY,
                priority=50,
                is_installed=False,
            ),
            # Brew has it and it works
            VersionInfo(
                version="1.18.2",
                source=VersionSource.BREW_REMOTE,
                priority=72,
                is_installed=False,
            ),
        ]
        requirement = ToolRequirement(name="cairo", version_constraint=">=1.16")

        # With brew preferred: brew_remote wins, avoiding the spack build failure
        selected = selector.auto_select(
            versions,
            requirement,
            "cairo",
            preferred_sources=[VersionSource.BREW, VersionSource.BREW_REMOTE],
        )
        assert selected is not None
        assert selected.source == VersionSource.BREW_REMOTE
        assert selected.version == "1.18.2"
