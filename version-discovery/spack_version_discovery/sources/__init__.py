"""Version sources for discovering tool versions."""

from spack_version_discovery.sources.base import VersionSourceBase
from spack_version_discovery.sources.system_path import SystemPathSource
from spack_version_discovery.sources.spack_installed import SpackInstalledSource
from spack_version_discovery.sources.spack_buildcache import SpackBuildcacheSource
from spack_version_discovery.sources.spack_repository import SpackRepositorySource

__all__ = [
    "VersionSourceBase",
    "SystemPathSource",
    "SpackInstalledSource",
    "SpackBuildcacheSource",
    "SpackRepositorySource",
]
