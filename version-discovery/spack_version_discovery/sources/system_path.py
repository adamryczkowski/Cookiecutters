"""System PATH version source."""

import asyncio
import os
import re
from pathlib import Path

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase


# Mapping of tool names to their version extraction commands and patterns
TOOL_VERSION_COMMANDS: dict[str, tuple[list[str], str]] = {
    "python": (["--version"], r"Python\s+(\d+\.\d+\.\d+)"),
    "python3": (["--version"], r"Python\s+(\d+\.\d+\.\d+)"),
    "cmake": (["--version"], r"cmake version\s+(\d+\.\d+\.\d+)"),
    "gcc": (["--version"], r"gcc.*\s+(\d+\.\d+\.\d+)"),
    "g++": (["--version"], r"g\+\+.*\s+(\d+\.\d+\.\d+)"),
    "clang": (["--version"], r"clang version\s+(\d+\.\d+\.\d+)"),
    "clang++": (["--version"], r"clang version\s+(\d+\.\d+\.\d+)"),
    "llvm": (["--version"], r"version\s+(\d+\.\d+\.\d+)"),  # llvm-config --version
    "ninja": (["--version"], r"(\d+\.\d+\.\d+)"),
    "make": (["--version"], r"GNU Make\s+(\d+\.\d+)"),
    "git": (["--version"], r"git version\s+(\d+\.\d+\.\d+)"),
    "node": (["--version"], r"v(\d+\.\d+\.\d+)"),
    "npm": (["--version"], r"(\d+\.\d+\.\d+)"),
    "cargo": (["--version"], r"cargo\s+(\d+\.\d+\.\d+)"),
    "rust": (["--version"], r"rustc\s+(\d+\.\d+\.\d+)"),  # rust uses rustc for version
    "rustc": (["--version"], r"rustc\s+(\d+\.\d+\.\d+)"),
    "go": (["version"], r"go(\d+\.\d+\.\d+)"),
    "ruby": (["--version"], r"ruby\s+(\d+\.\d+\.\d+)"),
    "openjdk": (
        ["-version"],
        r"version\s+[\"']?(\d+(?:\.\d+(?:\.\d+)?)?(?:_\d+)?)[\"']?",
    ),
    "java": (["-version"], r"version\s+[\"']?(\d+(?:\.\d+(?:\.\d+)?)?(?:_\d+)?)[\"']?"),
}

# Tools that have versioned variants with version suffix patterns
# Maps tool name to regex pattern for matching versioned executables
# The pattern should match the suffix after the base tool name
VERSIONED_TOOL_SUFFIX_PATTERNS: dict[str, str] = {
    "gcc": r"-\d+",  # gcc-13, gcc-14, etc.
    "g++": r"-\d+",  # g++-13, g++-14, etc.
    "clang": r"-\d+",  # clang-18, clang-21, etc.
    "clang++": r"-\d+",  # clang++-18, clang++-21, etc.
    "python": r"3\.\d+",  # python3.12, python3.13, etc.
    "python3": r"\.\d+",  # python3.12, python3.13, etc.
}

# Tool aliases - when searching for one tool, also search for these alternatives
TOOL_ALIASES: dict[str, list[str]] = {
    "llvm": ["llvm-config", "clang"],  # LLVM is often accessed via llvm-config or clang
    "rust": ["rustc"],  # Rust toolchain is accessed via rustc
}

# Tools that require additional capability checks beyond just version detection
# Maps tool name to a description of the required capability
TOOL_CAPABILITY_REQUIREMENTS: dict[str, str] = {
    "ruby": "development headers (ruby.h) for native extension compilation",
}


