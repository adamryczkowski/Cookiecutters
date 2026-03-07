"""Version sources for discovering tool versions."""

from spack_version_discovery.sources.base import VersionSourceBase
from spack_version_discovery.sources.brew import BrewRemoteSource, BrewSource
from spack_version_discovery.sources.mamba import MambaRemoteSource, MambaSource
from spack_version_discovery.sources.mise import MiseRemoteSource, MiseSource
from spack_version_discovery.sources.pyenv import PyenvRemoteSource, PyenvSource
from spack_version_discovery.sources.spack_buildcache import SpackBuildcacheSource
from spack_version_discovery.sources.spack_installed import SpackInstalledSource
from spack_version_discovery.sources.spack_repository import SpackRepositorySource
from spack_version_discovery.sources.system_path import SystemPathSource
from spack_version_discovery.sources.vcpkg import VcpkgRemoteSource, VcpkgSource

__all__ = [
    "VersionSourceBase",
    "SystemPathSource",
    # Mise sources
    "MiseSource",
    "MiseRemoteSource",
    # Pyenv sources
    "PyenvSource",
    "PyenvRemoteSource",
    # Mamba sources
    "MambaSource",
    "MambaRemoteSource",
    # Vcpkg sources
    "VcpkgSource",
    "VcpkgRemoteSource",
    # Brew sources
    "BrewSource",
    "BrewRemoteSource",
    # Spack sources
    "SpackInstalledSource",
    "SpackBuildcacheSource",
    "SpackRepositorySource",
]
