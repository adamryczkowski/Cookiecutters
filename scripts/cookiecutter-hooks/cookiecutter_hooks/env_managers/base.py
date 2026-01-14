"""Abstract base class for environment managers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class EnvManager(ABC):
    """Abstract base class for environment managers.

    Environment managers handle the setup and activation of development
    environments for generated projects. Examples include Spack, mise, and mamba.
    """

    name: str  # "spack", "mise", "mamba"

    @abstractmethod
    def is_available(self) -> bool:
        """Check if this manager is installed on the system."""

    @abstractmethod
    def is_environment_ready(self, project_dir: Path) -> bool:
        """Check if the project environment is fully set up."""

    @abstractmethod
    def get_config_files(self) -> list[str]:
        """Return list of config files used by this manager (e.g., spack.yaml)."""

    @abstractmethod
    def get_activation_script_content(self) -> str:
        """Return the content for the activation script."""

    @abstractmethod
    def get_ensure_script_content(self, **kwargs: str) -> str:
        """Return the content for the ensure script.

        Args:
            **kwargs: Template variables for the ensure script (e.g., version numbers).
        """
