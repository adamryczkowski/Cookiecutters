"""Environment configuration file generation for monorepo-builder.

This module provides functionality to check environment tool compatibility
when adding new subprojects to an existing monorepo, and to generate
minimal configuration files for new environment tools.

Key components:
- EnvironmentToolConflict: Represents a conflict when adding new environment tools
- EnvironmentCompatibilityChecker: Checks if new tools are compatible with existing
- EnvironmentConfigGenerator: Generates minimal config files for environment tools
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from monorepo_builder.core.models import (
        EnvironmentToolInfo,
        MonorepoMetadata,
    )

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EnvironmentToolConflict:
    """Represents a conflict when adding new environment tools.

    This dataclass captures information about environment tools that
    are required by a new subproject but not currently configured
    in the monorepo.

    Attributes:
        new_tools: Set of environment tool names that need to be added.
        existing_tools: Set of environment tool names already in the monorepo.
        required_actions: List of human-readable actions needed to resolve.
    """

    new_tools: set[str] = field(default_factory=set)
    existing_tools: set[str] = field(default_factory=set)
    required_actions: list[str] = field(default_factory=list)

    @property
    def has_conflicts(self) -> bool:
        """Check if there are any new tools that need to be configured."""
        return len(self.new_tools) > 0


class EnvironmentCompatibilityChecker:
    """Checks environment tool compatibility when adding subprojects.

    This class compares the environment tools required by a new subproject
    against the tools already configured in the monorepo, and identifies
    any new tools that need to be set up.

    Example:
        >>> checker = EnvironmentCompatibilityChecker()
        >>> conflict = checker.check(monorepo_path, metadata, new_env_info)
        >>> if conflict and conflict.has_conflicts:
        ...     print(f"New tools needed: {conflict.new_tools}")
    """

    def check(
        self,
        monorepo_path: Path,
        metadata: MonorepoMetadata,
        new_env_info: EnvironmentToolInfo,
    ) -> EnvironmentToolConflict | None:
        """Check if new environment tools are compatible with existing monorepo.

        Args:
            monorepo_path: Path to the monorepo root directory.
            metadata: Existing monorepo metadata from .monorepo.yaml.
            new_env_info: Environment tool info from the new subproject.

        Returns:
            EnvironmentToolConflict if there are new tools needed, None if compatible.
        """
        # Collect existing tools from all projects
        existing_tools: set[str] = set()
        for project in metadata.projects.values():
            existing_tools.update(project.environment.tools)

        # Get new tools from the subproject
        new_project_tools = set(new_env_info.tools)

        # Find tools that are new (not in existing)
        new_tools = new_project_tools - existing_tools

        if not new_tools:
            return None  # No conflict, all tools already exist

        # Build list of required actions
        required_actions = self._build_required_actions(monorepo_path, new_tools)

        return EnvironmentToolConflict(
            new_tools=new_tools,
            existing_tools=existing_tools,
            required_actions=required_actions,
        )

    def _build_required_actions(
        self, monorepo_path: Path, new_tools: set[str]
    ) -> list[str]:
        """Build list of required actions for new tools.

        Args:
            monorepo_path: Path to the monorepo root directory.
            new_tools: Set of new tool names that need to be configured.

        Returns:
            List of human-readable action descriptions.
        """
        actions: list[str] = []

        if "spack" in new_tools:
            spack_yaml = monorepo_path / "spack.yaml"
            if not spack_yaml.exists():
                actions.append("Create root spack.yaml with Spack environment config")
            actions.append("Update justfile with Spack setup recipes")

        if "mise" in new_tools:
            mise_toml = monorepo_path / "mise.toml"
            if not mise_toml.exists():
                actions.append("Create root mise.toml with tool version config")

        if "mamba" in new_tools:
            env_yml = monorepo_path / "environment.yml"
            if not env_yml.exists():
                actions.append("Create root environment.yml with Conda/Mamba config")

        return actions


class EnvironmentConfigGenerator:
    """Generates minimal environment configuration files.

    This class creates minimal, well-documented configuration files
    for environment management tools (Spack, mise, mamba/conda).
    The generated files are intentionally minimal to avoid breaking
    existing functionality - users should customize them after creation.

    Example:
        >>> generator = EnvironmentConfigGenerator()
        >>> generator.create_spack_config(monorepo_path)
        >>> generator.create_mise_config(monorepo_path, python_version="3.12")
    """

    def create_spack_config(self, monorepo_path: Path, *, force: bool = False) -> bool:
        """Create minimal spack.yaml configuration file.

        Args:
            monorepo_path: Path to the monorepo root directory.
            force: If True, overwrite existing file. Default is False.

        Returns:
            True if file was created, False if skipped (already exists).
        """
        spack_yaml = monorepo_path / "spack.yaml"

        if spack_yaml.exists() and not force:
            logger.debug("spack.yaml already exists, skipping")
            return False

        content = """\
