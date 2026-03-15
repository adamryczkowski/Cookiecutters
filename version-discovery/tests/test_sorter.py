"""Tests for version sorting logic."""

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.sorter import SortingConfig, VersionSorter


def make_version(
    version: str,
    source: VersionSource,
    is_installed: bool = False,
) -> VersionInfo:
    """Helper to create VersionInfo objects for testing."""
    return VersionInfo(
        version=version,
        source=source,
        is_installed=is_installed,
        priority=0,  # Not used by new sorter
    )


class TestSortingConfig:
    """Tests for SortingConfig dataclass."""

    def test_default_values(self):
        config = SortingConfig()
        assert config.blacklist == set()
        assert config.preferred_sources == []
        assert config.only_major_versions is True

    def test_custom_values(self):
        config = SortingConfig(
            blacklist={"spack_repository"},
            preferred_sources=["mise", "pyenv"],
            only_major_versions=False,
        )
        assert config.blacklist == {"spack_repository"}
        assert config.preferred_sources == ["mise", "pyenv"]
        assert config.only_major_versions is False


class TestVersionSorterBlacklist:
    """Tests for blacklist filtering."""

    def test_no_blacklist(self):
        sorter = VersionSorter(SortingConfig())
        versions = [
            make_version("3.12.0", VersionSource.MISE, is_installed=True),
            make_version("3.12.0", VersionSource.SPACK_REPOSITORY),
        ]
        result = sorter._apply_blacklist(versions)
        assert len(result) == 2

    def test_blacklist_single_source(self):
        sorter = VersionSorter(SortingConfig(blacklist={"spack_repository"}))
        versions = [
            make_version("3.12.0", VersionSource.MISE, is_installed=True),
            make_version("3.12.0", VersionSource.SPACK_REPOSITORY),
        ]
        result = sorter._apply_blacklist(versions)
        assert len(result) == 1
        assert result[0].source == VersionSource.MISE

    def test_blacklist_multiple_sources(self):
        sorter = VersionSorter(SortingConfig(blacklist={"spack_repository", "spack_buildcache"}))
        versions = [
            make_version("3.12.0", VersionSource.MISE, is_installed=True),
            make_version("3.12.0", VersionSource.SPACK_REPOSITORY),
            make_version("3.12.0", VersionSource.SPACK_BUILDCACHE),
        ]
        result = sorter._apply_blacklist(versions)
        assert len(result) == 1


