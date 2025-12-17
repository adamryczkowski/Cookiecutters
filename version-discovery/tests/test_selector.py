"""Tests for the selector module."""

import pytest

from spack_version_discovery.models import (
    ToolRequirement,
    VersionInfo,
    VersionSource,
)
from spack_version_discovery.selector import VersionSelector, VersionConstraintError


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

    def test_select_highest_version_on_tie(
        self, selector: VersionSelector
    ) -> None:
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
