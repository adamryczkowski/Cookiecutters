"""Mamba/Conda version source."""

import json
import os
import re
import shutil
from pathlib import Path

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase
from spack_version_discovery.sync_subprocess import run_command


class MambaSource(VersionSourceBase):
    """Discover versions from mamba/conda environments.

    mamba is a fast, drop-in replacement for conda. It manages Python
    environments and packages.

    References:
        - https://mamba.readthedocs.io/en/latest/user_guide/mamba.html
        - https://docs.conda.io/projects/conda/en/latest/commands/list.html
    """

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.MAMBA

    @property
    def priority(self) -> int:
        # High priority - pre-built packages
        return 85

    def is_available(self) -> bool:
        """Check if mamba, micromamba, or conda is installed."""
        return self._find_mamba_or_conda() is not None

    def _find_mamba_or_conda(self) -> str | None:
        """Find the mamba, micromamba, or conda executable."""
        # Check PATH first - prefer micromamba (standalone, fast) over mamba over conda
        for cmd in ("micromamba", "mamba", "conda"):
            cmd_path = shutil.which(cmd)
            if cmd_path:
                return cmd_path

        # Check common install locations
        home = Path.home()
        common_locations = [
            # User-installed micromamba locations
            home / ".local" / "bin" / "micromamba",
            home / ".local" / "share" / "mamba" / "bin" / "micromamba",
            # Traditional conda/mamba distributions
            home / "miniforge3" / "bin" / "mamba",
            home / "miniforge3" / "bin" / "conda",
            home / "mambaforge" / "bin" / "mamba",
            home / "mambaforge" / "bin" / "conda",
            home / "miniconda3" / "bin" / "conda",
            home / "anaconda3" / "bin" / "conda",
        ]

        for location in common_locations:
            if location.exists() and os.access(location, os.X_OK):
                return str(location)

        return None

    def _get_mamba_env(self) -> dict[str, str]:
        """Get environment variables for running mamba/micromamba commands."""
        env = {**os.environ, "LC_ALL": "C"}

        # If MAMBA_ROOT_PREFIX is not set, try common locations
        if not env.get("MAMBA_ROOT_PREFIX"):
            home = Path.home()
            # Check common root prefix locations
            candidates = [
                home / ".local" / "share" / "mamba",  # install-mamba.sh location
                home / "micromamba",  # Default micromamba location
                home / "miniforge3",
                home / "mambaforge",
                home / "miniconda3",
                home / "anaconda3",
            ]
            for candidate in candidates:
                if candidate.exists():
                    env["MAMBA_ROOT_PREFIX"] = str(candidate)
                    break

        return env

    def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions of a tool from mamba/conda environments."""
        cmd_path = self._find_mamba_or_conda()
        if not cmd_path:
            return []

        tool_name = requirement.name
        versions: list[VersionInfo] = []
        seen_versions: set[str] = set()

        # Get list of all environments
        envs = self._get_environments(cmd_path)

        # Check each environment for the tool
        for env_path in envs:
            version_info = self._check_environment_for_tool(cmd_path, env_path, tool_name)
            if version_info and version_info.version not in seen_versions:
                seen_versions.add(version_info.version)
                versions.append(version_info)

        return versions

    def _get_environments(self, cmd_path: str) -> list[str]:
        """Get list of all conda/mamba environments."""
        try:
            result = run_command(
                cmd_path,
                "env",
                "list",
                "--json",
                timeout=10.0,
                env=self._get_mamba_env(),
            )

            if result.returncode != 0:
                return []

            data = json.loads(result.stdout)
            return data.get("envs", [])

        except (OSError, json.JSONDecodeError, ValueError):
            return []

    def _check_environment_for_tool(
        self, cmd_path: str, env_path: str, tool_name: str
    ) -> VersionInfo | None:
        """Check if a tool is installed in a conda environment."""
        # Map tool names to conda package names
        package_name = self._get_package_name(tool_name)
        if not package_name:
            return None

        try:
            result = run_command(
                cmd_path,
                "list",
                "--prefix",
                env_path,
                "--json",
                package_name,
                timeout=10.0,
                env=self._get_mamba_env(),
            )

            if result.returncode != 0:
                return None

            data = json.loads(result.stdout)
            if not data:
                return None

            # Find the package in the list
            for pkg in data:
                if pkg.get("name") == package_name:
                    version_str = pkg.get("version")
                    if not version_str:
                        continue

                    # Construct path to the executable
                    tool_path = self._find_executable_in_env(env_path, tool_name)

                    return VersionInfo(
                        version=version_str,
                        source=self.source_type,
                        path=tool_path,
                        is_installed=True,
                        priority=self.priority,
                    )

        except (OSError, json.JSONDecodeError, ValueError):
            pass

        return None

    def _get_package_name(self, tool_name: str) -> str | None:
        """Map tool name to conda package name."""
        # Map common tool names to conda package names
        name_map = {
            "python": "python",
            "python3": "python",
            "cmake": "cmake",
            "gcc": "gcc",
            "g++": "gxx",
            "clang": "clang",
            "clang++": "clangxx",
            "ninja": "ninja",
            "make": "make",
            "git": "git",
            "node": "nodejs",
            "nodejs": "nodejs",
            "npm": "nodejs",
            "ruby": "ruby",
            "go": "go",
            "golang": "go",
            "rust": "rust",
            "cargo": "rust",
            "protoc": "protobuf",
            "protobuf": "protobuf",
        }
        return name_map.get(tool_name)

    def _find_executable_in_env(self, env_path: str, tool_name: str) -> Path | None:
        """Find the executable for a tool in a conda environment."""
        env_dir = Path(env_path)
        bin_dir = env_dir / "bin"

        if not bin_dir.exists():
            return None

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
        elif tool_name == "g++":
            # Find versioned g++ executables
            exe_names = self._find_versioned_executables(bin_dir, "g++")
        elif tool_name == "gcc":
            exe_names = self._find_versioned_executables(bin_dir, "gcc")

        for exe_name in exe_names:
            exe_path = bin_dir / exe_name
            if exe_path.exists() and os.access(exe_path, os.X_OK):
                return exe_path

        return None

    def _find_versioned_executables(self, bin_dir: Path, base_name: str) -> list[str]:
        """Find versioned executables in a directory."""
        exe_names = [base_name]
        try:
            for entry in bin_dir.iterdir():
                if entry.name.startswith(base_name):
                    suffix = entry.name[len(base_name) :]
                    # Match patterns like -13, -14 for gcc-13, gcc-14
                    if suffix and re.match(r"^-\d+$", suffix):
                        exe_names.append(entry.name)
        except OSError:
            pass
        return exe_names

    def _get_remediation_hint(self, error: Exception) -> str | None:
        """Get remediation hint for mamba/conda errors."""
        error_str = str(error).lower()
        if "not found" in error_str or "no such" in error_str:
            return "Install mamba: https://mamba.readthedocs.io/en/latest/installation.html"
        return None


class MambaRemoteSource(VersionSourceBase):
    """Discover versions available for download from mamba/conda channels.

    Uses `mamba search <package> --json` or `conda search <package> --json`
    to list versions available for installation.

    References:
        - https://docs.conda.io/projects/conda/en/stable/commands/search.html
        - https://mamba.readthedocs.io/en/latest/user_guide/mamba.html
    """

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.MAMBA_REMOTE

    @property
    def priority(self) -> int:
        # Lower priority than installed - requires download
        return 75

    def is_available(self) -> bool:
        """Check if mamba, micromamba, or conda is installed."""
        return self._find_mamba_or_conda() is not None

    def _find_mamba_or_conda(self) -> str | None:
        """Find the mamba, micromamba, or conda executable."""
        # Check PATH first - prefer micromamba (standalone, fast) over mamba over conda
        for cmd in ("micromamba", "mamba", "conda"):
            cmd_path = shutil.which(cmd)
            if cmd_path:
                return cmd_path

        # Check common install locations
        home = Path.home()
        common_locations = [
            # User-installed micromamba locations
            home / ".local" / "bin" / "micromamba",
            home / ".local" / "share" / "mamba" / "bin" / "micromamba",
            # Traditional conda/mamba distributions
            home / "miniforge3" / "bin" / "mamba",
            home / "miniforge3" / "bin" / "conda",
            home / "mambaforge" / "bin" / "mamba",
            home / "mambaforge" / "bin" / "conda",
            home / "miniconda3" / "bin" / "conda",
            home / "anaconda3" / "bin" / "conda",
        ]

        for location in common_locations:
            if location.exists() and os.access(location, os.X_OK):
                return str(location)

        return None

    def _get_mamba_env(self) -> dict[str, str]:
        """Get environment variables for running mamba/micromamba commands."""
        env = {**os.environ, "LC_ALL": "C"}

        # If MAMBA_ROOT_PREFIX is not set, try common locations
        if not env.get("MAMBA_ROOT_PREFIX"):
            home = Path.home()
            # Check common root prefix locations
            candidates = [
                home / ".local" / "share" / "mamba",  # install-mamba.sh location
                home / "micromamba",  # Default micromamba location
                home / "miniforge3",
                home / "mambaforge",
                home / "miniconda3",
                home / "anaconda3",
            ]
            for candidate in candidates:
                if candidate.exists():
                    env["MAMBA_ROOT_PREFIX"] = str(candidate)
                    break

        return env

    def _get_package_name(self, tool_name: str) -> str | None:
        """Map tool name to conda package name."""
        # Map common tool names to conda package names
        name_map = {
            "python": "python",
            "python3": "python",
            "cmake": "cmake",
            "gcc": "gcc",
            "g++": "gxx",
            "clang": "clang",
            "clang++": "clangxx",
            "ninja": "ninja",
            "make": "make",
            "git": "git",
            "node": "nodejs",
            "nodejs": "nodejs",
            "npm": "nodejs",
            "ruby": "ruby",
            "go": "go",
            "golang": "go",
            "rust": "rust",
            "cargo": "rust",
            "protoc": "protobuf",
            "protobuf": "protobuf",
        }
        return name_map.get(tool_name)

    def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions available for download from mamba/conda channels."""
        cmd_path = self._find_mamba_or_conda()
        if not cmd_path:
            return []

        tool_name = requirement.name
        package_name = self._get_package_name(tool_name)
        if not package_name:
            return []

        versions: list[VersionInfo] = []
        seen_versions: set[str] = set()

        try:
            # Run mamba/conda search <package> --json
            result = run_command(
                cmd_path,
                "search",
                package_name,
                "--json",
                timeout=60.0,  # Remote queries can take a while
                env=self._get_mamba_env(),
            )

            if result.returncode != 0:
                return []

            # Parse JSON output
            # micromamba format: {"query": {...}, "result": {"pkgs": [...]}}
            # conda/mamba format: {"<package_name>": [{"version": "3.12.0", ...}, ...]}
            data = json.loads(result.stdout)

            # Handle micromamba format
            if "result" in data and "pkgs" in data.get("result", {}):
                entries = data["result"]["pkgs"]
            # Handle conda/mamba format
            elif package_name in data:
                entries = data[package_name]
            else:
                return []

            for entry in entries:
                version_str = entry.get("version")
                if not version_str:
                    continue

                # Deduplicate versions (same version may appear multiple times
                # for different builds/platforms)
                if version_str in seen_versions:
                    continue
                seen_versions.add(version_str)

                versions.append(
                    VersionInfo(
                        version=version_str,
                        source=self.source_type,
                        path=None,  # Not installed yet
                        is_installed=False,
                        priority=self.priority,
                    )
                )

        except (OSError, json.JSONDecodeError, ValueError):
            pass

        return versions

    def _get_remediation_hint(self, error: Exception) -> str | None:
        """Get remediation hint for mamba/conda errors."""
        error_str = str(error).lower()
        if "not found" in error_str or "no such" in error_str:
            return "Install mamba: https://mamba.readthedocs.io/en/latest/installation.html"
        return None
