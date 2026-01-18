"""TOML configuration file parser for non-interactive mode."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from monorepo_builder.noninteractive.config_models import (
    EnvironmentFileConfig,
    MonorepoFileConfig,
    PostGenerationConfig,
    SubprojectFileConfig,
)


class ConfigParseError(Exception):
    """Raised when configuration parsing fails."""

    def __init__(self, message: str, errors: list[str] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.errors = errors or []


class ConfigParser:
    """Parse TOML configuration files for non-interactive mode."""

    def parse_monorepo_config(self, config_path: Path) -> MonorepoFileConfig:
        """Parse a complete monorepo configuration file.

        Args:
            config_path: Path to the monorepo.toml configuration file.

        Returns:
            Parsed MonorepoFileConfig.

        Raises:
            ConfigParseError: If the file cannot be parsed or validation fails.
        """
        raw_data = self._load_toml(config_path)
        return self._parse_monorepo_data(raw_data, config_path)

    def parse_subproject_config(self, config_path: Path) -> SubprojectFileConfig:
        """Parse a single subproject configuration file.

        Args:
            config_path: Path to the subproject.toml configuration file.

        Returns:
            Parsed SubprojectFileConfig.

        Raises:
            ConfigParseError: If the file cannot be parsed or validation fails.
        """
        raw_data = self._load_toml(config_path)
        return self._parse_subproject_data(raw_data, config_path)

    def validate_monorepo_config(self, config: MonorepoFileConfig) -> list[str]:
        """Validate a monorepo configuration and return list of errors.

        This performs additional validation beyond Pydantic's built-in validation,
        such as checking for circular dependencies.

        Args:
            config: The configuration to validate.

        Returns:
            List of error messages. Empty list if validation passes.
        """
        errors: list[str] = []

        # Check for circular dependencies
        circular = self._find_circular_dependencies(config)
        if circular:
            errors.append(f"Circular dependency detected: {' -> '.join(circular)}")

        return errors

    def _load_toml(self, config_path: Path) -> dict[str, Any]:
        """Load and parse a TOML file."""
        if not config_path.exists():
            raise ConfigParseError(f"Configuration file not found: {config_path}")

        try:
            with open(config_path, "rb") as f:
                return tomllib.load(f)
        except tomllib.TOMLDecodeError as e:
            raise ConfigParseError(
                f"Invalid TOML syntax in {config_path}: {e}",
                errors=[str(e)],
            ) from e

    def _parse_monorepo_data(
        self, raw_data: dict[str, Any], config_path: Path
    ) -> MonorepoFileConfig:
        """Parse raw TOML data into a MonorepoFileConfig."""
        try:
            # Extract top-level monorepo section
            monorepo_data = raw_data.get("monorepo", {})
            if not monorepo_data:
                raise ConfigParseError(
                    f"Missing [monorepo] section in {config_path}",
                    errors=["Configuration must have a [monorepo] section"],
                )

            # Extract environment section
            environment_data = raw_data.get("environment", {})

            # Extract subprojects from [[subproject]] array
            subprojects_data = raw_data.get("subproject", [])

            # Build the configuration
            config_dict: dict[str, Any] = {
                "name": monorepo_data.get("name"),
                "output_directory": monorepo_data.get("output_directory"),
                "templates_directory": monorepo_data.get("templates_directory"),
            }

            # Add environment if present
            if environment_data:
                config_dict["environment"] = EnvironmentFileConfig(**environment_data)

            # Parse subprojects
            if subprojects_data:
                config_dict["subprojects"] = [
                    self._parse_subproject_from_array(sp_data) for sp_data in subprojects_data
                ]

            return MonorepoFileConfig(**config_dict)

        except ValidationError as e:
            errors = [err["msg"] for err in e.errors()]
            raise ConfigParseError(
                f"Validation failed for {config_path}",
                errors=errors,
            ) from e

    def _parse_subproject_from_array(self, sp_data: dict[str, Any]) -> SubprojectFileConfig:
        """Parse a subproject from a [[subproject]] array entry.

        The TOML structure uses nested tables like:
        [[subproject]]
        template = "..."
        name = "..."
        [subproject.cookiecutter]
        ...
        """
        # Extract nested sections
        cookiecutter_data = sp_data.pop("cookiecutter", {})
        tools_data = sp_data.pop("tools", {})
        post_gen_data = sp_data.pop("post_generation", {})

        # Build subproject config
        return SubprojectFileConfig(
            template=sp_data.get("template", ""),
            name=sp_data.get("name", ""),
            path=sp_data.get("path"),
            dependencies=sp_data.get("dependencies", []),
            cookiecutter=cookiecutter_data,
            tools=tools_data,
            post_generation=PostGenerationConfig(**post_gen_data)
            if post_gen_data
            else PostGenerationConfig(),
        )

    def _parse_subproject_data(
        self, raw_data: dict[str, Any], config_path: Path
    ) -> SubprojectFileConfig:
        """Parse raw TOML data into a SubprojectFileConfig.

        For standalone subproject.toml files, the structure is:
        [subproject]
        template = "..."
        name = "..."

        [cookiecutter]
        ...

        [tools]
        ...
        """
        try:
            subproject_data = raw_data.get("subproject", {})
            if not subproject_data:
                raise ConfigParseError(
                    f"Missing [subproject] section in {config_path}",
                    errors=["Configuration must have a [subproject] section"],
                )

            cookiecutter_data = raw_data.get("cookiecutter", {})
            tools_data = raw_data.get("tools", {})
            post_gen_data = raw_data.get("post_generation", {})

            return SubprojectFileConfig(
                template=subproject_data.get("template", ""),
                name=subproject_data.get("name", ""),
                path=subproject_data.get("path"),
                dependencies=subproject_data.get("dependencies", []),
                cookiecutter=cookiecutter_data,
                tools=tools_data,
                post_generation=PostGenerationConfig(**post_gen_data)
                if post_gen_data
                else PostGenerationConfig(),
            )

        except ValidationError as e:
            errors = [err["msg"] for err in e.errors()]
            raise ConfigParseError(
                f"Validation failed for {config_path}",
                errors=errors,
            ) from e

    def _find_circular_dependencies(self, config: MonorepoFileConfig) -> list[str] | None:
        """Find circular dependencies in subproject configuration.

        Returns the cycle as a list of names if found, None otherwise.
        """
        # Build adjacency list
        graph: dict[str, list[str]] = {}
        for sp in config.subprojects:
            graph[sp.name] = list(sp.dependencies)

        # DFS to find cycles
        visited: set[str] = set()
        rec_stack: set[str] = set()
        path: list[str] = []

        def dfs(node: str) -> list[str] | None:
            visited.add(node)
            rec_stack.add(node)
            path.append(node)

            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    result = dfs(neighbor)
                    if result:
                        return result
                elif neighbor in rec_stack:
                    # Found cycle - return the cycle path
                    cycle_start = path.index(neighbor)
                    return path[cycle_start:] + [neighbor]

            path.pop()
            rec_stack.remove(node)
            return None

        for node in graph:
            if node not in visited:
                result = dfs(node)
                if result:
                    return result

        return None