# Spack environment configuration
# Generated by monorepo-builder - customize as needed
#
# Documentation: https://spack.readthedocs.io/en/latest/environments.html
#
# To activate this environment:
#   spack env activate .
#
# To install packages:
#   spack install

spack:
  specs: []

  view: true

  concretizer:
    unify: true
"""
        spack_yaml.write_text(content)
        logger.info("Created %s", spack_yaml)
        return True

    def create_mise_config(
        self,
        monorepo_path: Path,
        *,
        python_version: str | None = None,
        force: bool = False,
    ) -> bool:
        """Create minimal mise.toml configuration file.

        Args:
            monorepo_path: Path to the monorepo root directory.
            python_version: Optional Python version to include.
            force: If True, overwrite existing file. Default is False.

        Returns:
            True if file was created, False if skipped (already exists).
        """
        mise_toml = monorepo_path / "mise.toml"

        if mise_toml.exists() and not force:
            logger.debug("mise.toml already exists, skipping")
            return False

        # Build tools section
        tools_lines = []
        if python_version:
            tools_lines.append(f'python = "{python_version}"')
        else:
            tools_lines.append('# python = "3.12"')

        tools_lines.append('# node = "22"')

        tools_content = "\n".join(tools_lines)

        content = f"""\
# mise tool version configuration
# Generated by monorepo-builder - customize as needed
#
# Documentation: https://mise.jdx.dev/configuration.html
#
# To install tools:
#   mise install
#
# To activate in shell:
#   eval "$(mise activate bash)"  # or zsh, fish, etc.

[tools]
{tools_content}
"""
        mise_toml.write_text(content)
        logger.info("Created %s", mise_toml)
        return True

    def create_mamba_config(
        self,
        monorepo_path: Path,
        *,
        env_name: str | None = None,
        python_version: str | None = None,
        force: bool = False,
    ) -> bool:
        """Create minimal environment.yml configuration file.

        Args:
            monorepo_path: Path to the monorepo root directory.
            env_name: Optional environment name. Defaults to "monorepo".
            python_version: Optional Python version constraint.
            force: If True, overwrite existing file. Default is False.

        Returns:
            True if file was created, False if skipped (already exists).
        """
        env_yml = monorepo_path / "environment.yml"

        if env_yml.exists() and not force:
            logger.debug("environment.yml already exists, skipping")
            return False

        name = env_name or "monorepo"
        python_spec = f"python>={python_version}" if python_version else "python>=3.12"

        content = f"""\
# Conda/Mamba environment configuration
# Generated by monorepo-builder - customize as needed
#
# Documentation: https://docs.conda.io/projects/conda/en/latest/user-guide/tasks/manage-environments.html
#
# To create environment:
#   mamba env create -f environment.yml
#
# To activate:
#   mamba activate {name}

name: {name}

channels:
  - conda-forge

dependencies:
  - {python_spec}
"""
        env_yml.write_text(content)
        logger.info("Created %s", env_yml)
        return True

    def create_configs_for_tools(
        self,
        monorepo_path: Path,
        tools: set[str],
        *,
        python_version: str | None = None,
        env_name: str | None = None,
        force: bool = False,
    ) -> dict[str, bool]:
        """Create configuration files for multiple tools at once.

        Args:
            monorepo_path: Path to the monorepo root directory.
            tools: Set of tool names to create configs for.
            python_version: Optional Python version for mise/mamba configs.
            env_name: Optional environment name for mamba config.
            force: If True, overwrite existing files. Default is False.

        Returns:
            Dictionary mapping tool names to whether their config was created.
        """
        results: dict[str, bool] = {}

        if "spack" in tools:
            results["spack"] = self.create_spack_config(monorepo_path, force=force)

        if "mise" in tools:
            results["mise"] = self.create_mise_config(
                monorepo_path, python_version=python_version, force=force
            )

        if "mamba" in tools:
            results["mamba"] = self.create_mamba_config(
                monorepo_path,
                env_name=env_name,
                python_version=python_version,
                force=force,
            )

        return results