class SystemPathSource(VersionSourceBase):
    """Discover versions from tools available in system PATH."""

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.SYSTEM_PATH

    @property
    def priority(self) -> int:
        # Highest priority - already installed and available
        return 100

    async def is_available(self) -> bool:
        """System PATH is always available."""
        return True

    def _is_venv_path(self, path: str) -> bool:
        """Check if a path is inside a virtual environment.

        Args:
            path: The path to check

        Returns:
            True if the path is inside a venv/virtualenv
        """
        path_obj = Path(path).resolve()
        path_parts = path_obj.parts

        # Check for common venv directory names in the path
        venv_indicators = {".venv", "venv", ".virtualenv", "virtualenv", "env", ".env"}

        for part in path_parts:
            if part in venv_indicators:
                return True

        # Also check if VIRTUAL_ENV environment variable points to a parent of this path
        virtual_env = os.environ.get("VIRTUAL_ENV")
        if virtual_env:
            try:
                venv_path = Path(virtual_env).resolve()
                if path_obj.is_relative_to(venv_path):
                    return True
            except (ValueError, OSError):
                pass

        return False

    def _get_path_without_venv(self) -> str:
        """Get PATH with virtual environment paths removed.

        Returns:
            Modified PATH string without venv directories
        """
        current_path = os.environ.get("PATH", "")
        path_dirs = current_path.split(os.pathsep)

        # Filter out venv paths
        filtered_dirs = [d for d in path_dirs if not self._is_venv_path(d)]

        return os.pathsep.join(filtered_dirs)

    async def _check_ruby_dev_headers(self, ruby_path: str) -> bool:
        """Check if Ruby has development headers available.

        System Ruby (from apt/yum) typically requires a separate ruby-dev package
        for native extension compilation. This method checks if the headers exist.

        Args:
            ruby_path: Path to the Ruby executable

        Returns:
            True if development headers are available, False otherwise
        """
        try:
            # Query Ruby for its header directory
            process = await asyncio.create_subprocess_exec(
                ruby_path,
                "-e",
                "require 'rbconfig'; puts RbConfig::CONFIG['rubyhdrdir']",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "LC_ALL": "C"},
            )
            stdout, _ = await asyncio.wait_for(
                process.communicate(),
                timeout=5.0,
            )

            if process.returncode != 0:
                return False

            header_dir = stdout.decode("utf-8", errors="replace").strip()
            if not header_dir:
                return False

            # Check if ruby.h exists in the header directory
            ruby_h_path = Path(header_dir) / "ruby.h"
            return ruby_h_path.exists()

        except (asyncio.TimeoutError, OSError, ValueError):
            return False

    def _find_versioned_executables(
        self, base_name: str, path_dirs: list[str]
    ) -> list[str]:
        """Find all versioned variants of a tool in PATH directories.

        Scans PATH directories for executables matching patterns like:
        - gcc, gcc-13, gcc-14
        - clang, clang-18, clang-21
        - python3, python3.12, python3.13

        Args:
            base_name: Base tool name (e.g., "gcc", "clang", "python3")
            path_dirs: List of PATH directories to search

        Returns:
            List of full paths to matching executables
        """
        executables = []
        seen_paths = set()

        # Get the suffix pattern for this tool, if any
        suffix_pattern = VERSIONED_TOOL_SUFFIX_PATTERNS.get(base_name)

        for path_dir in path_dirs:
            if not os.path.isdir(path_dir):
                continue

            # First, check for the base tool itself
            base_path = os.path.join(path_dir, base_name)
            if os.path.isfile(base_path) and os.access(base_path, os.X_OK):
                real_path = os.path.realpath(base_path)
                if real_path not in seen_paths:
                    seen_paths.add(real_path)
                    executables.append(base_path)

            # If there's a suffix pattern, scan for versioned variants
            if suffix_pattern:
                try:
                    # List all files in the directory
                    for entry in os.listdir(path_dir):
                        # Check if it matches the pattern: base_name + suffix
                        if entry.startswith(base_name):
                            suffix = entry[len(base_name) :]
                            if suffix and re.match(f"^{suffix_pattern}$", suffix):
                                full_path = os.path.join(path_dir, entry)
                                if os.path.isfile(full_path) and os.access(
                                    full_path, os.X_OK
                                ):
                                    real_path = os.path.realpath(full_path)
                                    if real_path not in seen_paths:
                                        seen_paths.add(real_path)
                                        executables.append(full_path)
                except OSError:
                    # Directory might not be readable
                    continue

        return executables

    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions of a tool from system PATH.

        For Python, excludes virtual environment paths to find the real system Python.
        Dynamically discovers versioned variants by scanning PATH directories.

        Args:
            requirement: The tool requirement

        Returns:
            List of VersionInfo for all discovered versions
        """
        tool_name = requirement.name
        versions = []
        seen_versions = set()  # Track versions to avoid duplicates

        # Determine which PATH to use
        if tool_name in ("python", "python3"):
            # For Python, use PATH without venv to find system Python
            path_str = self._get_path_without_venv()
        else:
            path_str = os.environ.get("PATH", "")

        path_dirs = path_str.split(os.pathsep)

        # Collect all base tool names to search for
        base_names = [tool_name]

        # Add aliases (e.g., for llvm, also search for llvm-config and clang)
        if tool_name in TOOL_ALIASES:
            base_names.extend(TOOL_ALIASES[tool_name])

        # Find all versioned executables for each base name
        all_executables = []
        for base_name in base_names:
            executables = self._find_versioned_executables(base_name, path_dirs)
            all_executables.extend(executables)

        # Get version information for each executable
        for tool_path in all_executables:
            # Use the base tool name for version extraction pattern
            version = await self._get_version(tool_name, tool_path)
            if not version:
                continue

            # Skip if we've already seen this version
            if version in seen_versions:
                continue

            # For Ruby, check if development headers are available
            # System Ruby without ruby-dev cannot compile native extensions
            if tool_name == "ruby":
                has_dev_headers = await self._check_ruby_dev_headers(tool_path)
                if not has_dev_headers:
                    # Skip this Ruby - it lacks development headers
                    continue

            seen_versions.add(version)

            versions.append(
                VersionInfo(
                    version=version,
                    source=self.source_type,
                    path=Path(tool_path),
                    is_installed=True,
                    priority=self.priority,
                )
            )

        return versions

    async def _get_version(self, tool_name: str, tool_path: str) -> str | None:
        """Extract version from a tool.

        Args:
            tool_name: Name of the tool
            tool_path: Path to the tool executable

        Returns:
            Version string or None if extraction failed
        """
        # Get version command and pattern
        if tool_name in TOOL_VERSION_COMMANDS:
            args, pattern = TOOL_VERSION_COMMANDS[tool_name]
        else:
            # Default: try --version with a generic pattern
            args = ["--version"]
            pattern = r"(\d+\.\d+(?:\.\d+)?)"

        try:
            # Run the version command
            process = await asyncio.create_subprocess_exec(
                tool_path,
                *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "LC_ALL": "C"},
            )
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=5.0,
            )

            # Try to extract version from stdout or stderr
            output = stdout.decode("utf-8", errors="replace")
            if not output.strip():
                output = stderr.decode("utf-8", errors="replace")

            match = re.search(pattern, output, re.IGNORECASE)
            if match:
                return match.group(1)

        except (asyncio.TimeoutError, OSError, ValueError):
            pass

        return None
