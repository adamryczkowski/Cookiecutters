"""Base class for version sources."""

from abc import ABC, abstractmethod

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource


class VersionSourceBase(ABC):
    """Abstract base class for version sources."""

    @property
    @abstractmethod
    def source_type(self) -> VersionSource:
        """Return the source type identifier."""
        ...

    @property
    @abstractmethod
    def priority(self) -> int:
        """Return the default priority for versions from this source.

        Higher values indicate higher priority.
        """
        ...

    @abstractmethod
    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover available versions for a tool requirement.

        Args:
            requirement: The tool requirement to discover versions for

        Returns:
            List of discovered versions
        """
        ...

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if this source is available.

        Returns:
            True if the source can be used, False otherwise
        """
        ...

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(source_type={self.source_type})"
