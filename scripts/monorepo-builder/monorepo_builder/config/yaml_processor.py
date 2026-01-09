"""YAML file processor with comment preservation.

This module provides functionality for reading and writing YAML files
while preserving comments and formatting using ruamel.yaml.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq

from monorepo_builder.core.exceptions import InvalidConfigurationError


class YAMLProcessor:
    """Processes YAML files with comment preservation.

    This class uses ruamel.yaml to read and write YAML files while
    preserving comments, formatting, and document structure.

    Attributes:
        yaml: The ruamel.yaml YAML instance configured for round-trip mode.
    """

    def __init__(self) -> None:
        """Initialize the YAML processor with round-trip mode."""
        self._yaml = YAML()
        self._yaml.preserve_quotes = True
        self._yaml.default_flow_style = False
        # Indent settings for consistent formatting
        # mapping=2: indent mapping keys by 2 spaces
        # sequence=4: indent sequence items by 4 spaces (2 for key + 2 for content)
        # offset=2: offset the '-' by 2 spaces from the key
        self._yaml.indent(mapping=2, sequence=4, offset=2)

    def read(self, path: Path) -> CommentedMap:
        """Read a YAML file preserving comments.

        Args:
            path: Path to the YAML file to read.

        Returns:
            CommentedMap containing the YAML data with preserved comments.

        Raises:
            InvalidConfigurationError: If the file cannot be read or parsed.
        """
        if not path.exists():
            raise InvalidConfigurationError(
                f"YAML file not found: {path}",
                field="path",
                value=str(path),
            )

        try:
            with path.open("r", encoding="utf-8") as f:
                data = self._yaml.load(f)
                if data is None:
                    return CommentedMap()
                if not isinstance(data, CommentedMap):
                    raise InvalidConfigurationError(
                        f"Expected YAML mapping, got {type(data).__name__}",
                        field="content",
                        value=type(data).__name__,
                    )
                return data
        except Exception as e:
            if isinstance(e, InvalidConfigurationError):
                raise
            raise InvalidConfigurationError(
                f"Failed to parse YAML file: {e}",
                field="path",
                value=str(path),
            ) from e

    def read_string(self, content: str) -> CommentedMap:
        """Parse YAML content from a string.

        Args:
            content: YAML content as a string.

        Returns:
            CommentedMap containing the YAML data with preserved comments.

        Raises:
            InvalidConfigurationError: If the content cannot be parsed.
        """
        try:
            data = self._yaml.load(content)
            if data is None:
                return CommentedMap()
            if not isinstance(data, CommentedMap):
                raise InvalidConfigurationError(
                    f"Expected YAML mapping, got {type(data).__name__}",
                    field="content",
                    value=type(data).__name__,
                )
            return data
        except Exception as e:
            if isinstance(e, InvalidConfigurationError):
                raise
            raise InvalidConfigurationError(
                f"Failed to parse YAML content: {e}",
                field="content",
            ) from e

    def write(self, path: Path, data: CommentedMap) -> None:
        """Write YAML data to a file preserving comments.

        Args:
            path: Path to write the YAML file to.
            data: CommentedMap containing the YAML data to write.

        Raises:
            InvalidConfigurationError: If the file cannot be written.
        """
        try:
            # Ensure parent directory exists
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("w", encoding="utf-8") as f:
                self._yaml.dump(data, f)
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to write YAML file: {e}",
                field="path",
                value=str(path),
            ) from e

    def write_string(self, data: CommentedMap) -> str:
        """Serialize YAML data to a string.

        Args:
            data: CommentedMap containing the YAML data to serialize.

        Returns:
            YAML content as a string.
        """
        import io

        stream = io.StringIO()
        self._yaml.dump(data, stream)
        return stream.getvalue()

    def add_orphan_mode(self, path: Path) -> None:
        """Add orphan: true to a pre-commit config file.

        This is used to mark subproject pre-commit configs as orphans
        so they don't interfere with the root pre-commit config.

        Args:
            path: Path to the pre-commit config file.

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        data = self.read(path)

        # Add orphan: true at the top level if not already present
        if "orphan" not in data:
            # Insert orphan at the beginning by rebuilding the map
            # We use insert to add at position 0
            data.insert(0, "orphan", True)
            data.yaml_set_comment_before_after_key(
                "orphan",
                before="Mark as orphan to avoid conflicts with root pre-commit config",
            )

        self.write(path, data)

    def remove_orphan_mode(self, path: Path) -> None:
        """Remove orphan: true from a pre-commit config file.

        Args:
            path: Path to the pre-commit config file.

        Raises:
            InvalidConfigurationError: If the file cannot be modified.
        """
        data = self.read(path)

        if "orphan" in data:
            del data["orphan"]

        self.write(path, data)

    def get_value(self, data: CommentedMap, *keys: str, default: Any = None) -> Any:
        """Get a nested value from YAML data.

        Args:
            data: The YAML data to search.
            *keys: Sequence of keys to traverse.
            default: Default value if key path doesn't exist.

        Returns:
            The value at the key path, or default if not found.
        """
        current: Any = data
        for key in keys:
            if isinstance(current, CommentedMap) and key in current:
                current = current[key]
            elif isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        return current

    def set_value(self, data: CommentedMap, *keys: str, value: Any) -> None:
        """Set a nested value in YAML data, creating intermediate keys.

        Args:
            data: The YAML data to modify.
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
                current[key] = CommentedMap()
            current = current[key]

        current[keys[-1]] = value

    def merge_repos(self, base: CommentedMap, additional: CommentedMap) -> CommentedMap:
        """Merge pre-commit repos from additional into base.

        This is useful for combining pre-commit configurations from
        multiple sources while avoiding duplicate repos.

        Args:
            base: The base pre-commit config.
            additional: Additional pre-commit config to merge.

        Returns:
            Merged pre-commit config.
        """
        base_repos: CommentedSeq = base.get("repos", CommentedSeq())
        additional_repos: CommentedSeq = additional.get("repos", CommentedSeq())

        # Build a set of existing repo URLs
        existing_urls: set[str] = set()
        for repo in base_repos:
            if isinstance(repo, dict) and "repo" in repo:
                existing_urls.add(repo["repo"])

        # Add repos that don't already exist
        for repo in additional_repos:
            if isinstance(repo, dict) and "repo" in repo:
                if repo["repo"] not in existing_urls:
                    base_repos.append(repo)
                    existing_urls.add(repo["repo"])

        base["repos"] = base_repos
        return base
