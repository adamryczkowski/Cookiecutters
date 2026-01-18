"""Spack repository version source."""

import asyncio
import os
import re

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase
from spack_version_discovery.sources.spack_installed import find_spack_command


class SpackRepositorySource(VersionSourceBase):
    """Discover versions from Spack package repository."""

    def __init__(self, spack_cmd: str | None = None) -> None:
        """Initialize the source.

        Args:
            spack_cmd: Path to spack command (auto-detected if None)
        """
        self._spack_cmd = spack_cmd
        self._buildable_cache: dict[str, bool] = {}

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.SPACK_REPOSITORY

    @property
    def priority(self) -> int:
        # Lower priority - requires building from source
        return 50

    @property
    def spack_cmd(self) -> str | None:
        """Get the spack command path."""
        if self._spack_cmd is None:
            self._spack_cmd = find_spack_command()
        return self._spack_cmd

    async def is_available(self) -> bool:
        """Check if Spack is available."""
        return self.spack_cmd is not None

    async def is_buildable(self, package_name: str) -> bool:
        """Check if a package is buildable in Spack.

        A package is not buildable if it has 'buildable: false' in the
        Spack packages configuration.

        Args:
            package_name: The Spack package name

        Returns:
            True if the package can be built, False otherwise
        """
        if package_name in self._buildable_cache:
            return self._buildable_cache[package_name]

        if not await self.is_available():
            return True  # Assume buildable if we can't check

        try:
            # Query spack config for packages
            process = await asyncio.create_subprocess_exec(
                self.spack_cmd,  # type: ignore[arg-type]
                "config",
                "get",
                "packages",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "LC_ALL": "C"},
            )
            stdout, _ = await asyncio.wait_for(
                process.communicate(),
                timeout=10.0,
            )

            if process.returncode != 0:
                self._buildable_cache[package_name] = True
                return True

            output = stdout.decode("utf-8", errors="replace")

            # Parse YAML-like output to find package config
            # Look for pattern like:
            #   cmake:
            #     ...
            #     buildable: false
            in_package = False
            for line in output.split("\n"):
                # Check if we're entering a package section
                if line.startswith("  ") and not line.startswith("    "):
                    stripped = line.strip()
                    if stripped.endswith(":"):
                        pkg = stripped[:-1]
                        in_package = pkg == package_name
                elif in_package:
                    stripped = line.strip()
                    if stripped == "buildable: false":
                        self._buildable_cache[package_name] = False
                        return False
                    # If we hit another top-level key, stop looking
                    if not line.startswith("    ") and line.strip():
                        break

            self._buildable_cache[package_name] = True
            return True

        except (asyncio.TimeoutError, OSError):
            self._buildable_cache[package_name] = True
            return True

    def _get_spack_package_name(self, tool_name: str) -> str:
        """Map tool name to Spack package name.

        Args:
            tool_name: The tool name from the requirement

        Returns:
            Spack package name
        """
        # Map common tool names to Spack package names
        name_map = {
            "protoc": "protobuf",
            "protobuf": "protobuf",
        }
        return name_map.get(tool_name, tool_name)

    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions available in Spack repository.

        Args:
            requirement: The tool requirement

        Returns:
            List of available repository versions
        """
        if not await self.is_available():
            return []

        # Use explicit spack_package if provided, otherwise map tool name
        package_name = (
            requirement.spack_package
            if requirement.spack_package
            else self._get_spack_package_name(requirement.name)
        )

        # Check if package is buildable - if not, don't show repository versions
        if not await self.is_buildable(package_name):
            return []

        try:
            # Run spack versions to get all available versions
            process = await asyncio.create_subprocess_exec(
                self.spack_cmd,  # type: ignore[arg-type]
                "versions",
                "--safe",  # Only show safe versions
                package_name,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "LC_ALL": "C"},
            )
            stdout, _ = await asyncio.wait_for(
                process.communicate(),
                timeout=30.0,
            )

            if process.returncode != 0:
                return []

            # Parse output - each line contains a version
            output = stdout.decode("utf-8", errors="replace")
            versions = []

            for line in output.strip().split("\n"):
                line = line.strip()
                if not line:
                    continue

                # Skip header lines
                if line.startswith("=") or line.startswith("Safe"):
                    continue

                # Extract version (may have annotations like [preferred])
                match = re.match(r"^\s*(\S+)", line)
                if match:
                    version = match.group(1)
                    # Skip non-version entries
                    if not re.match(r"^\d", version):
                        continue

                    versions.append(
                        VersionInfo(
                            version=version,
                            source=self.source_type,
                            spack_spec=package_name,
                            is_installed=False,
                            priority=self.priority,
                        )
                    )

            return versions

        except (asyncio.TimeoutError, OSError):
            return []
