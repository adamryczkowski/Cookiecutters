"""Homebrew (brew) version source.

Homebrew is a package manager for macOS and Linux that can manage
Python, Node.js, Ruby, and many other tools.

References:
    - https://docs.brew.sh/Manpage
    - https://docs.brew.sh/Querying-Brew
"""

import json
import os
import re
import shutil
from pathlib import Path

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase
from spack_version_discovery.sync_subprocess import run_command

# Shared formula mapping used by both BrewSource and BrewRemoteSource.
# Covers ALL tools across ALL templates (simple-python-1, simple-cpp23,
# asciidoc-framework, slidev-presentation, streamlit-component, etc.).
BREW_FORMULA_MAP: dict[str, str] = {
    # Python
    "python3": "python@3",
    "python": "python@3",
    # Node.js
    "node": "node",
    "nodejs": "node",
    # Go
    "go": "go",
    "golang": "go",
    # Ruby
    "ruby": "ruby",
    # Build tools
    "cmake": "cmake",
    "ninja": "ninja",
    # Compilers
    "gcc": "gcc",
    "llvm": "llvm",
    # Java
    "java": "openjdk",
    "openjdk": "openjdk",
    "jdk": "openjdk",
    # Protobuf
    "protobuf": "protobuf",
    "protoc": "protobuf",
    # Documentation / asciidoc-framework tools
    "graphviz": "graphviz",
    "plantuml": "plantuml",
    "texlive": "texlive",
    "pdf2svg": "pdf2svg",
    # Rust
    "rust": "rust",
    "rustc": "rust",
    # Parser generators
    "bison": "bison",
    "flex": "flex",
    # C/C++ libraries (math build deps for asciidoctor-mathematical)
    "libffi": "libffi",
    "libxml2": "libxml2",
    "gdk-pixbuf": "gdk-pixbuf",
    "cairo": "cairo",
    "pango": "pango",
    "fontconfig": "fontconfig",
    "libjpeg-turbo": "jpeg-turbo",
}

# Shared executable-name mapping: tool_name -> list of possible binary names
BREW_EXECUTABLE_MAP: dict[str, list[str]] = {
    "python3": ["python3", "python"],
    "python": ["python3", "python"],
    "node": ["node"],
    "nodejs": ["node"],
    "go": ["go"],
    "golang": ["go"],
    "java": ["java"],
    "openjdk": ["java"],
    "jdk": ["java"],
    "ruby": ["ruby"],
    "graphviz": ["dot"],
    "plantuml": ["plantuml"],
    "texlive": ["pdflatex", "latex"],
    "pdf2svg": ["pdf2svg"],
    "rust": ["rustc"],
    "rustc": ["rustc"],
    "protobuf": ["protoc"],
    "protoc": ["protoc"],
    "bison": ["bison"],
    "flex": ["flex"],
    # Library packages -- detected via pkg-config or utility binaries
    "libffi": [],  # Library only, no CLI binary
    "libxml2": ["xmllint", "xml2-config"],
    "gdk-pixbuf": ["gdk-pixbuf-query-loaders"],
    "cairo": [],  # Library only
    "pango": ["pango-view", "pango-list"],
    "fontconfig": ["fc-list", "fc-match"],
    "libjpeg-turbo": ["cjpeg", "djpeg", "jpegtran"],
    "cmake": ["cmake"],
    "ninja": ["ninja"],
    "llvm": ["clang++", "clang"],
    "gcc": ["g++", "gcc"],
}


