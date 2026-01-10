"""Environment tool detection from subproject directories.

This module provides functionality to detect which environment management
tools (Spack, mise, mamba) are used by a subproject by examining its
configuration files.
"""

from __future__ import annotations

import logging
import tomllib
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from ruamel.yaml import YAML

logger = logging.getLogger(__name__)


class EnvironmentTool(str, Enum):
    """Supported environment management tools.

    Each tool manages different aspects of the development environment:
    - SPACK: System-level packages, compilers, scientific software
    - MISE: Development tool versions (Node.js, Python, etc.)
    - MAMBA: Conda-compatible package management
    - NONE: No environment management tool detected
    """

    SPACK = "spack"
    MISE = "mise"
    MAMBA = "mamba"
    NONE = "none"


@dataclass(frozen=True)
class EnvironmentRequirements:
    """Requirements detected from a subproject.

    This dataclass represents all environment-related requirements
    detected from a subproject's configuration files.

    Attributes:
        tools: Set of environment tools detected in the subproject
        spack_specs: List of Spack package specs (e.g., "python@3.12", "gcc@15")
        mise_tools: Dictionary mapping mise tool names to versions
        mamba_packages: List of mamba/conda package names
        python_version: Detected Python version requirement, if any
        node_version: Detected Node.js version requirement, if any
    """

    tools: frozenset[EnvironmentTool] = field(default_factory=frozenset)
    spack_specs: tuple[str, ...] = field(default_factory=tuple)
    mise_tools: tuple[tuple[str, str], ...] = field(default_factory=tuple)
    mamba_packages: tuple[str, ...] = field(default_factory=tuple)
    python_version: str | None = None
    node_version: str | None = None

    @property
    def has_spack(self) -> bool:
        """Check if Spack is used."""
        return EnvironmentTool.SPACK in self.tools

    @property
    def has_mise(self) -> bool:
        """Check if mise is used."""
        return EnvironmentTool.MISE in self.tools

    @property
    def has_mamba(self) -> bool:
        """Check if mamba/conda is used."""
        return EnvironmentTool.MAMBA in self.tools

    @property
    def mise_tools_dict(self) -> dict[str, str]:
        """Get mise tools as a dictionary."""
        return dict(self.mise_tools)


