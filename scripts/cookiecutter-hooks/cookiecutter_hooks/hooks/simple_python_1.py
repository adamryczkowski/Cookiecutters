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

        # Add mamba-ensure.sh if mamba is enabled
        use_mamba = self._cookiecutter_context.get("_use_mamba", "n")
        if use_mamba.lower() in ("y", "yes", "true", "1"):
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

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just test",
        ]
