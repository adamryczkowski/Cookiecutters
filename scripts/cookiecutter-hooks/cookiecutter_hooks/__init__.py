"""Shared library for cookiecutter post-generation hooks."""

from cookiecutter_hooks.core import ensure_trailing_newlines, is_monorepo_context, run
from cookiecutter_hooks.env_managers import (
    EnvManager,
    MambaManager,
    MiseManager,
    SpackManager,
)
from cookiecutter_hooks.features import FeatureManager
from cookiecutter_hooks.git import ensure_executable_scripts, git_init
from cookiecutter_hooks.justfile_modules import (
    JustfileModuleManager,
    get_modules_for_template,
)
from cookiecutter_hooks.logging import PostGenLogger
from cookiecutter_hooks.precommit import (
    PrecommitConfigManager,
    get_fragments_for_template,
    merge_fragments,
)

__all__ = [
    "run",
    "is_monorepo_context",
    "ensure_trailing_newlines",
    "git_init",
    "ensure_executable_scripts",
    "PostGenLogger",
    "EnvManager",
    "SpackManager",
    "MiseManager",
    "MambaManager",
    "FeatureManager",
    "JustfileModuleManager",
    "get_modules_for_template",
    "PrecommitConfigManager",
    "get_fragments_for_template",
    "merge_fragments",
]