class TestVersionSorterMajorVersionFilter:
    """Tests for major version filtering."""

    def test_filter_python_versions(self):
        sorter = VersionSorter(SortingConfig(only_major_versions=True))
        versions = [
            make_version("3.12.0", VersionSource.PYENV),
            make_version("3.12.1", VersionSource.PYENV),
            make_version("3.12.2", VersionSource.PYENV),
            make_version("3.13.0", VersionSource.PYENV),
            make_version("3.13.1", VersionSource.PYENV),
        ]
        result = sorter._filter_major_versions(versions, "python")
        # Should keep only 3.12.2 and 3.13.1 (latest in each major)
        assert len(result) == 2
        version_strs = {v.version for v in result}
        assert version_strs == {"3.12.2", "3.13.1"}

    def test_filter_node_versions(self):
        sorter = VersionSorter(SortingConfig(only_major_versions=True))
        versions = [
            make_version("20.5.0", VersionSource.MISE),
            make_version("20.5.1", VersionSource.MISE),
            make_version("20.6.0", VersionSource.MISE),
            make_version("22.0.0", VersionSource.MISE),
            make_version("22.1.0", VersionSource.MISE),
        ]
        result = sorter._filter_major_versions(versions, "node")
        # Node uses X as major, so should keep 20.6.0 and 22.1.0
        assert len(result) == 2
        version_strs = {v.version for v in result}
        assert version_strs == {"20.6.0", "22.1.0"}

    def test_filter_keeps_only_highest_version_per_major_per_source(self):
        """Test that only the highest version per major PER SOURCE is kept."""
        sorter = VersionSorter(SortingConfig(only_major_versions=True))
        versions = [
            make_version("3.12.0", VersionSource.PYENV),
            make_version("3.12.1", VersionSource.PYENV),
            make_version("3.12.0", VersionSource.MISE),
            make_version("3.12.2", VersionSource.MISE),
        ]
        result = sorter._filter_major_versions(versions, "python")
        # For major 3.12: highest from PYENV is 3.12.1, highest from MISE is 3.12.2
        # Both should be kept (one per source)
        assert len(result) == 2
        version_source_pairs = {(v.version, v.source) for v in result}
        assert version_source_pairs == {
            ("3.12.1", VersionSource.PYENV),
            ("3.12.2", VersionSource.MISE),
        }

    def test_filter_keeps_same_version_from_multiple_sources(self):
        """Test that if multiple sources have the same highest version, all are kept."""
        sorter = VersionSorter(SortingConfig(only_major_versions=True))
        versions = [
            make_version("3.12.2", VersionSource.PYENV),
            make_version("3.12.1", VersionSource.PYENV),
            make_version("3.12.0", VersionSource.MISE),
            make_version("3.12.2", VersionSource.MISE),
        ]
        result = sorter._filter_major_versions(versions, "python")
        # For major 3.12, highest is 3.12.2 - both PYENV and MISE have it
        assert len(result) == 2
        version_strs = {v.version for v in result}
        assert version_strs == {"3.12.2"}
        sources = {v.source for v in result}
        assert sources == {VersionSource.PYENV, VersionSource.MISE}

    def test_disabled_major_version_filter(self):
        sorter = VersionSorter(SortingConfig(only_major_versions=False))
        versions = [
            make_version("3.12.0", VersionSource.PYENV),
            make_version("3.12.1", VersionSource.PYENV),
            make_version("3.12.2", VersionSource.PYENV),
        ]
        requirement = ToolRequirement(name="python")
        result = sorter.filter_and_sort(versions, requirement)
        # All versions should be kept
        assert len(result) == 3

    def test_deduplication_within_same_source_family(self):
        """Test that deduplication only happens within the same source family.

        spack_installed 4.2.0 should filter out spack_repository 4.2.0 (same family),
        but mise 4.2.0 should NOT filter out spack_repository 4.2.0 (different families).
        """
        sorter = VersionSorter(SortingConfig(only_major_versions=True))
        versions = [
            # mise has 4.2.0 installed
            make_version("4.2.0", VersionSource.MISE, is_installed=True),
            # spack_repository also has 4.2.0 available
            make_version("4.2.0", VersionSource.SPACK_REPOSITORY, is_installed=False),
        ]
        result = sorter._filter_major_versions(versions, "cmake")
        # Both should be kept - different source families
        assert len(result) == 2
        sources = {v.source for v in result}
        assert sources == {VersionSource.MISE, VersionSource.SPACK_REPOSITORY}

    def test_deduplication_filters_same_source_family(self):
        """Test that deduplication filters within the same source family.

        spack_installed 4.2.0 should filter out spack_repository 4.2.0 (same family).
        """
        sorter = VersionSorter(SortingConfig(only_major_versions=True))
        versions = [
            # spack has 4.2.0 installed
            make_version("4.2.0", VersionSource.SPACK_INSTALLED, is_installed=True),
            # spack_repository also has 4.2.0 available
            make_version("4.2.0", VersionSource.SPACK_REPOSITORY, is_installed=False),
        ]
        result = sorter._filter_major_versions(versions, "cmake")
        # Only spack_installed should be kept - same source family, version already installed
        assert len(result) == 1
        assert result[0].source == VersionSource.SPACK_INSTALLED
        assert result[0].is_installed is True


