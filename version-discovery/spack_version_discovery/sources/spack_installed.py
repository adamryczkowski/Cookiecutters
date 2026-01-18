"""Spack installed packages version source."""

import asyncio
import json
import os
import shutil
from pathlib import Path

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase


def find_spack_command() -> str | None:
    """Find the spack command in PATH or common locations.

    Returns:
        Path to spack command or None if not found
    """
    # First check PATH
    spack_in_path = shutil.which("spack")
    if spack_in_path:
        return spack_in_path

    # Check common installation locations
    home = Path.home()
    common_locations = [
        home / ".local" / "share" / "spack" / "bin" / "spack",
        home / "spack" / "bin" / "spack",
        home / ".spack" / "bin" / "spack",
        Path("/opt/spack/bin/spack"),
        Path("/usr/local/spack/bin/spack"),
    ]

    for location in common_locations:
        if location.exists() and os.access(location, os.X_OK):
            return str(location)

    return None


class SpackInstalledSource(VersionSourceBase):
    """Discover versions from Spack-installed packages."""

    def __init__(self, spack_cmd: str | None = None) -> None:
        """Initialize the source.

        Args:
            spack_cmd: Path to spack command (auto-detected if None)
        """
        self._spack_cmd = spack_cmd

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.SPACK_INSTALLED

    @property
    def priority(self) -> int:
        # High priority - already installed via Spack
        return 90

    @property
    def spack_cmd(self) -> str | None:
        """Get the spack command path."""
        if self._spack_cmd is None:
            self._spack_cmd = find_spack_command()
        return self._spack_cmd

    async def is_available(self) -> bool:
        """Check if Spack is available."""
        return self.spack_cmd is not None

    async def _get_install_prefix(self, package_spec: str) -> str | None:
        """Get the installation prefix for a Spack package.

        Args:
            package_spec: The package spec (e.g., "python@3.12.12")

        Returns:
            The installation prefix path or None
        """
        try:
            process = await asyncio.create_subprocess_exec(
                self.spack_cmd,  # type: ignore[arg-type]
                "location",
                "-i",
                package_spec,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "LC_ALL": "C"},
            )
            stdout, _ = await asyncio.wait_for(
                process.communicate(),
                timeout=10.0,
            )

            if process.returncode != 0:
                return None

            prefix = stdout.decode("utf-8", errors="replace").strip()
            return prefix if prefix else None

        except (asyncio.TimeoutError, OSError):
            return None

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
        """Discover installed Spack packages.

        Args:
            requirement: The tool requirement

        Returns:
            List of installed versions
        """
        if not await self.is_available():
            return []

        # Use explicit spack_package if provided, otherwise map tool name
        package_name = (
            requirement.spack_package
            if requirement.spack_package
            else self._get_spack_package_name(requirement.name)
        )

        try:
            # Run spack find --json to get installed packages
            process = await asyncio.create_subprocess_exec(
                self.spack_cmd,  # type: ignore[arg-type]
                "find",
                "--json",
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

            # Parse JSON output
            output = stdout.decode("utf-8", errors="replace")
            if not output.strip():
                return []

            data = json.loads(output)
            versions = []

            for spec in data:
                version = spec.get("version")
                if not version:
                    continue

                # Skip external packages - these are system packages registered with Spack
                # but not actually installed by Spack. They have an "external" field.
                # These should be discovered by the system_path source instead.
                if spec.get("external"):
                    continue

                # Extract variants
                variants = {}
                for variant_name, variant_value in spec.get("parameters", {}).items():
                    if not isinstance(variant_value, list):  # Skip list params like cflags
                        variants[variant_name] = variant_value

                # Get the installation prefix using spack location
                spec_name = spec.get("name", package_name)
                package_spec = f"{spec_name}@{version}"
                prefix = await self._get_install_prefix(package_spec)

                # For spack packages, the executable is in bin/ under the prefix
                # We construct the path as {prefix}/bin/{tool_name}
                executable_path = None
                if prefix:
                    bin_dir = Path(prefix) / "bin"
                    tool_name = requirement.name
                    executable = bin_dir / tool_name

                    # Check if the executable exists and is executable
                    if executable.exists() and os.access(executable, os.X_OK):
                        executable_path = str(executable)
                    else:
                        # Try common variations (e.g., python3 for python)
                        for variant in [
                            f"{tool_name}3",
                            f"{tool_name}++",
                            f"{tool_name}-{version}",
                        ]:
                            variant_exec = bin_dir / variant
                            if variant_exec.exists() and os.access(variant_exec, os.X_OK):
                                executable_path = str(variant_exec)
                                break
                        # If no executable found on disk, construct the expected path
                        # This is useful for tests and when the path will be valid later
                        if not executable_path:
                            executable_path = str(executable)

                versions.append(
                    VersionInfo(
                        version=str(version),
                        source=self.source_type,
                        path=executable_path,
                        spack_spec=spec.get("name", package_name),
                        variants=variants,
                        is_installed=True,
                        priority=self.priority,
                    )
                )

            return versions

        except (asyncio.TimeoutError, OSError, json.JSONDecodeError):
            return []
