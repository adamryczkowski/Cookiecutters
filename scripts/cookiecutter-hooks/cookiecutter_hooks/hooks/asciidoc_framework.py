"""Hook implementation for asciidoc-framework template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec


class AsciidocFrameworkHook(BasePostGenHook):
    """Post-generation hook for asciidoc-framework template.

    This is a medium-complexity template with:
    - Feature toggles: enable_math, enable_python_plots
    - Shared scripts: check-remote-ahead.sh
    - Files to remove when enable_math=n: scripts/setup-math-fonts.sh
    - Files to remove when enable_python_plots=n: pixi.toml, dodo.py, scripts/pixi-ensure.sh
    - Directories to remove when enable_python_plots=n: plots
    - Directories to create when enable_python_plots=y: docs/images/plots (with .gitkeep)
    """

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy."""
        return ["check-remote-ahead.sh"]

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

        # Remove math-related files if math is not enabled
        if not self._is_feature_enabled("enable_math"):
            files.append("scripts/setup-math-fonts.sh")

        # Remove Python plots files if plots are not enabled
        if not self._is_feature_enabled("enable_python_plots"):
            files.extend(
                [
                    "pixi.toml",
                    "dodo.py",
                    "scripts/pixi-ensure.sh",
                ]
            )

        return files

    def get_directories_to_remove(self) -> list[str]:
        """Return list of directories to remove based on feature toggles."""
        dirs = []

        # Remove plots directory if plots are not enabled
        if not self._is_feature_enabled("enable_python_plots"):
            dirs.append("plots")

        return dirs

    def get_directories_to_create(self) -> list[tuple[str, bool]]:
        """Return list of directories to create with optional .gitkeep files."""
        dirs = []

        # Create plots output directory if plots are enabled
        if self._is_feature_enabled("enable_python_plots"):
            dirs.append(("docs/images/plots", True))

        return dirs

    def get_trailing_newline_files(self) -> list[str]:
        """Return files to normalize trailing newlines."""
        return ["justfile", "spack.yaml", ".pre-commit-config.yaml", "Gemfile"]

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        steps = [
            "just setup",
        ]

        if self._is_feature_enabled("enable_python_plots"):
            steps.append("just plots")

        steps.extend(
            [
                "just build-pdf",
                "just build-html",
            ]
        )

        return steps
