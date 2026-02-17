"""Spack buildcache version source."""

import json
import os

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase
from spack_version_discovery.sources.spack_installed import find_spack_command
from spack_version_discovery.sync_subprocess import run_command


class SpackBuildcacheSource(VersionSourceBase):
    """Discover versions from Spack buildcaches."""

    def __init__(self, spack_cmd: str | None = None) -> None:
        """Initialize the source.

        Args:
            spack_cmd: Path to spack command (auto-detected if None)
        """
        self._spack_cmd = spack_cmd

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.SPACK_BUILDCACHE

    @property
    def priority(self) -> int:
        # Medium-high priority - pre-built binaries
        return 70

    @property
    def spack_cmd(self) -> str | None:
        """Get the spack command path."""
        if self._spack_cmd is None:
            self._spack_cmd = find_spack_command()
        return self._spack_cmd

    def is_available(self) -> bool:
        """Check if Spack is available."""
        return self.spack_cmd is not None

    def _get_spack_package_name(self, tool_name: str) -> str:
        """Map tool name to Spack package name."""
        # Map common tool names to Spack package names
        name_map = {
            "protoc": "protobuf",
            "protobuf": "protobuf",
        }
        return name_map.get(tool_name, tool_name)

    def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions available in Spack buildcaches."""
        if not self.is_available():
            return []

        # Use explicit spack_package if provided, otherwise map tool name
        package_name = (
            requirement.spack_package
            if requirement.spack_package
            else self._get_spack_package_name(requirement.name)
        )

        if not self.spack_cmd:
            return []

        try:
            # Run spack buildcache list to get available binaries
            # Note: This command may take a while as it queries remote mirrors
            result = run_command(
                self.spack_cmd,
                "buildcache",
                "list",
                "--json",
                package_name,
                timeout=60.0,  # Longer timeout for network operations
                env={**os.environ, "LC_ALL": "C"},
            )

            if result.returncode != 0:
                return []

            # Parse JSON output
            output = result.stdout
            if not output.strip():
                return []

            data = json.loads(output)
            versions = []
            seen_versions: set[str] = set()

            for spec in data:
                version = spec.get("version")
                if not version or version in seen_versions:
                    continue

                seen_versions.add(version)

                # Extract variants
                variants = {}
                for variant_name, variant_value in spec.get("variants", {}).items():
                    variants[variant_name] = variant_value

                versions.append(
                    VersionInfo(
                        version=str(version),
                        source=self.source_type,
                        spack_spec=spec.get("name", package_name),
                        variants=variants,
                        is_installed=False,
                        priority=self.priority,
                    )
                )

            return versions

        except (OSError, json.JSONDecodeError):
            return []

    def _get_remediation_hint(self, error: Exception) -> str | None:
        """Get remediation hint for Spack buildcache errors."""
        error_str = str(error).lower()
        if "timeout" in error_str:
            return "Buildcache query timed out. Check network connection."
        if "not found" in error_str:
            return "Install Spack: https://spack.readthedocs.io/en/latest/getting_started.html"
        return None
