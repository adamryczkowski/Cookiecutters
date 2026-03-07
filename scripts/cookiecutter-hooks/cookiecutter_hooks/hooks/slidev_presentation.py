"""Hook implementation for slidev-presentation template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook


class SlidevPresentationHook(BasePostGenHook):
    """Post-generation hook for slidev-presentation template.

    This is a medium-complexity template with:
    - Feature toggle: _use_spack (boolean)
    - Shared scripts: check-remote-ahead.sh (always copied)
    - Files to remove: mise.toml (when _use_spack=y) OR spack.yaml (when _use_spack=n)
    """

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy."""
        return ["check-remote-ahead.sh"]

    def get_files_to_remove(self) -> list[str]:
        """Return list of files to remove based on feature toggles."""
        if self._is_feature_enabled("_use_spack"):
            # Using Spack - remove mise.toml
            return ["mise.toml"]
        else:
            # Using mise - remove Spack files
            return list(self.SPACK_FILES)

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

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just dev",
            "just build",
        ]
