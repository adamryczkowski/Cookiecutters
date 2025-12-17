"""Spack buildcache version source."""

import asyncio
import json
import os

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase
from spack_version_discovery.sources.spack_installed import find_spack_command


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

    async def is_available(self) -> bool:
        """Check if Spack is available."""
        return self.spack_cmd is not None

    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions available in Spack buildcaches.

        Args:
            requirement: The tool requirement

        Returns:
            List of available buildcache versions
        """
        if not await self.is_available():
            return []

        package_name = requirement.effective_spack_package

        try:
            # Run spack buildcache list to get available binaries
            # Note: This command may take a while as it queries remote mirrors
            process = await asyncio.create_subprocess_exec(
                self.spack_cmd,  # type: ignore[arg-type]
                "buildcache",
                "list",
                "--json",
                package_name,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "LC_ALL": "C"},
            )
            stdout, _ = await asyncio.wait_for(
                process.communicate(),
                timeout=60.0,  # Longer timeout for network operations
            )

            if process.returncode != 0:
                return []

            # Parse JSON output
            output = stdout.decode("utf-8", errors="replace")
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

        except (asyncio.TimeoutError, OSError, json.JSONDecodeError):
            return []
