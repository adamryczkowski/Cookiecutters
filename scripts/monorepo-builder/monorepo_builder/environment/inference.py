"""Monorepo environment inference from root configuration files.

This module provides functionality to infer the current state of environment
tools in a monorepo by examining root-level configuration files.
"""

from __future__ import annotations

import logging
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from ruamel.yaml import YAML

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MonorepoEnvironmentState:
    """Current state of environment tools in a monorepo.

    This dataclass represents the detected environment tool state
    from examining root-level configuration files.

    Attributes:
        has_spack: Whether Spack is configured at the root level
        has_mise: Whether mise is configured at the root level
        has_mamba: Whether mamba/conda is configured at the root level
        spack_yaml_path: Path to spack.yaml if it exists
        mise_toml_path: Path to mise.toml or .mise.toml if it exists
        environment_yml_path: Path to environment.yml if it exists
        all_spack_specs: All Spack specs found in root spack.yaml
        all_mise_tools: All mise tools found in root mise.toml
        all_mamba_packages: All mamba packages found in root environment.yml
    """

    has_spack: bool = False
    has_mise: bool = False
    has_mamba: bool = False
    spack_yaml_path: Path | None = None
    mise_toml_path: Path | None = None
    environment_yml_path: Path | None = None
    all_spack_specs: tuple[str, ...] = field(default_factory=tuple)
    all_mise_tools: tuple[tuple[str, str], ...] = field(default_factory=tuple)
    all_mamba_packages: tuple[str, ...] = field(default_factory=tuple)

    @property
    def mise_tools_dict(self) -> dict[str, str]:
        """Get mise tools as a dictionary."""
        return dict(self.all_mise_tools)

    @property
    def has_any_environment_tools(self) -> bool:
        """Check if any environment tools are configured."""
        return self.has_spack or self.has_mise or self.has_mamba


class MonorepoEnvironmentInference:
    """Infers environment tool state from monorepo root configuration files.

    This class examines root-level configuration files to determine
    which environment management tools are in use and what packages/tools
    are configured.

    Example:
        >>> inference = MonorepoEnvironmentInference()
        >>> state = inference.infer(Path("/path/to/monorepo"))
        >>> if state.has_spack:
        ...     print(f"Spack specs: {state.all_spack_specs}")
    """

    def __init__(self) -> None:
        """Initialize the environment inference."""
        self._yaml = YAML()
        self._yaml.preserve_quotes = True

    def infer(self, monorepo_root: Path) -> MonorepoEnvironmentState:
        """Infer environment state from existing configuration files.

        Examines the monorepo root for:
        - spack.yaml: Spack environment configuration
        - mise.toml or .mise.toml: mise tool versions
        - environment.yml: mamba/conda environment

        Args:
            monorepo_root: Path to the monorepo root directory

        Returns:
            MonorepoEnvironmentState with detected configuration
        """
        # Check for Spack
        spack_yaml = monorepo_root / "spack.yaml"
        has_spack = spack_yaml.exists()
        spack_specs: list[str] = []
        if has_spack:
            spack_specs = self._collect_spack_specs(spack_yaml)

        # Check for mise (try both mise.toml and .mise.toml)
        mise_toml = monorepo_root / "mise.toml"
        mise_hidden = monorepo_root / ".mise.toml"
        mise_path = (
            mise_toml
            if mise_toml.exists()
            else (mise_hidden if mise_hidden.exists() else None)
        )
        has_mise = mise_path is not None
        mise_tools: dict[str, str] = {}
        if has_mise and mise_path:
            mise_tools = self._collect_mise_tools(mise_path)

        # Check for mamba/conda
        env_yml = monorepo_root / "environment.yml"
        has_mamba = env_yml.exists()
        mamba_packages: list[str] = []
        if has_mamba:
            mamba_packages = self._collect_mamba_packages(env_yml)

        return MonorepoEnvironmentState(
            has_spack=has_spack,
            has_mise=has_mise,
            has_mamba=has_mamba,
            spack_yaml_path=spack_yaml if has_spack else None,
            mise_toml_path=mise_path,
            environment_yml_path=env_yml if has_mamba else None,
            all_spack_specs=tuple(spack_specs),
            all_mise_tools=tuple(mise_tools.items()),
            all_mamba_packages=tuple(mamba_packages),
        )

    def _collect_spack_specs(self, path: Path) -> list[str]:
        """Collect all Spack specs from root spack.yaml.

        Args:
            path: Path to the spack.yaml file

        Returns:
            List of Spack package specs
        """
        try:
            with open(path, encoding="utf-8") as f:
                data = self._yaml.load(f)

            if data is None:
                logger.warning("Empty spack.yaml at %s", path)
                return []

            specs = data.get("spack", {}).get("specs", [])
            if not isinstance(specs, list):
                logger.warning("Invalid specs format in %s", path)
                return []

            return [str(spec) for spec in specs]

        except Exception as e:
            logger.warning("Failed to parse spack.yaml at %s: %s", path, e)
            return []

    def _collect_mise_tools(self, path: Path) -> dict[str, str]:
        """Collect all mise tools from root mise.toml.

        Args:
            path: Path to the mise.toml file

        Returns:
            Dictionary mapping tool names to versions
        """
        try:
            with open(path, "rb") as f:
                data = tomllib.load(f)

            tools = data.get("tools", {})
            if not isinstance(tools, dict):
                logger.warning("Invalid tools format in %s", path)
                return {}

            result: dict[str, str] = {}
            for key, value in tools.items():
                if isinstance(value, str):
                    result[key] = value
                elif isinstance(value, (int, float)):
                    result[key] = str(value)
                elif isinstance(value, list) and value:
                    result[key] = str(value[0])
                else:
                    logger.debug(
                        "Skipping non-string tool value for %s in %s", key, path
                    )

            return result

        except Exception as e:
            logger.warning("Failed to parse mise.toml at %s: %s", path, e)
            return {}

    def _collect_mamba_packages(self, path: Path) -> list[str]:
        """Collect all mamba packages from root environment.yml.

        Args:
            path: Path to the environment.yml file

        Returns:
            List of package specifications
        """
        try:
            with open(path, encoding="utf-8") as f:
                data = self._yaml.load(f)

            if data is None:
                logger.warning("Empty environment.yml at %s", path)
                return []

            dependencies = data.get("dependencies", [])
            if not isinstance(dependencies, list):
                logger.warning("Invalid dependencies format in %s", path)
                return []

            result: list[str] = []
            for dep in dependencies:
                if isinstance(dep, str):
                    result.append(dep)
                elif isinstance(dep, dict):
                    for key, value in dep.items():
                        if isinstance(value, list):
                            result.extend(str(v) for v in value)

            return result

        except Exception as e:
            logger.warning("Failed to parse environment.yml at %s: %s", path, e)
            return []

    def has_environment_config(self, monorepo_root: Path) -> bool:
        """Check if any environment configuration exists at the root.

        Args:
            monorepo_root: Path to the monorepo root directory

        Returns:
            True if any environment configuration file exists
        """
        return (
            (monorepo_root / "spack.yaml").exists()
            or (monorepo_root / "mise.toml").exists()
            or (monorepo_root / ".mise.toml").exists()
            or (monorepo_root / "environment.yml").exists()
        )
