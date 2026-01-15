"""Version selector for choosing the best version from discovered options."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Callable

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource

if TYPE_CHECKING:
    from spack_version_discovery.sorter import SortingConfig


class VersionConstraintError(Exception):
    """Error parsing or applying a version constraint."""

    pass


class VersionSelector:
    """Selects the best version from a list of discovered versions."""

    def select(
        self,
        versions: list[VersionInfo],
        requirement: ToolRequirement,
    ) -> VersionInfo | None:
        """Select the best version that satisfies the requirement.

        Args:
            versions: List of discovered versions
            requirement: The tool requirement with constraints

        Returns:
            The best matching version, or None if no match
        """
        if not versions:
            return None

        # Filter versions by constraint
        matching = self.filter_by_constraint(versions, requirement.version_constraint)

        if not matching:
            return None

        # Sort by priority (descending) and version (descending)
        # Higher priority = preferred
        sorted_versions = sorted(
            matching,
            key=lambda v: (v.priority, self._version_tuple(v.version)),
            reverse=True,
        )

        # Apply preference rules
        if requirement.prefer_installed:
            installed = [v for v in sorted_versions if v.is_installed]
            if installed:
                return installed[0]

        return sorted_versions[0]

    def select_with_config(
        self,
        versions: list[VersionInfo],
        requirement: ToolRequirement,
        sorting_config: SortingConfig | None = None,
    ) -> VersionInfo | None:
        """Select the best version using the new sorting configuration.

        This method applies the new sorting logic with user preferences,
        blacklists, and major version filtering.
        """
        if not versions:
            return None

        # Filter versions by constraint first
        matching = self.filter_by_constraint(versions, requirement.version_constraint)
        if not matching:
            return None

        # Apply new sorting logic
        from spack_version_discovery.sorter import SortingConfig, VersionSorter

        sorter = VersionSorter(sorting_config or SortingConfig())
        sorted_versions = sorter.filter_and_sort(matching, requirement)

        return sorted_versions[0] if sorted_versions else None

    def get_sorted_versions(
        self,
        versions: list[VersionInfo],
        requirement: ToolRequirement,
        sorting_config: SortingConfig | None = None,
    ) -> list[VersionInfo]:
        """Get all versions filtered and sorted according to configuration.

        Useful for interactive selection where user chooses from a list.
        """
        if not versions:
            return []

        # Filter versions by constraint first
        matching = self.filter_by_constraint(versions, requirement.version_constraint)
        if not matching:
            return []

        # Apply new sorting logic
        from spack_version_discovery.sorter import SortingConfig, VersionSorter

        sorter = VersionSorter(sorting_config or SortingConfig())
        return sorter.filter_and_sort(matching, requirement)

    def filter_by_constraint(
        self,
        versions: list[VersionInfo],
        constraint: str,
    ) -> list[VersionInfo]:
        """Filter versions by a constraint string.

        Args:
            versions: List of versions to filter
            constraint: Version constraint (e.g., ">=3.10", "~=3.10.0", "==3.10.5")

        Returns:
            List of versions matching the constraint
        """
        if not constraint or constraint.strip() == "":
            return versions

        constraint = constraint.strip()

        # Parse the constraint
        matcher = self._parse_constraint(constraint)

        return [v for v in versions if matcher(v.version)]

    def _parse_constraint(self, constraint: str) -> Callable[[str], bool]:
        """Parse a version constraint into a matcher function.

        Supports:
        - ==X.Y.Z: Exact match
        - >=X.Y.Z: Greater than or equal
        - <=X.Y.Z: Less than or equal
        - >X.Y.Z: Greater than
        - <X.Y.Z: Less than
        - ~=X.Y.Z: Compatible release (same major.minor)
        - ^X.Y.Z: Caret (same major, any minor/patch)
        - X.Y.Z: Exact match (no operator)

        Args:
            constraint: The constraint string

        Returns:
            A function that takes a version string and returns True if it matches
        """
        # Handle multiple constraints separated by comma
        if "," in constraint:
            constraints = [c.strip() for c in constraint.split(",")]
            matchers = [self._parse_constraint(c) for c in constraints]
            return lambda v: all(m(v) for m in matchers)

        # Parse operator and version
        match = re.match(r"^(==|>=|<=|>|<|~=|\^)?(.+)$", constraint)
        if not match:
            raise VersionConstraintError(f"Invalid constraint: {constraint}")

        operator = match.group(1) or "=="
        target = match.group(2).strip()

        target_tuple = self._version_tuple(target)

        if operator == "==":
            return lambda v: self._version_tuple(v) == target_tuple

        elif operator == ">=":
            return lambda v: self._version_tuple(v) >= target_tuple

        elif operator == "<=":
            return lambda v: self._version_tuple(v) <= target_tuple

        elif operator == ">":
            return lambda v: self._version_tuple(v) > target_tuple

        elif operator == "<":
            return lambda v: self._version_tuple(v) < target_tuple

        elif operator == "~=":
            # Compatible release: same major.minor, patch >= target
            if len(target_tuple) < 2:
                raise VersionConstraintError(
                    f"~= requires at least major.minor version: {constraint}"
                )
            major, minor = target_tuple[0], target_tuple[1]
            return lambda v: (
                self._version_tuple(v)[:2] == (major, minor)
                and self._version_tuple(v) >= target_tuple
            )

        elif operator == "^":
            # Caret: same major version, any minor/patch >= target
            if len(target_tuple) < 1:
                raise VersionConstraintError(
                    f"^ requires at least major version: {constraint}"
                )
            major = target_tuple[0]
            return lambda v: (
                self._version_tuple(v)[0] == major
                and self._version_tuple(v) >= target_tuple
            )

        else:
            raise VersionConstraintError(f"Unknown operator: {operator}")

    def _version_tuple(self, version: str) -> tuple[int, ...]:
        """Convert a version string to a comparable tuple.

        Args:
            version: Version string (e.g., "3.10.5")

        Returns:
            Tuple of integers for comparison
        """
        # Extract numeric parts
        parts = re.findall(r"\d+", version)
        return tuple(int(p) for p in parts)

    def auto_select(
        self,
        versions: list[VersionInfo],
        requirement: ToolRequirement,
        tool_name: str,
    ) -> VersionInfo | None:
        """Auto-select the best version for testing/CI purposes.

        Algorithm (depends on use_system flag):

        When use_system=True (endpoint tools like node-js, ruby):
        1. Prefer system_path versions (can be symlinked to deps/bin)
        2. Then spack_installed versions
        3. Then buildcache versions
        4. Last resort: repository versions (safe, older versions)

        When use_system=False (dependency tools like gcc, python):
        1. Prefer spack_installed versions (for Spack environment consistency)
        2. Then system_path versions (may not be usable by Spack)
        3. Then buildcache versions
        4. Last resort: repository versions (safe, older versions)

        Compatibility rules are tool-specific:
        - gcc/llvm/clang: major version match is enough
        - python: major.minor must match
        - node/openjdk: major version match
        - cmake/ninja/ruby: major.minor match
        - others: major.minor match (default)

        This algorithm is different from the interactive selection algorithm which
        shows all versions sorted by preference for user choice.

        Args:
            versions: List of discovered versions
            requirement: The tool requirement with constraints
            tool_name: Name of the tool (for tool-specific logic)

        Returns:
            The auto-selected version, or None if no match
        """
        if not versions:
            return None

        # Filter versions by constraint first
        matching = self.filter_by_constraint(versions, requirement.version_constraint)
        if not matching:
            return None

        # Filter out pre-release versions for stability
        stable_matching = [v for v in matching if not self._is_prerelease(v.version)]
        if not stable_matching:
            stable_matching = matching  # Fall back to all if no stable versions

        # Categorize versions by source
        spack_installed_versions = [
            v for v in stable_matching if v.source == VersionSource.SPACK_INSTALLED
        ]
        system_path_versions = [
            v for v in stable_matching if v.source == VersionSource.SYSTEM_PATH
        ]
        buildcache_versions = [
            v for v in stable_matching if v.source == VersionSource.SPACK_BUILDCACHE
        ]
        repository_versions = [
            v for v in stable_matching if v.source == VersionSource.SPACK_REPOSITORY
        ]

        # Selection order depends on use_system flag
        if requirement.use_system:
            # Endpoint tools: prefer system PATH versions
            # These can be symlinked to deps/bin without Spack installation
            ordered_sources = [
                system_path_versions,
                spack_installed_versions,
                buildcache_versions,
            ]
        else:
            # Dependency tools: prefer Spack-managed versions
            # System PATH versions may not be usable by Spack environment
            ordered_sources = [
                spack_installed_versions,
                system_path_versions,
                buildcache_versions,
            ]

        # Try each source in order
        for source_versions in ordered_sources:
            if source_versions:
                target_version = self._find_target_stable_version(
                    source_versions, tool_name
                )
                if target_version:
                    return target_version

        # Fall back to repository versions
        # IMPORTANT: Prefer older stable versions to avoid checksum issues
        # The newest versions often don't have checksums yet
        if repository_versions:
            safe_repo_version = self._find_safe_repository_version(
                repository_versions, tool_name
            )
            if safe_repo_version:
                return safe_repo_version

        # Last resort - return any matching version
        # Sort by priority and version, prefer installed
        sorted_versions = sorted(
            stable_matching,
            key=lambda v: (v.is_installed, v.priority, self._version_tuple(v.version)),
            reverse=True,
        )
        return sorted_versions[0] if sorted_versions else None

    def _find_target_stable_version(
        self,
        versions: list[VersionInfo],
        tool_name: str,
    ) -> VersionInfo | None:
        """Find the target stable version to aim for.

        For most tools, this is the highest version without pre-release markers.
        For compilers (gcc, llvm), we prefer the highest major version.

        Args:
            versions: List of versions to consider
            tool_name: Tool name for tool-specific logic

        Returns:
            The target stable version
        """
        # Filter out pre-release versions (alpha, beta, rc, dev, etc.)
        stable_versions = [v for v in versions if not self._is_prerelease(v.version)]

        if not stable_versions:
            stable_versions = versions  # Fall back to all versions

        # Sort by version descending
        sorted_versions = sorted(
            stable_versions, key=lambda v: self._version_tuple(v.version), reverse=True
        )

        return sorted_versions[0] if sorted_versions else None

    def _is_prerelease(self, version: str) -> bool:
        """Check if a version string indicates a pre-release.

        Args:
            version: Version string

        Returns:
            True if this appears to be a pre-release version
        """
        prerelease_markers = [
            "alpha",
            "beta",
            "rc",
            "dev",
            "pre",
            "snapshot",
            "nightly",
        ]
        version_lower = version.lower()
        return any(marker in version_lower for marker in prerelease_markers)

    def _find_compatible_version(
        self,
        versions: list[VersionInfo],
        target_tuple: tuple[int, ...],
        tool_name: str,
    ) -> VersionInfo | None:
        """Find a version compatible with the target.

        Compatibility rules:
        - gcc/llvm: same major version
        - python: same major.minor
        - others: same major.minor (default)

        Args:
            versions: Versions to search
            target_tuple: Target version tuple
            tool_name: Tool name for matching rules

        Returns:
            A compatible version, or None
        """
        if not versions or not target_tuple:
            return None

        compatible = []
        for v in versions:
            v_tuple = self._version_tuple(v.version)
            if self._is_version_compatible(v_tuple, target_tuple, tool_name):
                compatible.append(v)

        if not compatible:
            return None

        # Return the highest compatible version
        return max(compatible, key=lambda v: self._version_tuple(v.version))

    def _find_oldest_compatible_version(
        self,
        versions: list[VersionInfo],
        target_tuple: tuple[int, ...],
        tool_name: str,
    ) -> VersionInfo | None:
        """Find the oldest version compatible with the target.

        This is used for buildcache/installed versions to prefer
        older (more tested) versions.

        Args:
            versions: Versions to search
            target_tuple: Target version tuple
            tool_name: Tool name for matching rules

        Returns:
            The oldest compatible version, or None
        """
        if not versions or not target_tuple:
            return None

        compatible = []
        for v in versions:
            v_tuple = self._version_tuple(v.version)
            if self._is_version_compatible(v_tuple, target_tuple, tool_name):
                compatible.append(v)

        if not compatible:
            return None

        # Return the oldest compatible version
        return min(compatible, key=lambda v: self._version_tuple(v.version))

    def _find_safe_repository_version(
        self,
        versions: list[VersionInfo],
        tool_name: str,
    ) -> VersionInfo | None:
        """Find a safe repository version that's likely to have a checksum.

        The newest versions in Spack's repository often don't have checksums yet,
        which causes Spack to prompt for confirmation (failing in non-interactive mode).

        Strategy (tool-specific grouping):
        - For gcc/llvm/clang/node-js: group by major version (skip highest major)
        - For python/ruby: group by major.minor (skip highest major.minor)
        - Default: group by major.minor

        1. Group versions by the appropriate key (major or major.minor)
        2. Skip the highest group (most likely to lack checksums)
        3. Return the highest version from the second-highest group
        4. If only one group exists, return the second-highest version

        Args:
            versions: Repository versions to consider
            tool_name: Tool name for tool-specific grouping

        Returns:
            A safe repository version, or None
        """
        if not versions:
            return None

        # Filter out pre-release versions
        stable = [v for v in versions if not self._is_prerelease(v.version)]
        if not stable:
            stable = versions

        # Sort by version descending
        sorted_versions = sorted(
            stable, key=lambda v: self._version_tuple(v.version), reverse=True
        )

        if len(sorted_versions) == 1:
            # Only one version available, use it
            return sorted_versions[0]

        # Determine grouping strategy based on tool
        # Tools where only major version matters for compatibility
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
        use_major_only = tool_name in major_only_tools

        # Group versions by appropriate key
        by_group: dict[tuple[int, ...], list[VersionInfo]] = {}
        for v in sorted_versions:
            v_tuple = self._version_tuple(v.version)
            if use_major_only:
                # Group by major version only
                key = (v_tuple[0],) if v_tuple else (0,)
            else:
                # Group by major.minor
                if len(v_tuple) >= 2:
                    key = (v_tuple[0], v_tuple[1])
                else:
                    key = (v_tuple[0], 0) if v_tuple else (0, 0)
            if key not in by_group:
                by_group[key] = []
            by_group[key].append(v)

        # Sort groups by version descending
        sorted_groups = sorted(by_group.keys(), reverse=True)

        if len(sorted_groups) == 1:
            # Only one group - return second-highest version if available
            group_versions = by_group[sorted_groups[0]]
            if len(group_versions) > 1:
                return group_versions[1]  # Second-highest
            return group_versions[0]  # Only one version

        # Multiple groups - skip the highest, use second-highest group
        second_group = sorted_groups[1]
        return by_group[second_group][0]  # Highest version in second group

    def _is_version_compatible(
        self,
        version_tuple: tuple[int, ...],
        target_tuple: tuple[int, ...],
        tool_name: str,
    ) -> bool:
        """Check if a version is compatible with the target.

        Args:
            version_tuple: Version to check
            target_tuple: Target version
            tool_name: Tool name for matching rules

        Returns:
            True if compatible
        """
        if not version_tuple or not target_tuple:
            return False

        # Compiler tools: major version match is enough
        if tool_name in ("gcc", "llvm", "clang"):
            return version_tuple[0] == target_tuple[0]

        # Python: major.minor must match
        if tool_name == "python":
            if len(version_tuple) >= 2 and len(target_tuple) >= 2:
                return version_tuple[:2] == target_tuple[:2]
            return version_tuple[0] == target_tuple[0]

        # Node.js: major version match (like compilers)
        if tool_name in ("node", "node-js", "nodejs"):
            return version_tuple[0] == target_tuple[0]

        # Ruby: major.minor match
        if tool_name == "ruby":
            if len(version_tuple) >= 2 and len(target_tuple) >= 2:
                return version_tuple[:2] == target_tuple[:2]
            return version_tuple[0] == target_tuple[0]

        # OpenJDK: major version match
        if tool_name in ("openjdk", "java", "jdk"):
            return version_tuple[0] == target_tuple[0]

        # Default: major.minor match
        if len(version_tuple) >= 2 and len(target_tuple) >= 2:
            return version_tuple[:2] == target_tuple[:2]
        return version_tuple[0] == target_tuple[0]
