"""Hook implementation for mcp-server-python template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook


class McpServerPythonHook(BasePostGenHook):
    """Post-generation hook for mcp-server-python template.

    This is a low-complexity template with:
    - Feature toggles: _use_mamba, _use_direnv, _use_spack
    - Shared scripts: check-remote-ahead.sh, run-in-env.sh, mamba-ensure.sh (conditional)
    - Files to remove based on toggles
    """

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy."""
        scripts = ["check-remote-ahead.sh", "run-in-env.sh"]

        # Add mamba-ensure.sh only when using mamba
        if self._is_feature_enabled("_use_mamba"):
            scripts.append("mamba-ensure.sh")

        return scripts

    def get_files_to_remove(self) -> list[str]:
        """Return list of files to remove based on feature toggles."""
        files_to_remove = []

        if not self._is_feature_enabled("_use_direnv"):
            files_to_remove.append(".envrc")

        if not self._is_feature_enabled("_use_mamba"):
            files_to_remove.append("environment.yml")

        if not self._is_feature_enabled("_use_spack"):
            files_to_remove.append("spack.yaml")

        if not self._is_feature_enabled("_use_brew"):
            files_to_remove.extend(["Brewfile", "scripts/brew-ensure.sh"])

        return files_to_remove

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just test",
        ]
