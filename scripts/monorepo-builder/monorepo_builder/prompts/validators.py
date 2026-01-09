"""Input validators for interactive prompts."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

# Pattern for valid monorepo/subproject names
# Must be lowercase, start with a letter, contain only letters, numbers, underscores, hyphens
NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_-]*$")

# Pattern for valid Python version strings (e.g., "3.12", "3.11")
PYTHON_VERSION_PATTERN = re.compile(r"^\d+\.\d+$")


def validate_monorepo_name(name: str) -> bool | str:
    """Validate a monorepo name.

    Args:
        name: The name to validate.

    Returns:
        True if valid, or an error message string if invalid.
    """
    if not name:
        return "Monorepo name cannot be empty"

    if not NAME_PATTERN.match(name):
        return (
            "Name must be lowercase, start with a letter, "
            "and contain only letters, numbers, underscores, and hyphens"
        )

    return True


def validate_subproject_name(name: str) -> bool | str:
    """Validate a subproject name.

    Args:
        name: The name to validate.

    Returns:
        True if valid, or an error message string if invalid.
    """
    if not name:
        return "Subproject name cannot be empty"

    if not NAME_PATTERN.match(name):
        return (
            "Name must be lowercase, start with a letter, "
            "and contain only letters, numbers, underscores, and hyphens"
        )

    return True


def validate_path_not_exists(path_str: str) -> bool | str:
    """Validate that a path does not already exist.

    Args:
        path_str: The path string to validate.

    Returns:
        True if the path does not exist, or an error message if it does.
    """
    if not path_str:
        return "Path cannot be empty"

    path = Path(path_str).expanduser().resolve()

    if path.exists():
        return f"Path already exists: {path}"

    return True


def validate_path_is_directory(path_str: str) -> bool | str:
    """Validate that a path exists and is a directory.

    Args:
        path_str: The path string to validate.

    Returns:
        True if valid, or an error message string if invalid.
    """
    if not path_str:
        return "Path cannot be empty"

    path = Path(path_str).expanduser().resolve()

    if not path.exists():
        return f"Path does not exist: {path}"

    if not path.is_dir():
        return f"Path is not a directory: {path}"

    return True


def validate_python_version(version: str) -> bool | str:
    """Validate a Python version string.

    Args:
        version: The version string to validate (e.g., "3.12").

    Returns:
        True if valid, or an error message string if invalid.
    """
    if not version:
        return "Python version cannot be empty"

    if not PYTHON_VERSION_PATTERN.match(version):
        return "Python version must be in format X.Y (e.g., 3.12)"

    # Parse and validate version numbers
    try:
        major, minor = map(int, version.split("."))
        if major < 3 or (major == 3 and minor < 10):
            return "Python version must be 3.10 or higher"
    except ValueError:
        return "Invalid Python version format"

    return True


def validate_unique_name(
    existing_names: set[str],
) -> Callable[[str], bool | str]:
    """Create a validator that checks for unique names.

    Args:
        existing_names: Set of names that already exist.

    Returns:
        A validator function that checks if a name is unique.
    """

    def validator(name: str) -> bool | str:
        # First validate the name format
        result = validate_subproject_name(name)
        if result is not True:
            return result

        if name in existing_names:
            return f"Name '{name}' is already used by another subproject"

        return True

    return validator


def validate_non_empty(value: str) -> bool | str:
    """Validate that a value is not empty.

    Args:
        value: The value to validate.

    Returns:
        True if not empty, or an error message if empty.
    """
    if not value or not value.strip():
        return "Value cannot be empty"
    return True
