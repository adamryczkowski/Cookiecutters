"""Shared library for cookiecutter post-generation hooks."""

from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec
from cookiecutter_hooks.core import ensure_trailing_newlines, is_monorepo_context, run
from cookiecutter_hooks.env_managers import (
    EnvManager,
    MambaManager,
    MiseManager,
    SpackManager,
)
from cookiecutter_hooks.features import FeatureManager
from cookiecutter_hooks.git import ensure_executable_scripts, git_init
from cookiecutter_hooks.hooks import SimplePython1Hook
from cookiecutter_hooks.justfile_integration import (
    ActivationStrategy,
    JustfileConfig,
    generate_format_recipe,
    generate_install_deps_recipe,
    generate_install_hooks_recipe,
    generate_private_ensure_env_recipe,
    generate_recipe_with_env,
    generate_source_env_fragment,
    generate_test_recipe,
    generate_validate_recipe,
    generate_wrapper_command,
)
from cookiecutter_hooks.justfile_modules import (
    JustfileModuleManager,
    get_modules_for_template,
)
from cookiecutter_hooks.logging import PostGenLogger
from cookiecutter_hooks.modular_script_composer import ModularScriptComposer
from cookiecutter_hooks.precommit import (
    PrecommitConfigManager,
    get_fragments_for_template,
    merge_fragments,
)
from cookiecutter_hooks.shared_templates import (
    RenderResult,
    SharedTemplateManager,
    TemplateInfo,
)
from cookiecutter_hooks.template_context import (
    TemplateContextBuilder,
    Toolchain,
    get_default_templates_dir,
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
    # Justfile integration (Phase 2)
    "ActivationStrategy",
    "JustfileConfig",
    "generate_source_env_fragment",
    "generate_wrapper_command",
    "generate_private_ensure_env_recipe",
    "generate_recipe_with_env",
    "generate_install_deps_recipe",
    "generate_install_hooks_recipe",
    "generate_format_recipe",
    "generate_validate_recipe",
    "generate_test_recipe",
    # Modular script composition
    "ModularScriptComposer",
    # Shared templates (Milestone 7)
    "SharedTemplateManager",
    "TemplateInfo",
    "RenderResult",
    "TemplateContextBuilder",
    "Toolchain",
    "get_default_templates_dir",
    # Base hook (Milestone 8)
    "BasePostGenHook",
    "TemplateSpec",
    # Concrete hooks (Milestone 10+)
    "SimplePython1Hook",
]
