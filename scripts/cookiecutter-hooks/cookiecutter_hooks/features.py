"""Optional features management for cookiecutter templates.

This module provides a FeatureManager class that handles optional features
in generated projects. It supports checking feature status and removing
files associated with disabled features.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any


def _parse_bool(value: Any) -> bool:
    """Parse a value as boolean.

    Handles various representations: bool, str ("true", "yes", "1", "y"),
    and numeric values.
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in ("true", "yes", "1", "y")
    if isinstance(value, (int, float)):
        return bool(value)
    return False


class FeatureManager:
    """Manages optional features for a generated project.

    Features are identified by name and can be enabled or disabled.
    The manager provides methods to check feature status and remove
    files associated with disabled features.
    """

    def __init__(self, root: Path, features: dict[str, Any] | None = None):
        """Initialize the FeatureManager.

        Args:
            root: Root directory of the generated project.
            features: Dictionary mapping feature names to their enabled status.
                      Values are parsed as booleans (accepts bool, str, int).
                      If None, an empty feature set is used.
        """
        self._root = root
        self._features: dict[str, bool] = {}
        if features:
            for name, value in features.items():
                self._features[name] = _parse_bool(value)
        self._removed_files: list[str] = []
        self._removed_dirs: list[str] = []
        self._errors: list[str] = []

    @property
    def root(self) -> Path:
        """Return the project root directory."""
        return self._root

    @property
    def removed_files(self) -> list[str]:
        """Return list of files that were removed."""
        return self._removed_files.copy()

    @property
    def removed_dirs(self) -> list[str]:
        """Return list of directories that were removed."""
        return self._removed_dirs.copy()

    @property
    def errors(self) -> list[str]:
        """Return list of errors encountered during file removal."""
        return self._errors.copy()

    def is_enabled(self, feature_name: str) -> bool:
        """Check if a feature is enabled.

        Args:
            feature_name: Name of the feature to check.

        Returns:
            True if the feature is enabled, False otherwise.
            Returns False for unknown features.
        """
        return self._features.get(feature_name, False)

    def set_feature(self, feature_name: str, enabled: Any) -> None:
        """Set the enabled status of a feature.

        Args:
            feature_name: Name of the feature.
            enabled: Whether the feature is enabled (parsed as boolean).
        """
        self._features[feature_name] = _parse_bool(enabled)

    def remove_files(self, files: list[str]) -> list[str]:
        """Remove specified files from the project.

        Args:
            files: List of file paths relative to the project root.

        Returns:
            List of messages describing the operations performed.
        """
        messages: list[str] = []

        for file_path in files:
            full_path = self._root / file_path
            if not full_path.exists():
                continue

            try:
                if full_path.is_file():
                    full_path.unlink()
                    self._removed_files.append(file_path)
                    messages.append(f"Removed file: {file_path}")
                elif full_path.is_dir():
                    shutil.rmtree(full_path)
                    self._removed_dirs.append(file_path)
                    messages.append(f"Removed directory: {file_path}")
            except Exception as e:  # noqa: BLE001
                error_msg = f"Failed to remove {file_path}: {e}"
                self._errors.append(error_msg)
                messages.append(error_msg)

        return messages

    def remove_empty_dirs(self, dirs: list[str]) -> list[str]:
        """Remove directories only if they are empty.

        Args:
            dirs: List of directory paths relative to the project root.

        Returns:
            List of messages describing the operations performed.
        """
        messages: list[str] = []

        for dir_path in dirs:
            full_path = self._root / dir_path
            if not full_path.exists() or not full_path.is_dir():
                continue

            try:
                if not any(full_path.iterdir()):
                    full_path.rmdir()
                    self._removed_dirs.append(dir_path)
                    messages.append(f"Removed empty directory: {dir_path}")
            except Exception as e:  # noqa: BLE001
                error_msg = f"Failed to remove directory {dir_path}: {e}"
                self._errors.append(error_msg)
                messages.append(error_msg)

        return messages

    def remove_feature_files(
        self, feature_name: str, files: list[str], dirs: list[str] | None = None
    ) -> list[str]:
        """Remove files associated with a disabled feature.

        If the feature is enabled, no files are removed.

        Args:
            feature_name: Name of the feature to check.
            files: List of file paths to remove if feature is disabled.
            dirs: Optional list of directories to remove if empty after file removal.

        Returns:
            List of messages describing the operations performed.
        """
        if self.is_enabled(feature_name):
            return []

        messages = self.remove_files(files)

        if dirs:
            messages.extend(self.remove_empty_dirs(dirs))

        return messages

    def get_summary(self) -> list[str]:
        """Get a summary of all feature operations.

        Returns:
            List of summary messages.
        """
        summary: list[str] = []

        if self._removed_files:
            summary.append(f"Removed {len(self._removed_files)} file(s)")
        if self._removed_dirs:
            summary.append(f"Removed {len(self._removed_dirs)} directory(ies)")
        if self._errors:
            summary.append(f"Encountered {len(self._errors)} error(s)")

        return summary
