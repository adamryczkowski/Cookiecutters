"""Hook implementation for simple-python-1 template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec


class SimplePython1Hook(BasePostGenHook):
    """Post-generation hook for simple-python-1 template.

    This hook copies shared scripts from the central shared-scripts directory.
    Template-specific scripts (ensure-environment.sh, shellcheck-wrapper.sh,
    test-package.sh) remain in the template and are processed by cookiecutter.
    """

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy.

        These scripts are identical across templates and are sourced from
        scripts/shared-scripts/ in the Cookiecutters repository.
        """
        scripts = ["check-remote-ahead.sh", "run-in-env.sh"]

        # Add mamba-ensure.sh only when using mamba
        if self._is_feature_enabled("_use_mamba"):
            scripts.append("mamba-ensure.sh")

        return scripts

    def get_shared_configs(self) -> list[str]:
        """Return list of shared configs to copy.

        simple-python-1 doesn't need any shared configs - poetry.toml
        is already in the template.
        """
        return []

    def get_shared_templates(self) -> list[TemplateSpec]:
        """Return list of shared templates to render.

        simple-python-1 uses cookiecutter's native Jinja2 templating for
        ensure-environment.sh, so no shared templates need to be rendered.
        """
        return []

    def get_justfile_modules(self) -> list[str]:
        """Return list of justfile modules to copy.

        simple-python-1 has its own justfile in the template, so no
        modules need to be copied.
        """
        return []

    def get_files_to_remove(self) -> list[str]:
        """Return list of files to remove based on feature toggles."""
        files_to_remove = []

        if not self._is_feature_enabled("_use_direnv"):
            files_to_remove.append(".envrc")

        if not self._is_feature_enabled("_use_mamba"):
            files_to_remove.extend(["environment.yml", "scripts/mamba-ensure.sh"])

        if not self._is_feature_enabled("_use_spack"):
            files_to_remove.extend(["spack.yaml", "scripts/spack-ensure.sh"])

        return files_to_remove

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just test",
        ]
