"""Environment manager abstraction for cookiecutter templates.

This module provides a pluggable system for environment managers (Spack, mise, mamba).
Templates can use these managers to set up development environments.
"""

from cookiecutter_hooks.env_managers.base import EnvManager
from cookiecutter_hooks.env_managers.mamba import MambaManager
from cookiecutter_hooks.env_managers.mise import MiseManager
from cookiecutter_hooks.env_managers.spack import SpackManager

__all__ = [
    "EnvManager",
    "SpackManager",
    "MiseManager",
    "MambaManager",
]
