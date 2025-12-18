"""Version selector for choosing the best version from discovered options."""

import re
from typing import Callable

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource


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

        Algorithm prioritizes AVAILABILITY over version freshness:
        1. If available in spack_installed, use the highest stable version
           (already installed via Spack, ready to use)
        2. If available in system_path, use the highest stable version
           (can be registered as Spack external via _external_prefix variable)
        3. If available in spack_buildcache, use the highest stable version
           (can be installed quickly without building)
        4. If available in spack_repository, use the highest stable version
           (can be built from source)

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

        # Categorize versions by source (using stable versions)
        spack_installed = [
            v for v in stable_matching
            if v.source == VersionSource.SPACK_INSTALLED
        ]
        system_path = [
            v for v in stable_matching
            if v.source == VersionSource.SYSTEM_PATH
        ]
        buildcache_versions = [
            v for v in stable_matching
            if v.source == VersionSource.SPACK_BUILDCACHE
        ]
        repository_versions = [
            v for v in stable_matching
            if v.source == VersionSource.SPACK_REPOSITORY
        ]

        # Step 1: Prefer spack_installed versions (already installed via Spack)
        if spack_installed:
            return max(spack_installed, key=lambda v: self._version_tuple(v.version))

        # Step 2: Prefer system_path versions (can be registered as Spack external)
        # The auto-select script will output the external prefix for these
        if system_path:
            return max(system_path, key=lambda v: self._version_tuple(v.version))

        # Step 3: Prefer buildcache versions (quick install, no build needed)
        if buildcache_versions:
            return max(buildcache_versions, key=lambda v: self._version_tuple(v.version))

        # Step 4: Fall back to repository versions (requires building from source)
        if repository_versions:
            return max(repository_versions, key=lambda v: self._version_tuple(v.version))

        return None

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
        stable_versions = [
            v for v in versions
            if not self._is_prerelease(v.version)
        ]

        if not stable_versions:
            stable_versions = versions  # Fall back to all versions

        # Sort by version descending
        sorted_versions = sorted(
            stable_versions,
            key=lambda v: self._version_tuple(v.version),
            reverse=True
        )

        return sorted_versions[0] if sorted_versions else None

    def _is_prerelease(self, version: str) -> bool:
        """Check if a version string indicates a pre-release.

        Args:
            version: Version string

        Returns:
            True if this appears to be a pre-release version
        """
        prerelease_markers = ['alpha', 'beta', 'rc', 'dev', 'pre', 'snapshot', 'nightly']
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
        if tool_name in ('gcc', 'llvm', 'clang'):
            return version_tuple[0] == target_tuple[0]

        # Python: major.minor must match
        if tool_name == 'python':
            if len(version_tuple) >= 2 and len(target_tuple) >= 2:
                return version_tuple[:2] == target_tuple[:2]
            return version_tuple[0] == target_tuple[0]

        # Node.js: major version match (like compilers)
        if tool_name in ('node', 'node-js', 'nodejs'):
            return version_tuple[0] == target_tuple[0]

        # Ruby: major.minor match
        if tool_name == 'ruby':
            if len(version_tuple) >= 2 and len(target_tuple) >= 2:
                return version_tuple[:2] == target_tuple[:2]
            return version_tuple[0] == target_tuple[0]

        # OpenJDK: major version match
        if tool_name in ('openjdk', 'java', 'jdk'):
            return version_tuple[0] == target_tuple[0]

        # Default: major.minor match
        if len(version_tuple) >= 2 and len(target_tuple) >= 2:
            return version_tuple[:2] == target_tuple[:2]
        return version_tuple[0] == target_tuple[0]
