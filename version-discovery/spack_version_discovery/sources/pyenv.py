"""Pyenv version source."""

import asyncio
import os
import re
import shutil
from pathlib import Path

from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource
from spack_version_discovery.sources.base import VersionSourceBase


class PyenvSource(VersionSourceBase):
    """Discover Python versions from pyenv.

    pyenv is a Python version manager that lets you easily switch between
    multiple versions of Python.

    References:
        - https://github.com/pyenv/pyenv#usage
        - https://github.com/pyenv/pyenv-installer
    """

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.PYENV

    @property
    def priority(self) -> int:
        # High priority - pre-built Python binaries
        return 85

    async def is_available(self) -> bool:
        """Check if pyenv is installed."""
        return self._find_pyenv() is not None

    def _get_pyenv_root(self) -> Path:
        """Get the PYENV_ROOT directory.

        Returns:
            Path to PYENV_ROOT (defaults to ~/.pyenv)
        """
        pyenv_root = os.environ.get("PYENV_ROOT")
        if pyenv_root:
            return Path(pyenv_root)
        return Path.home() / ".pyenv"

    def _find_pyenv(self) -> str | None:
        """Find the pyenv executable.

        Checks:
        1. System PATH
        2. $PYENV_ROOT/bin/pyenv
        3. ~/.pyenv/bin/pyenv

        Returns:
            Path to pyenv executable, or None if not found
        """
        # Check PATH first
        pyenv_path = shutil.which("pyenv")
        if pyenv_path:
            return pyenv_path

        # Check PYENV_ROOT/bin/pyenv
        pyenv_root = self._get_pyenv_root()
        pyenv_bin = pyenv_root / "bin" / "pyenv"
        if pyenv_bin.exists() and os.access(pyenv_bin, os.X_OK):
            return str(pyenv_bin)

        return None

    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover Python versions from pyenv.

        Only works for Python-related tools (python, python3).
        Uses `pyenv versions` to list installed versions.

        Args:
            requirement: The tool requirement

        Returns:
            List of VersionInfo for all discovered versions
        """
        # pyenv only manages Python
        if requirement.name not in ("python", "python3"):
            return []

        pyenv_path = self._find_pyenv()
        if not pyenv_path:
            return []

        versions: list[VersionInfo] = []

        try:
            # Run pyenv versions --bare to get installed versions
            process = await asyncio.create_subprocess_exec(
                pyenv_path,
                "versions",
                "--bare",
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

            # Parse output - one version per line
            # Example output:
            # 3.10.0
            # 3.11.0
            # 3.12.0
            output = stdout.decode("utf-8", errors="replace")
            pyenv_root = self._get_pyenv_root()

            for line in output.strip().split("\n"):
                version_str = line.strip()
                if not version_str:
                    continue

                # Skip non-CPython versions (e.g., pypy, anaconda, etc.)
                # We only want standard CPython versions like 3.10.0, 3.11.5
                if not re.match(r"^\d+\.\d+\.\d+$", version_str):
                    continue

                # Construct path to the Python executable
                version_dir = pyenv_root / "versions" / version_str
                python_path = version_dir / "bin" / "python"

                if not python_path.exists():
                    python_path = version_dir / "bin" / "python3"

                tool_path = python_path if python_path.exists() else None

                versions.append(
                    VersionInfo(
                        version=version_str,
                        source=self.source_type,
                        path=tool_path,
                        is_installed=True,
                        priority=self.priority,
                    )
                )

        except (asyncio.TimeoutError, OSError, ValueError):
            pass

        return versions


class PyenvRemoteSource(VersionSourceBase):
    """Discover Python versions available for download from pyenv.

    Uses `pyenv install -l` to list versions available for installation.

    References:
        - https://github.com/pyenv/pyenv#usage
    """

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.PYENV_REMOTE

    @property
    def priority(self) -> int:
        # Lower priority than installed - requires download and build
        return 70

    async def is_available(self) -> bool:
        """Check if pyenv is installed."""
        return self._find_pyenv() is not None

    def _get_pyenv_root(self) -> Path:
        """Get the PYENV_ROOT directory.

        Returns:
            Path to PYENV_ROOT (defaults to ~/.pyenv)
        """
        pyenv_root = os.environ.get("PYENV_ROOT")
        if pyenv_root:
            return Path(pyenv_root)
        return Path.home() / ".pyenv"

    def _find_pyenv(self) -> str | None:
        """Find the pyenv executable.

        Checks:
        1. System PATH
        2. $PYENV_ROOT/bin/pyenv
        3. ~/.pyenv/bin/pyenv

        Returns:
            Path to pyenv executable, or None if not found
        """
        # Check PATH first
        pyenv_path = shutil.which("pyenv")
        if pyenv_path:
            return pyenv_path

        # Check PYENV_ROOT/bin/pyenv
        pyenv_root = self._get_pyenv_root()
        pyenv_bin = pyenv_root / "bin" / "pyenv"
        if pyenv_bin.exists() and os.access(pyenv_bin, os.X_OK):
            return str(pyenv_bin)

        return None

    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover Python versions available for download from pyenv.

        Only works for Python-related tools (python, python3).
        Uses `pyenv install -l` to list available versions.

        Args:
            requirement: The tool requirement

        Returns:
            List of VersionInfo for all available versions
        """
        # pyenv only manages Python
        if requirement.name not in ("python", "python3"):
            return []

        pyenv_path = self._find_pyenv()
        if not pyenv_path:
            return []

        versions: list[VersionInfo] = []

        try:
            # Run pyenv install -l to get available versions
            process = await asyncio.create_subprocess_exec(
                pyenv_path,
                "install",
                "-l",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "LC_ALL": "C"},
            )
            stdout, _ = await asyncio.wait_for(
                process.communicate(),
                timeout=30.0,  # Can take a while
            )

            if process.returncode != 0:
                return []

            # Parse output - one version per line
            # Example output:
            # Available versions:
            #   2.1.3
            #   2.2.3
            #   ...
            #   3.12.0
            #   3.13.0
            output = stdout.decode("utf-8", errors="replace")

            for line in output.strip().split("\n"):
                version_str = line.strip()
                if not version_str:
                    continue

                # Skip header line
                if version_str.startswith("Available"):
                    continue

                # Skip non-CPython versions (e.g., pypy, anaconda, etc.)
                # We only want standard CPython versions like 3.10.0, 3.11.5
                if not re.match(r"^\d+\.\d+\.\d+$", version_str):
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

        except (asyncio.TimeoutError, OSError, ValueError):
            pass

        return versions
