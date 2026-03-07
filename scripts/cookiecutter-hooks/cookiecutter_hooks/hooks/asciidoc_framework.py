"""Hook implementation for asciidoc-framework template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook
from cookiecutter_hooks.utils import collapse_blank_lines, strip_marked_blocks


class AsciidocFrameworkHook(BasePostGenHook):
    """Post-generation hook for asciidoc-framework template.

    This is a medium-complexity template with:
    - Feature toggles: _enable_math, _enable_python_plots, _need_spack, _need_mise
    - Shared scripts: check-remote-ahead.sh
    - Files to remove when _enable_math=n: scripts/setup-math-fonts.sh
    - Files to remove when _enable_python_plots=n: pixi.toml, dodo.py, scripts/pixi-ensure.sh
    - Files to remove when _need_spack=n: spack.yaml, scripts/spack-ensure.sh
    - Files to remove when _need_mise=n: mise.toml
    - Directories to remove when _enable_python_plots=n: plots
    - Directories to create when _enable_python_plots=y: docs/images/plots (with .gitkeep)
    - post_run(): strip spack/mise marker blocks, collapse blank lines
    """

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy."""
        return ["check-remote-ahead.sh"]

    def get_files_to_remove(self) -> list[str]:
        """Return list of files to remove based on feature toggles."""
        files = []

        # Remove math-related files if math is not enabled
        if not self._is_feature_enabled("_enable_math"):
            files.append("scripts/setup-math-fonts.sh")

        # Remove Python plots files if plots are not enabled
        if not self._is_feature_enabled("_enable_python_plots"):
            files.extend(
                [
                    "pixi.toml",
                    "dodo.py",
                    "scripts/pixi-ensure.sh",
                ]
            )

        # Remove spack files if spack is not needed
        if not self._is_feature_enabled("_need_spack"):
            files.extend(["spack.yaml", "scripts/spack-ensure.sh"])

        # Remove mise files if mise is not needed
        if not self._is_feature_enabled("_need_mise"):
            files.append("mise.toml")

        return files

    def get_directories_to_remove(self) -> list[str]:
        """Return list of directories to remove based on feature toggles."""
        dirs = []

        # Remove plots directory if plots are not enabled
        if not self._is_feature_enabled("_enable_python_plots"):
            dirs.append("plots")

        return dirs

    def get_directories_to_create(self) -> list[tuple[str, bool]]:
        """Return list of directories to create with optional .gitkeep files."""
        dirs = []

        # Create plots output directory if plots are enabled
        if self._is_feature_enabled("_enable_python_plots"):
            dirs.append(("docs/images/plots", True))

        return dirs

    def get_trailing_newline_files(self) -> list[str]:
        """Return files to normalize trailing newlines."""
        return ["justfile", "spack.yaml", ".pre-commit-config.yaml", "Gemfile", "mise.toml"]

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        steps = [
            "just setup",
        ]

        if self._is_feature_enabled("_enable_python_plots"):
            steps.append("just plots")

        steps.extend(
            [
                "just build-pdf",
                "just build-html",
            ]
        )

        return steps

    def post_run(self) -> None:
        """Remove spack/mise traces and collapse blank lines."""
        if not self._is_feature_enabled("_need_spack"):
            self._remove_spack_traces()
        if not self._is_feature_enabled("_need_mise"):
            self._remove_mise_traces()
        # Collapse blank lines left by marker stripping
        for filename in ["justfile", "scripts/build-pdf.sh", "scripts/build-html.sh"]:
            filepath = self._root / filename
            if collapse_blank_lines(filepath):
                self._logger.log(f"Collapsed blank lines: {filename}")

    def _remove_spack_traces(self) -> None:
        """Strip SPACK marker blocks and remove spack references from justfile."""
        for filename in ["justfile", "scripts/build-pdf.sh", "scripts/build-html.sh"]:
            filepath = self._root / filename
            messages = strip_marked_blocks(filepath, "SPACK")
            for msg in messages:
                self._logger.log(msg)

        # Remove upgrade-spack-dependencies reference from justfile
        justfile = self._root / "justfile"
        if justfile.exists():
            try:
                content = justfile.read_text(encoding="utf-8")
                new_content = content.replace(" upgrade-spack-dependencies", "")
                if new_content != content:
                    justfile.write_text(new_content, encoding="utf-8")
                    self._logger.log("Removed upgrade-spack-dependencies reference from justfile")
            except Exception as e:
                error_msg = f"Failed to edit justfile: {e}"
                self._logger.log(error_msg)
                self._errors.append(error_msg)

    def _remove_mise_traces(self) -> None:
        """Strip MISE marker blocks from files."""
        for filename in ["justfile", "scripts/build-pdf.sh", "scripts/build-html.sh"]:
            filepath = self._root / filename
            messages = strip_marked_blocks(filepath, "MISE")
            for msg in messages:
                self._logger.log(msg)
