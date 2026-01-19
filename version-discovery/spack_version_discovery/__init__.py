"""Spack Version Discovery - A tool for discovering Spack-managed tool versions."""

__version__ = "0.7.4"

from spack_version_discovery.models import (
    TemplateMetafile,
    ToolRequirement,
    VersionInfo,
    VersionSource,
)
from spack_version_discovery.service import VersionDiscoveryService

__all__ = [
    "ToolRequirement",
    "VersionInfo",
    "VersionSource",
    "TemplateMetafile",
    "VersionDiscoveryService",
]
