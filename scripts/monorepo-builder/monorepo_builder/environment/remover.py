"""Environment tool removal when subprojects are deleted.

This module provides functionality to clean up environment tool configurations
when a subproject is removed from a monorepo. It handles orphan detection
and removal of environment config files that are no longer needed.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from monorepo_builder.core.models import MonorepoMetadata

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RemovalResult:
    """Result of removing a subproject's environment contributions.

    Attributes:
        project_name: Name of the removed project.
        removed_tools: List of environment tools that were orphaned.
        deleted_spack_yaml: Whether spack.yaml was deleted.
        deleted_mise_toml: Whether mise.toml was deleted.
        deleted_environment_yml: Whether environment.yml was deleted.
        errors: List of errors encountered during removal.
    """

    project_name: str
    removed_tools: tuple[str, ...] = field(default_factory=tuple)
    deleted_spack_yaml: bool = False
    deleted_mise_toml: bool = False
    deleted_environment_yml: bool = False
    errors: tuple[str, ...] = field(default_factory=tuple)

    @property
    def has_errors(self) -> bool:
        """Check if any errors occurred during removal."""
        return len(self.errors) > 0

    @property
    def any_files_deleted(self) -> bool:
        """Check if any environment config files were deleted."""
        return (
            self.deleted_spack_yaml
            or self.deleted_mise_toml
            or self.deleted_environment_yml
        )


class EnvironmentRemover:
    """Removes environment contributions when a subproject is deleted.

    This class handles the cleanup of environment tool configurations when
    a subproject is removed from a monorepo. It uses a hierarchical approach
    where subprojects maintain their own config files, and root-level config
    files are only deleted when no projects need them.

    The remover:
    1. Identifies which environment tools the removed project uses
    2. Checks if other projects still need those tools
    3. Deletes orphaned root-level config files

    Example:
        >>> remover = EnvironmentRemover()
        >>> result = remover.remove_project_environment(
        ...     monorepo_root=Path("/path/to/monorepo"),
        ...     project_name="lib-core",
        ...     metadata=metadata,
        ... )
        >>> if result.deleted_spack_yaml:
        ...     print("Spack configuration was removed")
    """

    def remove_project_environment(
        self,
        monorepo_root: Path,
        project_name: str,
        metadata: MonorepoMetadata,
    ) -> RemovalResult:
        """Remove environment contributions from a subproject.

        This method analyzes the monorepo metadata to determine which
        environment tools the removed project uses, checks if other
        projects still need those tools, and cleans up orphaned config files.

        Args:
            monorepo_root: Path to the monorepo root directory.
            project_name: Name of the project being removed.
            metadata: Current monorepo metadata (before project removal).

        Returns:
            RemovalResult with details about what was cleaned up.
        """
        errors: list[str] = []
        removed_tools: list[str] = []

        # Get the project's environment info
        project = metadata.projects.get(project_name)
        if project is None:
            logger.warning("Project '%s' not found in metadata", project_name)
            return RemovalResult(
                project_name=project_name,
                errors=(f"Project '{project_name}' not found in metadata",),
            )

        project_tools = set(project.environment.tools)
        if not project_tools:
            logger.debug("Project '%s' has no environment tools", project_name)
            return RemovalResult(project_name=project_name)

        # Collect tools used by other projects (excluding the one being removed)
        other_tools = self._collect_other_project_tools(metadata, project_name)

        # Find orphaned tools (used only by the removed project)
        orphaned_tools = project_tools - other_tools
        logger.info(
            "Project '%s' has orphaned tools: %s",
            project_name,
            orphaned_tools,
        )

        # Track which files were deleted
        deleted_spack = False
        deleted_mise = False
        deleted_mamba = False

        # Delete orphaned config files
        if "spack" in orphaned_tools:
            deleted_spack = self._delete_spack_yaml(monorepo_root, errors)
            if deleted_spack:
                removed_tools.append("spack")

        if "mise" in orphaned_tools:
            deleted_mise = self._delete_mise_toml(monorepo_root, errors)
            if deleted_mise:
                removed_tools.append("mise")

        if "mamba" in orphaned_tools:
            deleted_mamba = self._delete_environment_yml(monorepo_root, errors)
            if deleted_mamba:
                removed_tools.append("mamba")

        return RemovalResult(
            project_name=project_name,
            removed_tools=tuple(removed_tools),
            deleted_spack_yaml=deleted_spack,
            deleted_mise_toml=deleted_mise,
            deleted_environment_yml=deleted_mamba,
            errors=tuple(errors),
        )

    def _collect_other_project_tools(
        self,
        metadata: MonorepoMetadata,
        exclude_project: str,
    ) -> set[str]:
        """Collect environment tools from all projects except the excluded one.

        Args:
            metadata: Monorepo metadata.
            exclude_project: Name of the project to exclude.

        Returns:
            Set of tool names used by other projects.
        """
        tools: set[str] = set()
        for name, project in metadata.projects.items():
            if name != exclude_project:
                tools.update(project.environment.tools)
        return tools

    def _delete_spack_yaml(self, monorepo_root: Path, errors: list[str]) -> bool:
        """Delete spack.yaml if it exists.

        Args:
            monorepo_root: Path to the monorepo root.
            errors: List to append errors to.

        Returns:
            True if the file was deleted, False otherwise.
        """
        spack_yaml = monorepo_root / "spack.yaml"
        if not spack_yaml.exists():
            logger.debug("spack.yaml does not exist at %s", spack_yaml)
            return False

        try:
            spack_yaml.unlink()
            logger.info("Deleted spack.yaml at %s", spack_yaml)
            return True
        except OSError as e:
            error_msg = f"Failed to delete spack.yaml: {e}"
            logger.error(error_msg)
            errors.append(error_msg)
            return False

    def _delete_mise_toml(self, monorepo_root: Path, errors: list[str]) -> bool:
        """Delete mise.toml or .mise.toml if it exists.

        Args:
            monorepo_root: Path to the monorepo root.
            errors: List to append errors to.

        Returns:
            True if a file was deleted, False otherwise.
        """
        # Try visible mise.toml first, then hidden .mise.toml
        mise_paths = [
            monorepo_root / "mise.toml",
            monorepo_root / ".mise.toml",
        ]

        for mise_path in mise_paths:
            if mise_path.exists():
                try:
                    mise_path.unlink()
                    logger.info("Deleted %s", mise_path)
                    return True
                except OSError as e:
                    error_msg = f"Failed to delete {mise_path.name}: {e}"
                    logger.error(error_msg)
                    errors.append(error_msg)
                    return False

        logger.debug("No mise.toml found at %s", monorepo_root)
        return False

    def _delete_environment_yml(self, monorepo_root: Path, errors: list[str]) -> bool:
        """Delete environment.yml if it exists.

        Args:
            monorepo_root: Path to the monorepo root.
            errors: List to append errors to.

        Returns:
            True if the file was deleted, False otherwise.
        """
        env_yml = monorepo_root / "environment.yml"
        if not env_yml.exists():
            logger.debug("environment.yml does not exist at %s", env_yml)
            return False

        try:
            env_yml.unlink()
            logger.info("Deleted environment.yml at %s", env_yml)
            return True
        except OSError as e:
            error_msg = f"Failed to delete environment.yml: {e}"
            logger.error(error_msg)
            errors.append(error_msg)
            return False

    def check_orphaned_tools(
        self,
        metadata: MonorepoMetadata,
        project_name: str,
    ) -> set[str]:
        """Check which tools would become orphaned if a project is removed.

        This is a preview method that doesn't actually delete anything,
        useful for showing the user what would happen.

        Args:
            metadata: Monorepo metadata.
            project_name: Name of the project to check.

        Returns:
            Set of tool names that would become orphaned.
        """
        project = metadata.projects.get(project_name)
        if project is None:
            return set()

        project_tools = set(project.environment.tools)
        other_tools = self._collect_other_project_tools(metadata, project_name)
        return project_tools - other_tools

    def get_tool_usage(self, metadata: MonorepoMetadata) -> dict[str, list[str]]:
        """Get a mapping of tools to the projects that use them.

        Args:
            metadata: Monorepo metadata.

        Returns:
            Dictionary mapping tool names to lists of project names.
        """
        usage: dict[str, list[str]] = {}
        for name, project in metadata.projects.items():
            for tool in project.environment.tools:
                if tool not in usage:
                    usage[tool] = []
                usage[tool].append(name)
        return usage
