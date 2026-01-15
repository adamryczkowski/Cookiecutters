"""Spack Version Discovery - A tool for discovering Spack-managed tool versions."""

__version__ = "0.5.0"

from spack_version_discovery.models import (
    ToolRequirement,
    VersionInfo,
    VersionSource,
    TemplateMetafile,
)
from spack_version_discovery.service import VersionDiscoveryService

__all__ = [
    "ToolRequirement",
    "VersionInfo",
    "VersionSource",
    "TemplateMetafile",
    "VersionDiscoveryService",
]
