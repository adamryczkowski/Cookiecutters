"""Environment manager abstraction for cookiecutter templates.

This module provides a pluggable system for environment managers (Spack, mise, mamba).
Templates can use these managers to set up development environments.

The unified module provides a single entry point for activating all enabled
package managers via ensure-environment.sh and run-in-env.sh scripts.

The direnv module provides optional direnv integration for automatic environment
activation when entering project directories.
"""

from cookiecutter_hooks.env_managers.base import EnvManager
from cookiecutter_hooks.env_managers.direnv import (
    generate_envrc_content,
    generate_envrc_file,
    remove_envrc_file,
)
from cookiecutter_hooks.env_managers.mamba import MambaManager
from cookiecutter_hooks.env_managers.mise import MiseManager
from cookiecutter_hooks.env_managers.spack import SpackManager
from cookiecutter_hooks.env_managers.unified import (
    EnvManagerConfig,
    generate_ensure_environment_content,
    generate_ensure_environment_script,
    generate_run_in_env_content,
    generate_run_in_env_script,
    remove_unused_ensure_scripts,
)

__all__ = [
    "EnvManager",
    "SpackManager",
    "MiseManager",
    "MambaManager",
    "EnvManagerConfig",
    "generate_ensure_environment_content",
    "generate_ensure_environment_script",
    "generate_run_in_env_content",
    "generate_run_in_env_script",
    "remove_unused_ensure_scripts",
    "generate_envrc_content",
    "generate_envrc_file",
    "remove_envrc_file",
]
