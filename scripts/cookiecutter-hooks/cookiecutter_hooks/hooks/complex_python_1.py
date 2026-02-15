"""Hook implementation for complex-python-1 template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec


class ComplexPython1Hook(BasePostGenHook):
    """Post-generation hook for complex-python-1 template.

    This is a high-complexity template with:
    - Feature toggle: _use_direnv (boolean)
    - Shared scripts: check-remote-ahead.sh, run-in-env.sh
    - Files to remove: .envrc (when _use_direnv=n)
    - Symlinks: Create symlinks for subprojects (lib and app directories)
      - {subproject}/.env -> ../.env
      - {subproject}/justfile-common-subproject.just -> ../justfile-common-subproject.just
    """

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy."""
        return ["check-remote-ahead.sh", "run-in-env.sh"]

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
        if not self._is_feature_enabled("_use_direnv"):
            return [".envrc"]
        return []

    def get_symlinks(self) -> list[tuple[str, str]]:
        """Return list of symlinks to create as (source, target) tuples.

        Creates symlinks for each subproject (lib and app) to share:
        - .env file from parent directory
        - justfile-common-subproject.just from parent directory
        """
        lib_name = self._cookiecutter_context.get("project_lib_name", "project_lib")
        app_name = self._cookiecutter_context.get("project_app_name", "project_app")

        symlinks = []
        for subproject in [lib_name, app_name]:
            # {subproject}/.env -> ../.env
            symlinks.append((f"{subproject}/.env", "../.env"))
            # {subproject}/justfile-common-subproject.just -> ../justfile-common-subproject.just
            symlinks.append(
                (
                    f"{subproject}/justfile-common-subproject.just",
                    "../justfile-common-subproject.just",
                )
            )

        return symlinks

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just test",
        ]
