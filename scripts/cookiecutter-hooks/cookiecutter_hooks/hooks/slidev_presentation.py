"""Hook implementation for slidev-presentation template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec
from cookiecutter_hooks.utils import remove_shell_hooks_from_precommit


class SlidevPresentationHook(BasePostGenHook):
    """Post-generation hook for slidev-presentation template.

    This is a medium-complexity template with:
    - Feature toggle: _use_spack (boolean)
    - Shared scripts: check-remote-ahead.sh (conditional on _use_spack)
    - Files to remove: mise.toml (when _use_spack=y) OR spack.yaml (when _use_spack=n)
    - Custom post_run(): call remove_shell_hooks_from_precommit() when _use_spack=n
    """

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy."""
        # Only copy check-remote-ahead.sh when using Spack
        if self._is_feature_enabled("_use_spack"):
            return ["check-remote-ahead.sh"]
        return []

    def get_shared_configs(self) -> list[str]:
        """Return list of shared configs to copy."""
        return []

    def get_shared_templates(self) -> list[TemplateSpec]:
        """Return list of shared templates to render."""
        return []

    def get_justfile_modules(self) -> list[str]:
        """Return list of justfile modules to copy."""
        return []

    def get_files_to_remove(self) -> list[str]:
        """Return list of files to remove based on feature toggles."""
        if self._is_feature_enabled("_use_spack"):
            # Using Spack - remove mise.toml
            return ["mise.toml"]
        else:
            # Using mise - remove Spack files
            return [
                "spack.yaml",
                "scripts/spack-ensure.sh",
            ]

    def get_directories_to_remove(self) -> list[str]:
        """Return list of directories to remove based on feature toggles."""
        # When not using Spack, scripts directory may become empty
        # The base class will only remove if empty
        if not self._is_feature_enabled("_use_spack"):
            return ["scripts"]
        return []

    def get_trailing_newline_files(self) -> list[str]:
        """Return files to normalize trailing newlines."""
        return ["justfile", ".pre-commit-config.yaml", "package.json"]

    def post_run(self) -> None:
        """Remove shell hooks from pre-commit config when not using Spack."""
        if not self._is_feature_enabled("_use_spack"):
            # When not using Spack, there are no shell scripts,
            # so remove shfmt and shellcheck hooks from pre-commit config
            removed = remove_shell_hooks_from_precommit(self._root)
            if removed:
                self._logger.log(
                    f"Removed shell hooks from pre-commit config: {', '.join(removed)}"
                )

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just dev",
            "just build",
        ]
