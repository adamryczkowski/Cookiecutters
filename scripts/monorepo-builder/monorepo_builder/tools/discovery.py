"""Tool discovery integration with spack-version-discovery.

This module provides a programmatic interface to discover tool versions
available on the system, integrating with the spack-version-discovery
package for version querying.
"""

from __future__ import annotations

import asyncio
import logging
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ToolRequirement:
    """A tool required by a template."""

    name: str
    version_constraint: str | None = None
    description: str = ""


@dataclass(frozen=True)
class ToolVersion:
    """An available version of a tool."""

    version: str
    source: str
    path: str | None = None
    is_installed: bool = False


@dataclass
class ToolDiscovery:
    """Discover tools required by templates and available versions.

    This class integrates with the spack-version-discovery package to
    query available tool versions from multiple sources (system PATH,
    Spack, mise, pyenv, etc.).
    """

    version_discovery_path: Path | None = field(default=None)
    _service: Any = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.version_discovery_path is None:
            # Find version-discovery relative to Cookiecutters root
            module_path = Path(__file__).resolve()
            cookiecutters_root = module_path.parent.parent.parent.parent.parent
            self.version_discovery_path = cookiecutters_root / "version-discovery"

    def _get_service(self) -> Any:
        """Get or create the version discovery service."""
        if self._service is not None:
            return self._service

        if self.version_discovery_path is None or not self.version_discovery_path.exists():
            logger.warning(
                "version-discovery not found at %s",
                self.version_discovery_path,
            )
            return None

        # Add version-discovery to path if needed
        vd_path = str(self.version_discovery_path)
        if vd_path not in sys.path:
            sys.path.insert(0, vd_path)

        try:
            from spack_version_discovery.service import (  # type: ignore[import-not-found]
                VersionDiscoveryService,
            )

            self._service = VersionDiscoveryService()
            return self._service
        except ImportError as e:
            logger.warning("Failed to import spack-version-discovery: %s", e)
            return None

    def get_available_versions(
        self,
        tool_name: str,
        constraint: str | None = None,
        source_filter: str | None = None,
        installed_only: bool = False,
        limit: int = 20,
    ) -> list[ToolVersion]:
        """Get available versions for a tool.

        Args:
            tool_name: Name of the tool (e.g., "python", "gcc", "node-js")
            constraint: Version constraint (e.g., ">=3.12", ">=14")
            source_filter: Filter by source (e.g., "system_path", "spack_installed")
            installed_only: Only return installed versions
            limit: Maximum number of versions to return

        Returns:
            List of available ToolVersion objects, sorted by priority
        """
        service = self._get_service()
        if service is None:
            return []

        try:
            from spack_version_discovery.models import (  # type: ignore[import-not-found]
                ToolRequirement as VDToolRequirement,
            )

            requirement = VDToolRequirement(
                name=tool_name,
                version_constraint=constraint or "",
            )

            versions: list[Any] = asyncio.run(service.discover_versions(requirement))

            # Filter by constraint if provided
            if constraint:
                versions = service.selector.filter_by_constraint(versions, constraint)

            # Filter by source if provided
            if source_filter:
                versions = [v for v in versions if v.source.value == source_filter]

            # Filter to installed only if requested
            if installed_only:
                versions = [v for v in versions if v.is_installed]

            # Sort by priority (higher first) and version (newer first)
            versions = sorted(
                versions,
                key=lambda v: (-v.priority, v.version),
                reverse=False,
            )

            # Apply limit
            if limit > 0:
                versions = versions[:limit]

            # Convert to ToolVersion
            return [
                ToolVersion(
                    version=v.version,
                    source=v.source.value,
                    path=str(v.path) if v.path else None,
                    is_installed=v.is_installed,
                )
                for v in versions
            ]

        except Exception as e:
            logger.warning("Error discovering versions for %s: %s", tool_name, e)
            return []

    def resolve_version(
        self,
        tool_name: str,
        requested_version: str,
        _preferred_source: str | None = None,
    ) -> ToolVersion | None:
        """Resolve a version specification to a concrete version.

        Uses the auto-select algorithm to find the best matching version.

        Args:
            tool_name: Name of the tool
            requested_version: Requested version (e.g., "3.12", ">=14")
            preferred_source: Preferred source for the version

        Returns:
            Resolved ToolVersion, or None if no match found
        """
        service = self._get_service()
        if service is None:
            return None

        try:
            from spack_version_discovery.models import (  # type: ignore[import-not-found]
                ToolRequirement as VDToolRequirement,
            )

            # Build constraint from requested version
            constraint = (
                requested_version
                if requested_version.startswith((">=", "<=", "==", ">", "<", "~="))
                else f">={requested_version}"
            )

            requirement = VDToolRequirement(
                name=tool_name,
                version_constraint=constraint,
            )

            versions: list[Any] = asyncio.run(service.discover_versions(requirement))
            versions = service.selector.filter_by_constraint(versions, constraint)

            if not versions:
                return None

            # Use auto-select algorithm
            selected = service.selector.auto_select(versions, requirement, tool_name)

            if selected is None:
                return None

            return ToolVersion(
                version=selected.version,
                source=selected.source.value,
                path=str(selected.path) if selected.path else None,
                is_installed=selected.is_installed,
            )

        except Exception as e:
            logger.warning("Error resolving version for %s: %s", tool_name, e)
            return None

    def get_template_tools(
        self,
        template_name: str,
        templates_dir: Path,
    ) -> list[ToolRequirement]:
        """Get list of tools required by a template.

        Extracts tool requirements from the template's cookiecutter.json
        and template-meta.toml files.

        Args:
            template_name: Name of the template directory
            templates_dir: Path to the templates directory

        Returns:
            List of ToolRequirement objects for the template
        """
        import json
        import tomllib

        template_path = templates_dir / template_name
        if not template_path.is_dir():
            return []

        requirements: list[ToolRequirement] = []

        # Read cookiecutter.json for version variables
        cookiecutter_json = template_path / "cookiecutter.json"
        if cookiecutter_json.exists():
            try:
                with open(cookiecutter_json) as f:
                    config = json.load(f)

                # Find _*_version variables
                for key, value in config.items():
                    if key.startswith("_") and key.endswith("_version"):
                        tool_name = key[1:-8]  # Remove _ prefix and _version suffix
                        requirements.append(
                            ToolRequirement(
                                name=tool_name,
                                version_constraint=f">={value}" if value else None,
                                description=f"{tool_name.title()} version",
                            )
                        )
            except (json.JSONDecodeError, OSError) as e:
                logger.warning("Error reading cookiecutter.json: %s", e)

        # Read template-meta.toml for additional constraints
        template_meta = template_path / "template-meta.toml"
        if template_meta.exists():
            try:
                with open(template_meta, "rb") as f:
                    meta = tomllib.load(f)

                tools_section = meta.get("tools", {})
                for tool_name, tool_config in tools_section.items():
                    if isinstance(tool_config, dict) and "version_constraint" in tool_config:
                        # Update existing requirement or add new one
                        existing = next(
                            (r for r in requirements if r.name == tool_name),
                            None,
                        )
                        if existing:
                            # Replace with updated constraint
                            requirements = [r for r in requirements if r.name != tool_name]
                            requirements.append(
                                ToolRequirement(
                                    name=tool_name,
                                    version_constraint=tool_config["version_constraint"],
                                    description=existing.description,
                                )
                            )
                        else:
                            requirements.append(
                                ToolRequirement(
                                    name=tool_name,
                                    version_constraint=tool_config["version_constraint"],
                                    description=f"{tool_name.title()} version",
                                )
                            )
            except (tomllib.TOMLDecodeError, OSError) as e:
                logger.warning("Error reading template-meta.toml: %s", e)

        return requirements
