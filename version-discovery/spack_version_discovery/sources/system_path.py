"""System PATH version source."""

import os
import re
import shutil
from pathlib import Path

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase
from spack_version_discovery.sync_subprocess import run_command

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
    # pdflatex (part of TeX Live) - extract TeX Live year
    # Output: "pdfTeX 3.141592653-2.6-1.40.26 (TeX Live 2024)"
    "pdflatex": (["--version"], r"TeX Live\s+(\d{4})"),
    # pdf2svg has no --version flag, detection will fall through gracefully
    # Parser generators
    "bison": (["--version"], r"bison.*\s+(\d+\.\d+(?:\.\d+)?)"),
    "flex": (["--version"], r"flex\s+(\d+\.\d+(?:\.\d+)?)"),
    # Library detection via config tools
    "xml2-config": (["--version"], r"(\d+\.\d+(?:\.\d+)?)"),
    "pkg-config-libffi": (["--modversion", "libffi"], r"(\d+\.\d+(?:\.\d+)?)"),
    "pkg-config-cairo": (["--modversion", "cairo"], r"(\d+\.\d+(?:\.\d+)?)"),
    "pkg-config-pango": (["--modversion", "pango"], r"(\d+\.\d+(?:\.\d+)?)"),
    "pkg-config-gdk-pixbuf": (["--modversion", "gdk-pixbuf-2.0"], r"(\d+\.\d+(?:\.\d+)?)"),
    "pkg-config-fontconfig": (["--modversion", "fontconfig"], r"(\d+\.\d+(?:\.\d+)?)"),
    "pkg-config-libjpeg": (["--modversion", "libjpeg"], r"(\d+\.\d+(?:\.\d+)?)"),
    # Fontconfig and graphviz have CLI utilities
    "fc-list": (["--version"], r"fontconfig version\s+(\d+\.\d+(?:\.\d+)?)"),
    "dot": (["-V"], r"graphviz version\s+(\d+\.\d+(?:\.\d+)?)"),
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
    "texlive": ["pdflatex"],
    "graphviz": ["dot"],
    # Library packages — detected via pkg-config
    "libffi": ["pkg-config-libffi"],
    "libxml2": ["xml2-config"],
    "gdk-pixbuf": ["pkg-config-gdk-pixbuf"],
    "cairo": ["pkg-config-cairo"],
    "pango": ["pkg-config-pango"],
    "fontconfig": ["fc-list", "pkg-config-fontconfig"],
    "libjpeg-turbo": ["pkg-config-libjpeg"],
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

    def is_available(self) -> bool:
        """System PATH is always available."""
        return True

    def _is_venv_path(self, path: str) -> bool:
        """Check if a path is inside a virtual environment."""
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
        """Get PATH with virtual environment paths removed."""
        current_path = os.environ.get("PATH", "")
        path_dirs = current_path.split(os.pathsep)

        # Filter out venv paths
        filtered_dirs = [d for d in path_dirs if not self._is_venv_path(d)]

        return os.pathsep.join(filtered_dirs)

    def _check_ruby_dev_headers(self, ruby_path: str) -> bool:
        """Check if Ruby has development headers available.

        System Ruby (from apt/yum) typically requires a separate ruby-dev package
        for native extension compilation. This method checks if the headers exist.
        """
        try:
            # Query Ruby for its header directory
            result = run_command(
                ruby_path,
                "-e",
                "require 'rbconfig'; puts RbConfig::CONFIG['rubyhdrdir']",
                timeout=5.0,
                env={**os.environ, "LC_ALL": "C"},
            )

            if result.returncode != 0:
                return False

            header_dir = result.stdout.strip()
            if not header_dir:
                return False

            # Check if ruby.h exists in the header directory
            ruby_h_path = Path(header_dir) / "ruby.h"
            return ruby_h_path.exists()

        except (OSError, ValueError):
            return False

    def _find_versioned_executables(self, base_name: str, path_dirs: list[str]) -> list[str]:
        """Find all versioned variants of a tool in PATH directories.

        Scans PATH directories for executables matching patterns like:
        - gcc, gcc-13, gcc-14
        - clang, clang-18, clang-21
        - python3, python3.12, python3.13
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
                                if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                                    real_path = os.path.realpath(full_path)
                                    if real_path not in seen_paths:
                                        seen_paths.add(real_path)
                                        executables.append(full_path)
                except OSError:
                    # Directory might not be readable
                    continue

        return executables

    def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions of a tool from system PATH.

        For Python, excludes virtual environment paths to find the real system Python.
        Dynamically discovers versioned variants by scanning PATH directories.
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

        # Separate real executables from pkg-config pseudo-aliases
        real_names = []
        pkg_config_aliases = []
        for base_name in base_names:
            if base_name.startswith("pkg-config-"):
                pkg_config_aliases.append(base_name)
            else:
                real_names.append(base_name)

        # Find all versioned executables for real tool names
        all_executables: list[tuple[str, str]] = []  # (tool_path, version_key)
        for base_name in real_names:
            executables = self._find_versioned_executables(base_name, path_dirs)
            for exe in executables:
                # Use the alias name as version_key so _get_version picks up
                # the correct command/pattern from TOOL_VERSION_COMMANDS
                all_executables.append((exe, base_name))

        # Handle pkg-config pseudo-aliases: find `pkg-config` binary and
        # use it with the alias-specific args (e.g., --modversion libffi)
        pkg_config_path = None
        if pkg_config_aliases:
            pkg_config_path = shutil.which("pkg-config")
            if pkg_config_path:
                for alias in pkg_config_aliases:
                    all_executables.append((pkg_config_path, alias))

        # Get version information for each executable
        for tool_path, version_key in all_executables:
            version = self._get_version(version_key, tool_path)
            if not version:
                continue

            # Skip if we've already seen this version
            if version in seen_versions:
                continue

            # For Ruby, check if development headers are available
            # System Ruby without ruby-dev cannot compile native extensions
            if tool_name == "ruby":
                has_dev_headers = self._check_ruby_dev_headers(tool_path)
                if not has_dev_headers:
                    # Skip this Ruby - it lacks development headers
                    continue

            seen_versions.add(version)

            # For pkg-config detections, resolve the actual library prefix
            # (e.g., /usr) instead of reporting the pkg-config binary path
            effective_path = Path(tool_path)
            if version_key.startswith("pkg-config-") and pkg_config_path:
                prefix = self._get_pkg_config_prefix(version_key, pkg_config_path)
                if prefix:
                    effective_path = Path(prefix)

            versions.append(
                VersionInfo(
                    version=version,
                    source=self.source_type,
                    path=effective_path,
                    is_installed=True,
                    priority=self.priority,
                )
            )

        return versions

    def _get_pkg_config_prefix(self, alias: str, pkg_config_path: str) -> str | None:
        """Get the installation prefix for a library via pkg-config."""
        # Extract the pkg-config module name from TOOL_VERSION_COMMANDS
        if alias not in TOOL_VERSION_COMMANDS:
            return None
        args, _ = TOOL_VERSION_COMMANDS[alias]
        # args is like ["--modversion", "libffi"] -- the module name is the last arg
        if len(args) < 2:
            return None
        module_name = args[-1]

        try:
            result = run_command(
                pkg_config_path,
                "--variable=prefix",
                module_name,
                timeout=5.0,
                env={**os.environ, "LC_ALL": "C"},
            )
            if result.returncode == 0:
                prefix = result.stdout.strip()
                if prefix and os.path.isdir(prefix):
                    return prefix
        except (OSError, ValueError):
            pass

        return None

    def _get_version(self, tool_name: str, tool_path: str) -> str | None:
        """Extract version from a tool."""
        # Get version command and pattern
        if tool_name in TOOL_VERSION_COMMANDS:
            args, pattern = TOOL_VERSION_COMMANDS[tool_name]
        else:
            # Default: try --version with a generic pattern
            args = ["--version"]
            pattern = r"(\d+\.\d+(?:\.\d+)?)"

        try:
            # Run the version command
            result = run_command(
                tool_path,
                *args,
                timeout=5.0,
                env={**os.environ, "LC_ALL": "C"},
            )

            # Try to extract version from stdout or stderr
            output = result.stdout
            if not output.strip():
                output = result.stderr

            match = re.search(pattern, output, re.IGNORECASE)
            if match:
                return match.group(1)

        except (OSError, ValueError):
            pass

        return None
