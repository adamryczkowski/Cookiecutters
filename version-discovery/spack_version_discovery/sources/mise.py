"""Mise-en-place version source."""

import asyncio
import json
import os
import shutil
from pathlib import Path

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase


class MiseSource(VersionSourceBase):
    """Discover versions from mise-en-place.

    mise is a polyglot tool version manager that can manage Python, Node.js,
    Ruby, and many other tools.

    References:
        - https://mise.jdx.dev/cli/ls.html
        - https://mise.jdx.dev/cli/ls-remote.html
    """

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.MISE

    @property
    def priority(self) -> int:
        # High priority - pre-built binaries, fast to install
        return 85

    async def is_available(self) -> bool:
        """Check if mise is installed."""
        return self._find_mise() is not None

    def _find_mise(self) -> str | None:
        """Find the mise executable.

        Checks:
        1. System PATH
        2. ~/.local/bin/mise (common install location)

        Returns:
            Path to mise executable, or None if not found
        """
        # Check PATH first
        mise_path = shutil.which("mise")
        if mise_path:
            return mise_path

        # Check common install location
        local_mise = Path.home() / ".local" / "bin" / "mise"
        if local_mise.exists() and os.access(local_mise, os.X_OK):
            return str(local_mise)

        return None

    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions of a tool from mise.

        Uses `mise ls --json` to list installed versions.

        Args:
            requirement: The tool requirement

        Returns:
            List of VersionInfo for all discovered versions
        """
        mise_path = self._find_mise()
        if not mise_path:
            return []

        tool_name = requirement.name
        versions: list[VersionInfo] = []

        try:
            # Run mise ls --json --installed to get installed versions
            process = await asyncio.create_subprocess_exec(
                mise_path,
                "ls",
                "--json",
                "--installed",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "LC_ALL": "C"},
            )
            stdout, _ = await asyncio.wait_for(
                process.communicate(),
                timeout=10.0,
            )

            if process.returncode != 0:
                return []

            # Parse JSON output
            # Format: {"node": [{"version": "20.0.0", "install_path": "...", ...}], ...}
            data = json.loads(stdout.decode("utf-8", errors="replace"))

            # Normalize tool name for mise (e.g., python3 -> python)
            mise_tool_name = self._normalize_tool_name(tool_name)

            if mise_tool_name not in data:
                return []

            for entry in data[mise_tool_name]:
                version_str = entry.get("version")
                if not version_str:
                    continue

                install_path = entry.get("install_path")
                tool_path = None
                if install_path:
                    # Construct path to the executable
                    tool_path = self._find_executable_in_install_path(
                        install_path, tool_name
                    )

                versions.append(
                    VersionInfo(
                        version=version_str,
                        source=self.source_type,
                        path=tool_path,
                        is_installed=True,
                        priority=self.priority,
                    )
                )

        except (asyncio.TimeoutError, OSError, json.JSONDecodeError, ValueError):
            pass

        return versions

    def _normalize_tool_name(self, tool_name: str) -> str:
        """Normalize tool name for mise.

        Args:
            tool_name: The tool name from the requirement

        Returns:
            Normalized tool name for mise
        """
        # Map common tool names to mise tool names
        name_map = {
            "python3": "python",
            "node": "node",
            "nodejs": "node",
            "ruby": "ruby",
            "go": "go",
            "golang": "go",
            "rust": "rust",
            "java": "java",
            "openjdk": "java",
        }
        return name_map.get(tool_name, tool_name)

    def _find_executable_in_install_path(
        self, install_path: str, tool_name: str
    ) -> Path | None:
        """Find the executable for a tool in the mise install path.

        Args:
            install_path: The mise install path (e.g., ~/.mise/installs/python/3.12.0)
            tool_name: The tool name

        Returns:
            Path to the executable, or None if not found
        """
        install_dir = Path(install_path)
        if not install_dir.exists():
            return None

        # Common executable locations
        bin_dir = install_dir / "bin"

        # Normalize tool name for executable search
        exe_names = [tool_name]
        if tool_name == "python3":
            exe_names = ["python3", "python"]
        elif tool_name == "python":
            exe_names = ["python", "python3"]
        elif tool_name in ("node", "nodejs"):
            exe_names = ["node"]
        elif tool_name in ("go", "golang"):
            exe_names = ["go"]

        for exe_name in exe_names:
            exe_path = bin_dir / exe_name
            if exe_path.exists() and os.access(exe_path, os.X_OK):
                return exe_path

        return None


class MiseRemoteSource(VersionSourceBase):
    """Discover versions available for download from mise-en-place.

    Uses `mise ls-remote <tool>` to list versions available for installation.

    References:
        - https://mise.jdx.dev/cli/ls-remote.html
    """

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.MISE_REMOTE

    @property
    def priority(self) -> int:
        # Lower priority than installed - requires download
        return 75

    async def is_available(self) -> bool:
        """Check if mise is installed."""
        return self._find_mise() is not None

    def _find_mise(self) -> str | None:
        """Find the mise executable.

        Checks:
        1. System PATH
        2. ~/.local/bin/mise (common install location)

        Returns:
            Path to mise executable, or None if not found
        """
        # Check PATH first
        mise_path = shutil.which("mise")
        if mise_path:
            return mise_path

        # Check common install location
        local_mise = Path.home() / ".local" / "bin" / "mise"
        if local_mise.exists() and os.access(local_mise, os.X_OK):
            return str(local_mise)

        return None

    def _normalize_tool_name(self, tool_name: str) -> str:
        """Normalize tool name for mise.

        Args:
            tool_name: The tool name from the requirement

        Returns:
            Normalized tool name for mise
        """
        # Map common tool names to mise tool names
        name_map = {
            "python3": "python",
            "node": "node",
            "nodejs": "node",
            "ruby": "ruby",
            "go": "go",
            "golang": "go",
            "rust": "rust",
            "java": "java",
            "openjdk": "java",
        }
        return name_map.get(tool_name, tool_name)

    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions available for download from mise.

        Uses `mise ls-remote <tool> --json` to list available versions.

        Args:
            requirement: The tool requirement

        Returns:
            List of VersionInfo for all available versions
        """
        mise_path = self._find_mise()
        if not mise_path:
            return []

        tool_name = requirement.name
        mise_tool_name = self._normalize_tool_name(tool_name)
        versions: list[VersionInfo] = []

        try:
            # Run mise ls-remote <tool> --json to get available versions
            process = await asyncio.create_subprocess_exec(
                mise_path,
                "ls-remote",
                mise_tool_name,
                "--json",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "LC_ALL": "C"},
            )
            stdout, _ = await asyncio.wait_for(
                process.communicate(),
                timeout=30.0,  # Remote queries can take longer
            )

            if process.returncode != 0:
                return []

            # Parse JSON output
            # Format: [{"version": "3.12.0", "created_at": "..."}, ...]
            data = json.loads(stdout.decode("utf-8", errors="replace"))

            if not isinstance(data, list):
                return []

            for entry in data:
                if isinstance(entry, dict):
                    version_str = entry.get("version")
                elif isinstance(entry, str):
                    version_str = entry
                else:
                    continue

                if not version_str:
                    continue

                # Skip non-standard versions (e.g., pypy, anaconda)
                # Only include versions that look like semantic versions
                if not self._is_standard_version(version_str):
                    continue

                versions.append(
                    VersionInfo(
                        version=version_str,
                        source=self.source_type,
                        path=None,  # Not installed yet
                        is_installed=False,
                        priority=self.priority,
                    )
                )

        except (asyncio.TimeoutError, OSError, json.JSONDecodeError, ValueError):
            pass

        return versions

    def _is_standard_version(self, version_str: str) -> bool:
        """Check if a version string looks like a standard semantic version.

        Args:
            version_str: The version string to check

        Returns:
            True if it looks like a standard version (e.g., 3.12.0)
        """
        import re

        # Match versions like 3.12.0, 3.12, 20.0.0, etc.
        # Exclude versions with prefixes like pypy-, anaconda-, etc.
        return bool(re.match(r"^\d+\.\d+(\.\d+)?$", version_str))