class TestVersionSorterSourceTier:
    """Tests for source preference tier calculation."""

    def test_system_path_tier_when_use_system(self):
        sorter = VersionSorter(SortingConfig())
        requirement = ToolRequirement(name="node", use_system=True)
        version = make_version("20.0.0", VersionSource.SYSTEM_PATH, is_installed=True)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 1

    def test_system_path_tier_when_not_use_system(self):
        """System path always gets tier 1, regardless of use_system flag.

        The use_system flag affects whether system versions are *eligible*
        for selection, not their sorting tier. System PATH versions always
        get tier 1 because they represent the most immediately available option.
        """
        sorter = VersionSorter(SortingConfig())
        requirement = ToolRequirement(name="python", use_system=False)
        version = make_version("3.12.0", VersionSource.SYSTEM_PATH, is_installed=True)
        tier = sorter._get_source_tier(version, requirement)
        # System path always gets tier 1, regardless of use_system
        assert tier == 1

    def test_preferred_source_tier(self):
        sorter = VersionSorter(SortingConfig(preferred_sources=["mise"]))
        requirement = ToolRequirement(name="python")
        version = make_version("3.12.0", VersionSource.MISE, is_installed=True)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 2

    def test_other_installed_tier(self):
        sorter = VersionSorter(SortingConfig())
        requirement = ToolRequirement(name="python")
        version = make_version("3.12.0", VersionSource.PYENV, is_installed=True)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 3

    def test_not_installed_tier(self):
        sorter = VersionSorter(SortingConfig())
        requirement = ToolRequirement(name="python")
        version = make_version("3.12.0", VersionSource.SPACK_REPOSITORY, is_installed=False)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 4


class TestVersionSorterTimeTier:
    """Tests for time tier calculation."""

    def test_installed_tier(self):
        sorter = VersionSorter(SortingConfig())
        version = make_version("3.12.0", VersionSource.MISE, is_installed=True)
        tier = sorter._get_time_tier(version)
        assert tier == 1

    def test_download_tier(self):
        sorter = VersionSorter(SortingConfig())
        for source in [
            VersionSource.MISE_REMOTE,
            VersionSource.PYENV_REMOTE,
            VersionSource.MAMBA_REMOTE,
            VersionSource.SPACK_BUILDCACHE,
        ]:
            version = make_version("3.12.0", source, is_installed=False)
            tier = sorter._get_time_tier(version)
            assert tier == 2, f"Expected tier 2 for {source}"

    def test_build_tier(self):
        sorter = VersionSorter(SortingConfig())
        version = make_version("3.12.0", VersionSource.SPACK_REPOSITORY, is_installed=False)
        tier = sorter._get_time_tier(version)
        assert tier == 3


class TestVersionSorterFullSort:
    """Integration tests for full filter_and_sort."""

    def test_sort_prefers_system_when_use_system(self):
        sorter = VersionSorter(SortingConfig())
        requirement = ToolRequirement(name="node", use_system=True)
        versions = [
            make_version("20.0.0", VersionSource.SPACK_INSTALLED, is_installed=True),
            make_version("20.0.0", VersionSource.SYSTEM_PATH, is_installed=True),
            make_version("22.0.0", VersionSource.MISE_REMOTE, is_installed=False),
        ]
        result = sorter.filter_and_sort(versions, requirement)
        # System path should be first (tier 1)
        assert result[0].source == VersionSource.SYSTEM_PATH

    def test_sort_prefers_installed_over_remote(self):
        sorter = VersionSorter(SortingConfig())
        requirement = ToolRequirement(name="python")
        versions = [
            make_version("3.13.0", VersionSource.PYENV_REMOTE, is_installed=False),
            make_version("3.12.0", VersionSource.PYENV, is_installed=True),
        ]
        result = sorter.filter_and_sort(versions, requirement)
        # Installed should be first despite lower version
        assert result[0].is_installed is True

    def test_sort_prefers_higher_version_within_same_tier(self):
        sorter = VersionSorter(SortingConfig())
        requirement = ToolRequirement(name="python")
        versions = [
            make_version("3.12.0", VersionSource.PYENV, is_installed=True),
            make_version("3.13.0", VersionSource.PYENV, is_installed=True),
        ]
        result = sorter.filter_and_sort(versions, requirement)
        # Higher version should be first
        assert result[0].version == "3.13.0"

    def test_sort_with_preferred_sources(self):
        sorter = VersionSorter(SortingConfig(preferred_sources=["mise"]))
        requirement = ToolRequirement(name="python")
        versions = [
            make_version("3.12.0", VersionSource.PYENV, is_installed=True),
            make_version("3.12.0", VersionSource.MISE, is_installed=True),
        ]
        result = sorter.filter_and_sort(versions, requirement)
        # Mise should be first (tier 2 vs tier 3)
        assert result[0].source == VersionSource.MISE


