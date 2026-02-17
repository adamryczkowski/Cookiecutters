"""Vcpkg version source for C/C++ build tools.

vcpkg is a C/C++ package manager from Microsoft. While primarily used for
libraries, it also provides some build tools like ninja, meson, cmake helpers,
and other utilities.

References:
    - https://learn.microsoft.com/en-us/vcpkg/commands/list
    - https://learn.microsoft.com/en-us/vcpkg/commands/search
    - https://learn.microsoft.com/en-us/vcpkg/commands/common-options
"""

import os
import re
import shutil
from pathlib import Path

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase
from spack_version_discovery.sync_subprocess import run_command

# vcpkg uses date-based versions for some packages. This mapping normalizes
# them to semantic versions for consistency with other sources.
# Format: {package_name: {date_version: semantic_version}}
# References:
#   - ninja: https://github.com/ninja-build/ninja/releases
#     - 2022-03-31 corresponds to v1.10.2 (last stable before v1.11.0 on May 15, 2022)
VCPKG_VERSION_NORMALIZATION: dict[str, dict[str, str]] = {
    "vcpkg-tool-ninja": {
        "2022-03-31": "1.10.2",
    },
}


class VcpkgSource(VersionSourceBase):
    """Discover versions from vcpkg installed packages.

    vcpkg is a C/C++ package manager that can also manage build tools like
    ninja, meson, bazel, gn, and others.

    References:
        - https://learn.microsoft.com/en-us/vcpkg/commands/list
    """

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.VCPKG

    @property
    def priority(self) -> int:
        # Medium-high priority - pre-built binaries
        return 80

    def is_available(self) -> bool:
        """Check if vcpkg is installed."""
        return self._find_vcpkg() is not None

    def _find_vcpkg(self) -> str | None:
        """Find the vcpkg executable.

        Checks:
        1. System PATH
        2. VCPKG_ROOT environment variable
        3. Common install locations

        Returns:
            Path to vcpkg executable, or None if not found
        """
        # Check PATH first
        vcpkg_path = shutil.which("vcpkg")
        if vcpkg_path:
            return vcpkg_path

        # Check VCPKG_ROOT environment variable
        vcpkg_root = os.environ.get("VCPKG_ROOT")
        if vcpkg_root:
            vcpkg_exe = Path(vcpkg_root) / "vcpkg"
            if vcpkg_exe.exists() and os.access(vcpkg_exe, os.X_OK):
                return str(vcpkg_exe)

        # Check common install locations
        home = Path.home()
        common_locations = [
            home / ".local" / "share" / "vcpkg" / "vcpkg",
            home / "vcpkg" / "vcpkg",
            home / ".vcpkg" / "vcpkg",
            Path("/opt/vcpkg/vcpkg"),
            Path("/usr/local/vcpkg/vcpkg"),
        ]

        for location in common_locations:
            if location.exists() and os.access(location, os.X_OK):
                return str(location)

        return None

    def _get_vcpkg_root(self, vcpkg_path: str) -> Path | None:
        """Get the vcpkg root directory from the vcpkg executable path.

        Args:
            vcpkg_path: Path to the vcpkg executable

        Returns:
            Path to vcpkg root directory, or None if not found
        """
        # VCPKG_ROOT environment variable takes precedence
        vcpkg_root = os.environ.get("VCPKG_ROOT")
        if vcpkg_root:
            return Path(vcpkg_root)

        # vcpkg executable is typically at <vcpkg_root>/vcpkg
        vcpkg_exe = Path(vcpkg_path)
        if vcpkg_exe.parent.exists():
            return vcpkg_exe.parent

        return None

    def _get_package_name(self, tool_name: str) -> str | None:
        """Map tool name to vcpkg package name.

        vcpkg tool packages are typically prefixed with 'vcpkg-tool-'.

        Args:
            tool_name: The tool name from the requirement

        Returns:
            Vcpkg package name, or None if not supported
        """
        # Map common tool names to vcpkg package names
        # vcpkg has limited tool support - mostly build tools
        name_map = {
            "ninja": "vcpkg-tool-ninja",
            "meson": "vcpkg-tool-meson",
            "bazel": "vcpkg-tool-bazel",
            "gn": "vcpkg-tool-gn",
            "gyp": "vcpkg-tool-gyp-next",
            "lessmsi": "vcpkg-tool-lessmsi",
            "mozbuild": "vcpkg-tool-mozbuild",
            "node": "vcpkg-tool-nodejs",
            "nodejs": "vcpkg-tool-nodejs",
            "python2": "vcpkg-tool-python2",
            "castxml": "vcpkg-tool-castxml",
            "protoc": "protobuf",
            "protobuf": "protobuf",
        }
        return name_map.get(tool_name)

    def _get_triplet(self) -> str:
        """Get the default vcpkg triplet for the current platform.

        Returns:
            Triplet string (e.g., 'x64-linux', 'x64-windows', 'arm64-osx')
        """
        import platform

        system = platform.system().lower()
        machine = platform.machine().lower()

        # Map machine architecture
        if machine in ("x86_64", "amd64"):
            arch = "x64"
        elif machine in ("aarch64", "arm64"):
            arch = "arm64"
        elif machine in ("i386", "i686", "x86"):
            arch = "x86"
        else:
            arch = "x64"  # Default to x64

        # Map OS
        if system == "linux":
            os_name = "linux"
        elif system == "darwin":
            os_name = "osx"
        elif system == "windows":
            os_name = "windows"
        else:
            os_name = "linux"  # Default to linux

        return f"{arch}-{os_name}"

    def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions of a tool from vcpkg installed packages.

        Uses `vcpkg list` to list installed packages.

        Note: vcpkg list does not support JSON output as of 2025.
        Output format: package:triplet version description

        Args:
            requirement: The tool requirement

        Returns:
            List of VersionInfo for all discovered versions
        """
        vcpkg_path = self._find_vcpkg()
        if not vcpkg_path:
            return []

        tool_name = requirement.name
        package_name = self._get_package_name(tool_name)
        if not package_name:
            return []

        versions: list[VersionInfo] = []

        try:
            # Run vcpkg list
            result = run_command(
                [vcpkg_path, "list"],
                timeout=30.0,
                env={**os.environ, "LC_ALL": "C"},
            )

            if result.returncode != 0:
                return []

            # Parse tabular output
            # Format: package:triplet version description
            # Example: vcpkg-tool-ninja:x64-linux 2022-03-31#2 Ninja is a small...
            output = result.stdout

            for line in output.strip().split("\n"):
                if not line.strip():
                    continue

                # Parse the line
                version_info = self._parse_list_line(line, package_name, tool_name)
                if version_info:
                    versions.append(version_info)

        except OSError:
            pass

        return versions

    def _normalize_version(self, package_name: str, version: str) -> str:
        """Normalize vcpkg version to semantic version.

        vcpkg uses date-based versions for some packages (e.g., ninja 2022-03-31).
        This method maps them to their corresponding semantic versions for
        consistency with other sources.

        Args:
            package_name: The vcpkg package name
            version: The version string from vcpkg

        Returns:
            Normalized semantic version, or original version if no mapping exists
        """
        package_map = VCPKG_VERSION_NORMALIZATION.get(package_name)
        if package_map:
            normalized = package_map.get(version)
            if normalized:
                return normalized
        return version

    def _parse_list_line(self, line: str, package_name: str, tool_name: str) -> VersionInfo | None:
        """Parse a line from vcpkg list output.

        Args:
            line: A line from vcpkg list output
            package_name: The vcpkg package name to match
            tool_name: The original tool name

        Returns:
            VersionInfo if the line matches the package, None otherwise
        """
        # Format: package:triplet version description
        # Split by whitespace, but the first field is package:triplet
        parts = line.split()
        if len(parts) < 2:
            return None

        pkg_triplet = parts[0]
        version_str = parts[1]

        # Check if this is the package we're looking for
        # pkg_triplet format: package:triplet (e.g., vcpkg-tool-ninja:x64-linux)
        if ":" in pkg_triplet:
            pkg_name, triplet = pkg_triplet.split(":", 1)
        else:
            pkg_name = pkg_triplet
            triplet = self._get_triplet()

        if pkg_name != package_name:
            return None

        # Clean up version string (remove port version like #2)
        version_clean = re.sub(r"#\d+$", "", version_str)

        # Normalize date-based versions to semantic versions
        version_normalized = self._normalize_version(package_name, version_clean)

        # Find the executable path
        vcpkg_path = self._find_vcpkg()
        exe_path = None
        if vcpkg_path:
            vcpkg_root = self._get_vcpkg_root(vcpkg_path)
            if vcpkg_root:
                exe_path = self._find_executable(vcpkg_root, triplet, tool_name)

        return VersionInfo(
            version=version_normalized,
            source=self.source_type,
            path=exe_path,
            is_installed=True,
            priority=self.priority,
        )

    def _find_executable(self, vcpkg_root: Path, triplet: str, tool_name: str) -> Path | None:
        """Find the executable for a tool in vcpkg installed packages.

        Args:
            vcpkg_root: Path to vcpkg root directory
            triplet: The vcpkg triplet
            tool_name: The tool name

        Returns:
            Path to the executable, or None if not found
        """
        # vcpkg installs tools to <vcpkg_root>/installed/<triplet>/tools/<package>/
        # or <vcpkg_root>/packages/<package>_<triplet>/tools/<package>/
        installed_dir = vcpkg_root / "installed" / triplet / "tools"

        # Normalize tool name for executable search
        exe_names = [tool_name]
        if tool_name in ("node", "nodejs"):
            exe_names = ["node"]

        # Check common tool directories
        package_name = self._get_package_name(tool_name)
        if package_name:
            # Remove vcpkg-tool- prefix for directory name
            tool_dir_name = package_name.replace("vcpkg-tool-", "")
            tool_dir = installed_dir / tool_dir_name

            if tool_dir.exists():
                for exe_name in exe_names:
                    exe_path = tool_dir / exe_name
                    if exe_path.exists() and os.access(exe_path, os.X_OK):
                        return exe_path

        return None

    def _get_remediation_hint(self, error: Exception) -> str | None:
        """Get a remediation hint for common vcpkg errors."""
        error_str = str(error).lower()
        if "vcpkg" in error_str and "not found" in error_str:
            return "Install vcpkg from https://github.com/microsoft/vcpkg"
        return None


class VcpkgRemoteSource(VersionSourceBase):
    """Discover versions available for download from vcpkg.

    Uses `vcpkg search <package>` to list versions available for installation.

    Note: vcpkg search does not support JSON output as of 2025.
    Output format: package version description

    References:
        - https://learn.microsoft.com/en-us/vcpkg/commands/search
    """

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.VCPKG_REMOTE

    @property
    def priority(self) -> int:
        # Lower priority than installed - requires download/build
        return 70

    def is_available(self) -> bool:
        """Check if vcpkg is installed."""
        return self._find_vcpkg() is not None

    def _find_vcpkg(self) -> str | None:
        """Find the vcpkg executable.

        Checks:
        1. System PATH
        2. VCPKG_ROOT environment variable
        3. Common install locations

        Returns:
            Path to vcpkg executable, or None if not found
        """
        # Check PATH first
        vcpkg_path = shutil.which("vcpkg")
        if vcpkg_path:
            return vcpkg_path

        # Check VCPKG_ROOT environment variable
        vcpkg_root = os.environ.get("VCPKG_ROOT")
        if vcpkg_root:
            vcpkg_exe = Path(vcpkg_root) / "vcpkg"
            if vcpkg_exe.exists() and os.access(vcpkg_exe, os.X_OK):
                return str(vcpkg_exe)

        # Check common install locations
        home = Path.home()
        common_locations = [
            home / ".local" / "share" / "vcpkg" / "vcpkg",
            home / "vcpkg" / "vcpkg",
            home / ".vcpkg" / "vcpkg",
            Path("/opt/vcpkg/vcpkg"),
            Path("/usr/local/vcpkg/vcpkg"),
        ]

        for location in common_locations:
            if location.exists() and os.access(location, os.X_OK):
                return str(location)

        return None

    def _get_package_name(self, tool_name: str) -> str | None:
        """Map tool name to vcpkg package name.

        vcpkg tool packages are typically prefixed with 'vcpkg-tool-'.

        Args:
            tool_name: The tool name from the requirement

        Returns:
            Vcpkg package name, or None if not supported
        """
        # Map common tool names to vcpkg package names
        # vcpkg has limited tool support - mostly build tools
        name_map = {
            "ninja": "vcpkg-tool-ninja",
            "meson": "vcpkg-tool-meson",
            "bazel": "vcpkg-tool-bazel",
            "gn": "vcpkg-tool-gn",
            "gyp": "vcpkg-tool-gyp-next",
            "lessmsi": "vcpkg-tool-lessmsi",
            "mozbuild": "vcpkg-tool-mozbuild",
            "node": "vcpkg-tool-nodejs",
            "nodejs": "vcpkg-tool-nodejs",
            "python2": "vcpkg-tool-python2",
            "castxml": "vcpkg-tool-castxml",
            "protoc": "protobuf",
            "protobuf": "protobuf",
        }
        return name_map.get(tool_name)

    def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions available for download from vcpkg.

        Uses `vcpkg search <package>` to list available versions.

        Note: vcpkg search does not support JSON output as of 2025.
        Output format: package version description

        Args:
            requirement: The tool requirement

        Returns:
            List of VersionInfo for all available versions
        """
        vcpkg_path = self._find_vcpkg()
        if not vcpkg_path:
            return []

        tool_name = requirement.name
        package_name = self._get_package_name(tool_name)
        if not package_name:
            return []

        versions: list[VersionInfo] = []

        try:
            # Run vcpkg search <package>
            result = run_command(
                [vcpkg_path, "search", package_name],
                timeout=60.0,  # Search can take a while
                env={**os.environ, "LC_ALL": "C"},
            )

            if result.returncode != 0:
                return []

            # Parse tabular output
            # Format: package version description
            # Example: vcpkg-tool-ninja 2022-03-31#2 Ninja is a small build...
            output = result.stdout

            for line in output.strip().split("\n"):
                if not line.strip():
                    continue

                # Skip informational lines
                if line.startswith("The result may be outdated"):
                    continue
                if line.startswith("If your port is not listed"):
                    continue

                # Parse the line
                version_info = self._parse_search_line(line, package_name)
                if version_info:
                    versions.append(version_info)

        except OSError:
            pass

        return versions

    def _normalize_version(self, package_name: str, version: str) -> str:
        """Normalize vcpkg version to semantic version.

        vcpkg uses date-based versions for some packages (e.g., ninja 2022-03-31).
        This method maps them to their corresponding semantic versions for
        consistency with other sources.

        Args:
            package_name: The vcpkg package name
            version: The version string from vcpkg

        Returns:
            Normalized semantic version, or original version if no mapping exists
        """
        package_map = VCPKG_VERSION_NORMALIZATION.get(package_name)
        if package_map:
            normalized = package_map.get(version)
            if normalized:
                return normalized
        return version

    def _parse_search_line(self, line: str, package_name: str) -> VersionInfo | None:
        """Parse a line from vcpkg search output.

        Args:
            line: A line from vcpkg search output
            package_name: The vcpkg package name to match

        Returns:
            VersionInfo if the line matches the package, None otherwise
        """
        # Format: package version description
        # Split by whitespace
        parts = line.split()
        if len(parts) < 2:
            return None

        pkg_name = parts[0]
        version_str = parts[1]

        # Check if this is the exact package we're looking for
        if pkg_name != package_name:
            return None

        # Clean up version string (remove port version like #2)
        version_clean = re.sub(r"#\d+$", "", version_str)

        # Normalize date-based versions to semantic versions
        version_normalized = self._normalize_version(package_name, version_clean)

        return VersionInfo(
            version=version_normalized,
            source=self.source_type,
            path=None,  # Not installed yet
            is_installed=False,
            priority=self.priority,
        )

    def _get_remediation_hint(self, error: Exception) -> str | None:
        """Get a remediation hint for common vcpkg errors."""
        error_str = str(error).lower()
        if "vcpkg" in error_str and "not found" in error_str:
            return "Install vcpkg from https://github.com/microsoft/vcpkg"
        return None
