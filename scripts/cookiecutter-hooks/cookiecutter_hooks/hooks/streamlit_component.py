"""Hook implementation for streamlit-component template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec
from cookiecutter_hooks.utils import format_justfile


class StreamlitComponentHook(BasePostGenHook):
    """Post-generation hook for streamlit-component template.

    This is a high-complexity template with:
    - Feature toggles:
      - _use_mamba (boolean)
      - _use_mise (boolean)
      - _use_spack (boolean)
      - _use_direnv (boolean)
      - include_visual_tests (boolean)
      - include_animation_tests (boolean)
    - Shared scripts: check-remote-ahead.sh, run-in-env.sh, mamba-ensure.sh (conditional)
    - Files to remove based on toggles:
      - .envrc (when _use_direnv=n)
      - environment.yml (when _use_mamba=n)
      - mise.toml (when _use_mise=n)
      - spack.yaml (when _use_spack=n)
    - Directories to remove:
      - visual_tests/ (when include_visual_tests=n)
      - animation_tests/ (when include_animation_tests=n)
    - Custom post_run(): call format_justfile()
    - Custom get_trailing_newline_files() for template-specific file list
    """

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy."""
        scripts = ["check-remote-ahead.sh", "run-in-env.sh"]
        if self._is_feature_enabled("_use_mamba"):
            scripts.append("mamba-ensure.sh")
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
        files = []

        if not self._is_feature_enabled("_use_direnv"):
            files.append(".envrc")

        if not self._is_feature_enabled("_use_mamba"):
            files.append("environment.yml")

        if not self._is_feature_enabled("_use_mise"):
            files.append("mise.toml")

        if not self._is_feature_enabled("_use_spack"):
            files.append("spack.yaml")

        return files

    def get_directories_to_remove(self) -> list[str]:
        """Return list of directories to remove based on feature toggles."""
        directories = []

        if not self._is_feature_enabled("include_visual_tests"):
            directories.append("visual_tests")

        if not self._is_feature_enabled("include_animation_tests"):
            directories.append("animation_tests")

        return directories

    def get_trailing_newline_files(self) -> list[str]:
        """Return files to normalize trailing newlines.

        Custom list for streamlit-component template.
        """
        return [
            "justfile",
            "spack.yaml",
            ".pre-commit-config.yaml",
            "pyproject.toml",
            "mise.toml",
            "environment.yml",
            ".project-config",
        ]

    def post_run(self) -> None:
        """Format justfile after all other operations."""
        success, message = format_justfile(self._root)
        self._logger.log(f"format justfile: {'OK' if success else 'FAILED'}")
        if not success:
            self._logger.log(f"  {message}")

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just dev",
            "just test",
        ]
