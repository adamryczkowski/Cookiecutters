"""Base class for version sources."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource


@dataclass
class DiscoveryResult:
    """Result of version discovery with error handling."""

    versions: list[VersionInfo]
    error_message: str | None = None
    remediation_hint: str | None = None


class VersionSourceBase(ABC):
    """Abstract base class for version sources.

    All sources use synchronous subprocess calls via sync_subprocess module.
    """

    @property
    @abstractmethod
    def source_type(self) -> VersionSource:
        """Return the source type identifier."""
        ...

    @property
    def priority(self) -> int:
        """Return the default priority for versions from this source.

        Higher values indicate higher priority.
        """
        return 50

    @abstractmethod
    def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover available versions for a tool requirement.

        Args:
            requirement: The tool requirement to discover versions for

        Returns:
            List of discovered versions
        """
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """Check if this source is available.

        Returns:
            True if the source can be used, False otherwise
        """
        ...

    def discover_safe(self, requirement: ToolRequirement) -> DiscoveryResult:
        """Discover versions with error handling.

        Returns a DiscoveryResult with versions and any error message.
        This method catches exceptions and formats them with remediation hints.

        Args:
            requirement: The tool requirement to discover versions for

        Returns:
            DiscoveryResult with versions and optional error message
        """
        try:
            versions = self.discover(requirement)
            return DiscoveryResult(versions=versions)
        except FileNotFoundError as e:
            return DiscoveryResult(
                versions=[],
                error_message=f"{self.source_type.value}: Command not found - {e}",
                remediation_hint=self._get_remediation_hint(e),
            )
        except Exception as e:
            return DiscoveryResult(
                versions=[],
                error_message=f"{self.source_type.value}: {e}",
                remediation_hint=self._get_remediation_hint(e),
            )

    def _get_remediation_hint(self, error: Exception) -> str | None:
        """Get a remediation hint for the given error.

        Override in subclasses to provide source-specific hints.

        Args:
            error: The exception that occurred

        Returns:
            A hint for how to fix the error, or None
        """
        return None

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(source_type={self.source_type})"
