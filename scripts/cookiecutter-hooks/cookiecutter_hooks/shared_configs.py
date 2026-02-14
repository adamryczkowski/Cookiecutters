"""Manages static configuration files for generated projects."""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from .shared_file_manager import SharedFileManager


class SharedConfigManager(SharedFileManager):
    """Manages static configuration files for generated projects.

    Copies config files from the central shared-configs directory to the
    generated project. Unlike scripts, config files are NOT made executable.
    """

    AVAILABLE_CONFIGS: ClassVar[dict[str, str]] = {
        "poetry.toml": "Poetry configuration for in-project virtualenvs",
    }

    def get_default_source_dir(self) -> Path:
        """Return path to shared-configs directory."""
        return Path(__file__).parent.parent.parent / "shared-configs"

    def get_available_files(self) -> dict[str, str]:
        """Return available configs."""
        return self.AVAILABLE_CONFIGS