class TestFavoredManagers:
    """Tests for SortingConfig.favored_managers and _get_source_tier demotion."""

    def test_sorting_config_favored_managers_default_empty(self):
        config = SortingConfig()
        assert config.favored_managers == []

    def test_sorting_config_favored_managers_set(self):
        config = SortingConfig(favored_managers=["brew"])
        assert config.favored_managers == ["brew"]

    def test_get_source_tier_system_path_demoted_when_brew_favored(self):
        sorter = VersionSorter(SortingConfig(favored_managers=["brew"]))
        requirement = ToolRequirement(name="python")
        version = make_version("3.12.0", VersionSource.SYSTEM_PATH, is_installed=True)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 2

    def test_get_source_tier_brew_elevated_when_brew_favored(self):
        sorter = VersionSorter(SortingConfig(favored_managers=["brew"]))
        requirement = ToolRequirement(name="python")
        version = make_version("3.12.0", VersionSource.BREW, is_installed=True)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 1

    def test_get_source_tier_brew_remote_elevated_when_brew_favored(self):
        sorter = VersionSorter(SortingConfig(favored_managers=["brew"]))
        requirement = ToolRequirement(name="python")
        version = make_version("3.12.0", VersionSource.BREW_REMOTE, is_installed=False)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 1

    def test_get_source_tier_spack_installed_elevated_when_spack_favored(self):
        sorter = VersionSorter(SortingConfig(favored_managers=["spack"]))
        requirement = ToolRequirement(name="python")
        version = make_version("3.12.0", VersionSource.SPACK_INSTALLED, is_installed=True)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 1

    def test_get_source_tier_spack_buildcache_elevated_when_spack_favored(self):
        sorter = VersionSorter(SortingConfig(favored_managers=["spack"]))
        requirement = ToolRequirement(name="python")
        version = make_version("3.12.0", VersionSource.SPACK_BUILDCACHE, is_installed=False)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 1

    def test_get_source_tier_spack_repository_elevated_when_spack_favored(self):
        sorter = VersionSorter(SortingConfig(favored_managers=["spack"]))
        requirement = ToolRequirement(name="python")
        version = make_version("3.12.0", VersionSource.SPACK_REPOSITORY, is_installed=False)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 1

    def test_get_source_tier_system_path_unchanged_when_no_favored(self):
        sorter = VersionSorter(SortingConfig(favored_managers=[]))
        requirement = ToolRequirement(name="python")
        version = make_version("3.12.0", VersionSource.SYSTEM_PATH, is_installed=True)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 1

    def test_get_source_tier_unfavored_family_unchanged(self):
        """MISE stays its normal tier when brew is favored."""
        sorter = VersionSorter(SortingConfig(favored_managers=["brew"]))
        requirement = ToolRequirement(name="python")
        # MISE installed → should be tier 3 (not favored, not system, is installed)
        version = make_version("3.12.0", VersionSource.MISE, is_installed=True)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 3

    def test_get_source_tier_multiple_favored_managers(self):
        """Both brew and spack are elevated when both are favored."""
        sorter = VersionSorter(SortingConfig(favored_managers=["brew", "spack"]))
        requirement = ToolRequirement(name="python")
        brew_version = make_version("3.12.0", VersionSource.BREW, is_installed=True)
        spack_version = make_version("3.12.0", VersionSource.SPACK_INSTALLED, is_installed=True)
        assert sorter._get_source_tier(brew_version, requirement) == 1
        assert sorter._get_source_tier(spack_version, requirement) == 1

    def test_get_source_tier_brew_remote_not_elevated_when_brew_not_favored(self):
        """BREW_REMOTE is not elevated when brew is not in favored_managers."""
        sorter = VersionSorter(SortingConfig(favored_managers=["spack"]))
        requirement = ToolRequirement(name="python")
        version = make_version("3.12.0", VersionSource.BREW_REMOTE, is_installed=False)
        tier = sorter._get_source_tier(version, requirement)
        assert tier == 4  # Not installed, not favored

    def test_sorting_config_field_default_factory(self):
        """Mutating one instance's favored_managers doesn't affect another."""
        config1 = SortingConfig()
        config2 = SortingConfig()
        config1.favored_managers.append("brew")
        assert config2.favored_managers == []