class BrewSource(VersionSourceBase):
    """Discover versions from Homebrew installed packages.

    Homebrew is a package manager for macOS and Linux. This source
    discovers versions of tools already installed via brew.

    References:
        - https://docs.brew.sh/Manpage#list
    """

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.BREW

    @property
    def priority(self) -> int:
        # Medium-high priority - pre-built binaries, already installed
        return 82

    def is_available(self) -> bool:
        """Check if brew is installed."""
        return self._find_brew() is not None

    def _find_brew(self) -> str | None:
        """Find the brew executable."""
        # Check PATH first
        brew_path = shutil.which("brew")
        if brew_path:
            return brew_path

        # Check common install locations
        common_locations = [
            Path("/opt/homebrew/bin/brew"),  # Apple Silicon macOS
            Path("/usr/local/bin/brew"),  # Intel macOS
            Path("/home/linuxbrew/.linuxbrew/bin/brew"),  # Linux
        ]

        for location in common_locations:
            if location.exists() and os.access(location, os.X_OK):
                return str(location)

        return None

    def _normalize_tool_name(self, tool_name: str) -> str:
        """Normalize tool name to brew formula name."""
        return BREW_FORMULA_MAP.get(tool_name, tool_name)

    def _find_executable_in_prefix(self, prefix: Path, tool_name: str) -> Path | None:
        """Find the executable for a tool in a brew prefix."""
        bin_dir = prefix / "bin"
        if not bin_dir.exists():
            return None

        # Use the shared executable map, falling back to the tool name itself
        exe_names = BREW_EXECUTABLE_MAP.get(tool_name, [tool_name])

        for exe_name in exe_names:
            exe_path = bin_dir / exe_name
            if exe_path.exists() and os.access(exe_path, os.X_OK):
                return exe_path

        return None

    def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions of a tool from Homebrew installed packages.

        Uses `brew list --versions` to list installed packages and their versions.
        """
        brew_path = self._find_brew()
        if not brew_path:
            return []

        tool_name = requirement.name
        brew_formula = self._normalize_tool_name(tool_name)
        versions: list[VersionInfo] = []

        try:
            # Run brew list --versions
            result = run_command(
                brew_path,
                "list",
                "--versions",
                timeout=10.0,
                env={**os.environ, "LC_ALL": "C"},
            )

            if result.returncode != 0:
                return []

            # Parse plain text output
            output = result.stdout
            for line in output.splitlines():
                line = line.strip()
                if not line:
                    continue

                parts = line.split()
                if len(parts) < 2:
                    continue

                formula = parts[0]
                line_versions = parts[1:]

                # Match against the normalized tool name
                # For versioned formulae like python@3, match lines starting with python@3
                if formula != brew_formula and not formula.startswith(brew_formula):
                    continue

                for version_str in line_versions:
                    version_str = version_str.strip()
                    if not version_str:
                        continue

                    # Try to find the executable in the Cellar
                    tool_path = None
                    brew_prefix = self._get_brew_prefix(brew_path)
                    if brew_prefix:
                        cellar_path = Path(brew_prefix) / "Cellar" / formula / version_str
                        if cellar_path.exists():
                            tool_path = self._find_executable_in_prefix(cellar_path, tool_name)
                            # For library-only packages (no CLI binary), use the
                            # cellar path itself so callers can derive the prefix
                            if tool_path is None:
                                tool_path = cellar_path

                    # Strip Homebrew revision suffix (e.g., "3.14.3_1" -> "3.14.3").
                    # The suffix is a formula-patch counter, not part of the upstream
                    # version.  We keep version_str intact for Cellar path lookups
                    # above but expose only the upstream version to callers.
                    display_version = re.sub(r"_\d+$", "", version_str)

                    versions.append(
                        VersionInfo(
                            version=display_version,
                            source=self.source_type,
                            path=tool_path,
                            is_installed=True,
                            priority=self.priority,
                        )
                    )

        except (OSError, ValueError):
            pass

        return versions

    def _get_brew_prefix(self, brew_path: str) -> str | None:
        """Get the brew prefix directory."""
        # The prefix is typically the parent of the parent of the brew executable
        # e.g., /opt/homebrew/bin/brew -> /opt/homebrew
        brew_exe = Path(brew_path)
        if brew_exe.parent.name == "bin":
            return str(brew_exe.parent.parent)
        return None

    def _get_remediation_hint(self, error: Exception) -> str | None:
        """Get remediation hint for brew errors."""
        error_str = str(error).lower()
        if "not found" in error_str or "no such" in error_str:
            return "Install Homebrew: https://brew.sh"
        return None


class BrewRemoteSource(VersionSourceBase):
    """Discover versions available for download from Homebrew.

    Uses `brew info --json=v2 <formula>` to get the current stable version
    available for installation.

    Note: Homebrew does not easily expose all historical versions. This source
    only returns the current stable version.

    References:
        - https://docs.brew.sh/Manpage#info
    """

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.BREW_REMOTE

    @property
    def priority(self) -> int:
        # Lower priority than installed - requires download
        return 72

    def is_available(self) -> bool:
        """Check if brew is installed."""
        return self._find_brew() is not None

    def _find_brew(self) -> str | None:
        """Find the brew executable."""
        # Check PATH first
        brew_path = shutil.which("brew")
        if brew_path:
            return brew_path

        # Check common install locations
        common_locations = [
            Path("/opt/homebrew/bin/brew"),  # Apple Silicon macOS
            Path("/usr/local/bin/brew"),  # Intel macOS
            Path("/home/linuxbrew/.linuxbrew/bin/brew"),  # Linux
        ]

        for location in common_locations:
            if location.exists() and os.access(location, os.X_OK):
                return str(location)

        return None

    def _normalize_tool_name(self, tool_name: str) -> str:
        """Normalize tool name to brew formula name."""
        return BREW_FORMULA_MAP.get(tool_name, tool_name)

    def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover versions available for download from Homebrew.

        Uses `brew info --json=v2 <formula>` to get version info.
        """
        brew_path = self._find_brew()
        if not brew_path:
            return []

        tool_name = requirement.name
        brew_formula = self._normalize_tool_name(tool_name)
        versions: list[VersionInfo] = []

        try:
            # Run brew info --json=v2 <formula>
            result = run_command(
                brew_path,
                "info",
                "--json=v2",
                brew_formula,
                timeout=30.0,
                env={**os.environ, "LC_ALL": "C"},
            )

            if result.returncode != 0:
                return []

            # Parse JSON output
            # Format: {"formulae": [{"versions": {"stable": "3.12.7"}, ...}]}
            data = json.loads(result.stdout)

            formulae = data.get("formulae", [])
            for formula_info in formulae:
                formula_versions = formula_info.get("versions", {})
                stable_version = formula_versions.get("stable")

                if not stable_version:
                    continue

                # Only include versions that look like standard semantic versions
                if not self._is_standard_version(stable_version):
                    continue

                versions.append(
                    VersionInfo(
                        version=stable_version,
                        source=self.source_type,
                        path=None,  # Not installed yet
                        is_installed=False,
                        priority=self.priority,
                    )
                )

        except (OSError, json.JSONDecodeError, ValueError):
            pass

        return versions

    def _is_standard_version(self, version_str: str) -> bool:
        """Check if a version string looks like a standard version."""
        # Match dotted versions (3.12.0, 3.12, 20.0.0) or date-based versions (20250308)
        return bool(re.match(r"^\d+(\.\d+)*$", version_str))

    def _get_remediation_hint(self, error: Exception) -> str | None:
        """Get remediation hint for brew errors."""
        error_str = str(error).lower()
        if "not found" in error_str or "no such" in error_str:
            return "Install Homebrew: https://brew.sh"
        return None
