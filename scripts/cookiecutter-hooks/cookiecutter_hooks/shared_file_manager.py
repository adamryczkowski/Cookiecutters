"""Base class for file managers that copy from central locations."""

from __future__ import annotations

import shutil
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass
class CopyResult:
    """Result of file copy operation."""

    copied: list[Path]
    skipped: list[str]
    errors: list[str]

    @property
    def success(self) -> bool:
        """True if no errors occurred."""
        return len(self.errors) == 0


class SharedFileManager(ABC):
    """Base class for file managers that copy from central locations.

    Provides common infrastructure for copying files, tracking results,
    and reporting errors. Subclasses specialize for different file types.
    """

    def __init__(
        self,
        project_root: Path,
        source_dir: Path | None = None,
    ) -> None:
        """Initialize with project root and optional custom source.

        Args:
            project_root: Root directory of generated project
            source_dir: Override default source location
        """
        self._project_root = project_root
        self._source_dir = source_dir or self.get_default_source_dir()
        self._copied_files: list[Path] = []
        self._errors: list[str] = []

    @abstractmethod
    def get_default_source_dir(self) -> Path:
        """Return default source directory for this manager."""
        ...

    @abstractmethod
    def get_available_files(self) -> dict[str, str]:
        """Return dict of available files and their descriptions."""
        ...

    def copy_file(
        self,
        file_name: str,
        target_subdir: str,
    ) -> bool:
        """Copy a single file to the project.

        Args:
            file_name: Name of file from get_available_files()
            target_subdir: Subdirectory within project_root

        Returns:
            True if copied successfully
        """
        source_path = self._source_dir / file_name
        target_dir = self._project_root / target_subdir
        target_path = target_dir / file_name

        # Check if source file exists
        if not source_path.exists():
            self._errors.append(f"File not found: {file_name}")
            return False

        # Create target directory if needed
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
        except PermissionError as e:
            self._errors.append(f"Permission denied creating directory {target_dir}: {e}")
            return False

        # Copy the file
        try:
            shutil.copy2(source_path, target_path)
            self._copied_files.append(target_path)
            return True
        except PermissionError as e:
            self._errors.append(f"Permission denied copying {file_name}: {e}")
            return False
        except OSError as e:
            self._errors.append(f"Error copying {file_name}: {e}")
            return False

    def copy_files(
        self,
        file_names: Sequence[str],
        target_subdir: str,
    ) -> CopyResult:
        """Copy multiple files and return detailed result.

        Args:
            file_names: List of file names to copy
            target_subdir: Subdirectory within project_root

        Returns:
            CopyResult with copied paths and any errors
        """
        copied: list[Path] = []
        skipped: list[str] = []
        errors: list[str] = []

        for file_name in file_names:
            # Track errors before this copy attempt
            errors_before = len(self._errors)

            success = self.copy_file(file_name, target_subdir)

            if success:
                # Get the last copied file (just added)
                copied.append(self._copied_files[-1])
            else:
                # Capture any new errors
                new_errors = self._errors[errors_before:]
                errors.extend(new_errors)

        return CopyResult(copied=copied, skipped=skipped, errors=errors)

    @property
    def copied_files(self) -> list[Path]:
        """Return list of files that were copied."""
        return self._copied_files.copy()

    @property
    def errors(self) -> list[str]:
        """Return list of errors encountered."""
        return self._errors.copy()
