"""Hook implementation for simple-rust template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec


class SimpleRustHook(BasePostGenHook):
    """Post-generation hook for simple-rust template.

    This is a low-complexity template with:
    - Feature toggle: _use_spack
    - Shared scripts: check-remote-ahead.sh, rust-ensure.sh (conditional on _use_spack)
    - Files to remove when _use_spack=n: spack.yaml, mise.toml
    """

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy."""
        scripts = ["check-remote-ahead.sh"]

        # Add rust-ensure.sh only when using Spack for toolchain management
        if self._is_feature_enabled("_use_spack"):
            scripts.append("rust-ensure.sh")

        return scripts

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
        if not self._is_feature_enabled("_use_spack"):
            return ["spack.yaml", "mise.toml"]
        return []

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just build",
            "just test",
        ]