class EnvironmentDetector:
    """Detects environment tool requirements from a subproject.

    This class scans a subproject directory for environment configuration
    files and extracts the requirements from each.

    Example:
        >>> detector = EnvironmentDetector()
        >>> requirements = detector.detect(Path("my-project"))
        >>> if requirements.has_spack:
        ...     print(f"Spack specs: {requirements.spack_specs}")
    """

    def __init__(self) -> None:
        """Initialize the environment detector."""
        self._yaml = YAML()
        self._yaml.preserve_quotes = True

    def detect(self, subproject_path: Path) -> EnvironmentRequirements:
        """Detect all environment requirements from a subproject.

        Scans the subproject directory for configuration files:
        - spack.yaml: Spack environment configuration
        - mise.toml or .mise.toml: mise tool versions
        - environment.yml: mamba/conda environment

        Args:
            subproject_path: Path to the subproject directory

        Returns:
            EnvironmentRequirements with all detected requirements
        """
        tools: set[EnvironmentTool] = set()
        spack_specs: list[str] = []
        mise_tools: dict[str, str] = {}
        mamba_packages: list[str] = []
        python_version: str | None = None
        node_version: str | None = None

        # Check for Spack
        spack_yaml = subproject_path / "spack.yaml"
        if spack_yaml.exists():
            tools.add(EnvironmentTool.SPACK)
            spack_specs = self.parse_spack_yaml(spack_yaml)
            python_version = self._extract_python_version_from_spack(spack_specs)

        # Check for mise (try both mise.toml and .mise.toml)
        mise_toml = subproject_path / "mise.toml"
        mise_hidden = subproject_path / ".mise.toml"
        mise_path = mise_toml if mise_toml.exists() else mise_hidden

        if mise_path.exists():
            tools.add(EnvironmentTool.MISE)
            mise_tools = self.parse_mise_toml(mise_path)
            node_version = mise_tools.get("node")
            # mise can also specify Python version
            if python_version is None:
                python_version = mise_tools.get("python")

        # Check for mamba/conda
        env_yml = subproject_path / "environment.yml"
        if env_yml.exists():
            tools.add(EnvironmentTool.MAMBA)
            mamba_packages = self.parse_environment_yml(env_yml)
            # Extract Python version from mamba packages if not already set
            if python_version is None:
                python_version = self._extract_python_version_from_mamba(mamba_packages)

        # If no tools detected, mark as NONE
        if not tools:
            tools.add(EnvironmentTool.NONE)

        return EnvironmentRequirements(
            tools=frozenset(tools),
            spack_specs=tuple(spack_specs),
            mise_tools=tuple(mise_tools.items()),
            mamba_packages=tuple(mamba_packages),
            python_version=python_version,
            node_version=node_version,
        )

    def parse_spack_yaml(self, path: Path) -> list[str]:
        """Parse spack.yaml and extract specs.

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

            # Ensure all specs are strings
            return [str(spec) for spec in specs]

        except Exception as e:
            logger.warning("Failed to parse spack.yaml at %s: %s", path, e)
            return []

    def parse_mise_toml(self, path: Path) -> dict[str, str]:
        """Parse mise.toml and extract tools.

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

            # Convert all values to strings
            result: dict[str, str] = {}
            for key, value in tools.items():
                if isinstance(value, str):
                    result[key] = value
                elif isinstance(value, (int, float)):
                    result[key] = str(value)
                elif isinstance(value, list) and value:
                    # mise supports multiple versions as a list; take the first
                    result[key] = str(value[0])
                else:
                    logger.debug(
                        "Skipping non-string tool value for %s in %s", key, path
                    )

            return result

        except Exception as e:
            logger.warning("Failed to parse mise.toml at %s: %s", path, e)
            return {}

    def parse_environment_yml(self, path: Path) -> list[str]:
        """Parse environment.yml and extract dependencies.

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

            # Flatten dependencies (some may be dicts for pip packages)
            result: list[str] = []
            for dep in dependencies:
                if isinstance(dep, str):
                    result.append(dep)
                elif isinstance(dep, dict):
                    # Handle pip dependencies: {"pip": ["package1", "package2"]}
                    for key, value in dep.items():
                        if isinstance(value, list):
                            result.extend(str(v) for v in value)

            return result

        except Exception as e:
            logger.warning("Failed to parse environment.yml at %s: %s", path, e)
            return []

    def _extract_python_version_from_spack(self, specs: list[str]) -> str | None:
        """Extract Python version from Spack specs.

        Args:
            specs: List of Spack package specs

        Returns:
            Python version string (e.g., "3.12") or None if not found
        """
        for spec in specs:
            # Handle specs like "python@3.12" or "python@=3.12.1"
            if spec.startswith("python@"):
                # Remove "python@" prefix
                version_part = spec[7:]
                # Remove leading "=" if present (exact version)
                if version_part.startswith("="):
                    version_part = version_part[1:]
                # Extract major.minor (ignore patch)
                parts = version_part.split(".")
                if len(parts) >= 2:
                    return f"{parts[0]}.{parts[1]}"
                if len(parts) == 1:
                    return parts[0]
        return None

    def _extract_python_version_from_mamba(self, packages: list[str]) -> str | None:
        """Extract Python version from mamba/conda packages.

        Args:
            packages: List of package specifications

        Returns:
            Python version string (e.g., "3.12") or None if not found
        """
        for pkg in packages:
            # Handle specs like "python=3.12" or "python>=3.12"
            if pkg.startswith("python"):
                # Find version separator
                for sep in ("==", ">=", "<=", "=", ">", "<"):
                    if sep in pkg:
                        version_part = pkg.split(sep, 1)[1]
                        # Extract major.minor
                        parts = version_part.split(".")
                        if len(parts) >= 2:
                            return f"{parts[0]}.{parts[1]}"
                        if len(parts) == 1:
                            return parts[0]
                        break
        return None
