"""Version selector for choosing the best version from discovered options."""

import re
from typing import Callable

from spack_version_discovery.models import ToolRequirement, VersionInfo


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
