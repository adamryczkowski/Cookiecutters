"""TOML file processor with comment preservation.

This module provides functionality for reading and writing TOML files
while preserving comments and formatting using tomlkit.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import tomlkit
from tomlkit import TOMLDocument
from tomlkit.items import Table

from monorepo_builder.core.exceptions import InvalidConfigurationError


class TOMLProcessor:
    """Processes TOML files with comment preservation.

    This class uses tomlkit to read and write TOML files while
    preserving comments, formatting, and document structure.
    """

    def read(self, path: Path) -> TOMLDocument:
        """Read a TOML file preserving comments.

        Args:
            path: Path to the TOML file to read.

        Returns:
            TOMLDocument containing the TOML data with preserved comments.

        Raises:
            InvalidConfigurationError: If the file cannot be read or parsed.
        """
        if not path.exists():
            raise InvalidConfigurationError(
                f"TOML file not found: {path}",
                field="path",
                value=str(path),
            )

        try:
            with path.open("r", encoding="utf-8") as f:
                return tomlkit.load(f)
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to parse TOML file: {e}",
                field="path",
                value=str(path),
            ) from e

    def read_string(self, content: str) -> TOMLDocument:
        """Parse TOML content from a string.

        Args:
            content: TOML content as a string.

        Returns:
            TOMLDocument containing the TOML data with preserved comments.

        Raises:
            InvalidConfigurationError: If the content cannot be parsed.
        """
        try:
            return tomlkit.parse(content)
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to parse TOML content: {e}",
                field="content",
            ) from e

    def write(self, path: Path, data: TOMLDocument) -> None:
        """Write TOML data to a file preserving comments.

        Args:
            path: Path to write the TOML file to.
            data: TOMLDocument containing the TOML data to write.

        Raises:
            InvalidConfigurationError: If the file cannot be written.
        """
        try:
            # Ensure parent directory exists
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("w", encoding="utf-8") as f:
                tomlkit.dump(data, f)
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to write TOML file: {e}",
                field="path",
                value=str(path),
            ) from e

    def write_string(self, data: TOMLDocument) -> str:
        """Serialize TOML data to a string.

        Args:
            data: TOMLDocument containing the TOML data to serialize.

        Returns:
            TOML content as a string.
        """
        return tomlkit.dumps(data)

    def get_value(self, data: TOMLDocument, *keys: str, default: Any = None) -> Any:
        """Get a nested value from TOML data.

        Args:
            data: The TOML data to search.
            *keys: Sequence of keys to traverse.
            default: Default value if key path doesn't exist.

        Returns:
            The value at the key path, or default if not found.
        """
        current: Any = data
        for key in keys:
            if isinstance(current, (dict, Table, TOMLDocument)) and key in current:
                current = current[key]
            else:
                return default
        return current

    def set_value(self, data: TOMLDocument, *keys: str, value: Any) -> None:
        """Set a nested value in TOML data, creating intermediate tables.

        Args:
            data: The TOML data to modify.
            *keys: Sequence of keys to traverse (last key is where value is set).
            value: The value to set.

        Raises:
            ValueError: If no keys are provided.
        """
        if not keys:
            msg = "At least one key must be provided"
            raise ValueError(msg)

        current: Any = data
        for key in keys[:-1]:
            if key not in current:
                current[key] = tomlkit.table()
            current = current[key]

        current[keys[-1]] = value

    def add_path_dependency(
        self,
        path: Path,
        dependency_name: str,
        dependency_path: str,
        *,
        develop: bool = True,
    ) -> None:
        """Add a path-based dependency to a pyproject.toml file.

        This is used to add local dependencies between subprojects
        in a monorepo.

        Args:
            path: Path to the pyproject.toml file.
            dependency_name: Name of the dependency package.
            dependency_path: Relative path to the dependency.
            develop: Whether to install in develop mode (default True).

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        data = self.read(path)

        # Ensure tool.poetry.dependencies exists
        if "tool" not in data:
            data["tool"] = tomlkit.table()
        tool = cast(Table, data["tool"])
        if "poetry" not in tool:
            tool["poetry"] = tomlkit.table()
        poetry = cast(Table, tool["poetry"])
        if "dependencies" not in poetry:
            poetry["dependencies"] = tomlkit.table()
        deps = cast(Table, poetry["dependencies"])

        # Create the dependency specification
        dep_spec = tomlkit.inline_table()
        dep_spec["path"] = dependency_path
        dep_spec["develop"] = develop

        deps[dependency_name] = dep_spec

        self.write(path, data)

    def remove_path_dependency(self, path: Path, dependency_name: str) -> None:
        """Remove a path-based dependency from a pyproject.toml file.

        Args:
            path: Path to the pyproject.toml file.
            dependency_name: Name of the dependency to remove.

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        data = self.read(path)

        deps = self.get_value(data, "tool", "poetry", "dependencies")
        if deps is not None and dependency_name in deps:
            del deps[dependency_name]

        self.write(path, data)

    def update_project_name(self, path: Path, new_name: str) -> None:
        """Update the project name in a pyproject.toml file.

        Args:
            path: Path to the pyproject.toml file.
            new_name: New project name.

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        data = self.read(path)

        # Update [project] name if it exists
        if "project" in data:
            project = cast(Table, data["project"])
            if "name" in project:
                project["name"] = new_name

        self.write(path, data)

    def get_project_name(self, path: Path) -> str | None:
        """Get the project name from a pyproject.toml file.

        Args:
            path: Path to the pyproject.toml file.

        Returns:
            The project name, or None if not found.

        Raises:
            InvalidConfigurationError: If the file cannot be read.
        """
        data = self.read(path)
        return self.get_value(data, "project", "name")

    def get_version(self, path: Path) -> str | None:
        """Get the version from a pyproject.toml file.

        Args:
            path: Path to the pyproject.toml file.

        Returns:
            The version string, or None if not found.

        Raises:
            InvalidConfigurationError: If the file cannot be read.
        """
        data = self.read(path)
        return self.get_value(data, "project", "version")

    def set_version(self, path: Path, version: str) -> None:
        """Set the version in a pyproject.toml file.

        Args:
            path: Path to the pyproject.toml file.
            version: New version string.

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        data = self.read(path)

        if "project" not in data:
            data["project"] = tomlkit.table()

        project = cast(Table, data["project"])
        project["version"] = version

        self.write(path, data)
