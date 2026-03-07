"""Hook implementation for simple-python-1 template."""

from __future__ import annotations

import re

from cookiecutter_hooks.base_hook import BasePostGenHook
from cookiecutter_hooks.utils import remove_directory_safe, remove_file_safe


class SimplePython1Hook(BasePostGenHook):
    """Post-generation hook for simple-python-1 template.

    This hook copies shared scripts from the central shared-scripts directory.
    Template-specific scripts (ensure-environment.sh, shellcheck-wrapper.sh,
    test-package.sh) remain in the template and are processed by cookiecutter.

    Source-aware features:
    - _use_brew: Brewfile and brew-ensure.sh
    - _use_spack, _use_mamba: package manager backends
    - packages.toml cleanup: filter backends to only enabled managers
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

    def get_files_to_remove(self) -> list[str]:
        """Return list of files to remove based on feature toggles."""
        files_to_remove = []

        if not self._is_feature_enabled("_use_direnv"):
            files_to_remove.append(".envrc")

        if not self._is_feature_enabled("_use_mamba"):
            files_to_remove.extend(["environment.yml", "scripts/mamba-ensure.sh"])

        if not self._is_feature_enabled("_use_spack"):
            files_to_remove.extend(["spack.yaml", "scripts/spack-ensure.sh"])

        if not self._is_feature_enabled("_use_brew"):
            files_to_remove.extend(["Brewfile", "scripts/brew-ensure.sh"])

        return files_to_remove

    def get_executable_patterns(self) -> list[str]:
        """Return glob patterns for files to make executable."""
        return ["scripts/*.sh", "scripts/backends/*.sh"]

    def get_trailing_newline_files(self) -> list[str]:
        """Return files to normalize trailing newlines."""
        return [
            "justfile",
            "spack.yaml",
            ".pre-commit-config.yaml",
            "pyproject.toml",
            "packages.toml",
        ]

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just test",
        ]

    def post_run(self) -> None:
        """Clean up packages.toml and remove unified scripts if no managers enabled."""
        use_brew = self._is_feature_enabled("_use_brew")
        use_spack = self._is_feature_enabled("_use_spack")
        use_mamba = self._is_feature_enabled("_use_mamba")

        if use_brew or use_spack or use_mamba:
            self._cleanup_packages_toml(use_brew, use_spack, use_mamba)
        else:
            self._remove_unified_package_scripts()

    def _cleanup_packages_toml(
        self, use_brew: bool, use_spack: bool, use_mamba: bool
    ) -> None:
        """Filter packages.toml backends to only enabled managers.

        Reads packages.toml lines, finds backends = [...] arrays, and filters
        them to only include enabled backends. mise is always available.
        """
        packages_toml = self._root / "packages.toml"
        if not packages_toml.exists():
            return

        try:
            content = packages_toml.read_text(encoding="utf-8")
            # Format assumption: backends array is on a single line (controlled by template)
            # Example: backends = ["brew", "spack", "mamba"]
            # Only match single-line arrays (no newlines between brackets)
            pattern = r'backends\s*=\s*\[([^\]\n]*)\]'

            def filter_backends(match: re.Match[str]) -> str:
                raw = match.group(1)
                # Parse quoted strings from the array
                items = re.findall(r'"([^"]*)"', raw)
                enabled = []
                for item in items:
                    if item == "brew" and use_brew:
                        enabled.append(item)
                    elif item == "spack" and use_spack:
                        enabled.append(item)
                    elif item == "mamba" and use_mamba:
                        enabled.append(item)
                    elif item == "mise":
                        # mise is always available
                        enabled.append(item)
                    elif item not in ("brew", "spack", "mamba", "mise"):
                        # Keep unknown backends
                        enabled.append(item)
                quoted = ", ".join(f'"{b}"' for b in enabled)
                return f"backends = [{quoted}]"

            new_content = re.sub(pattern, filter_backends, content)
            if new_content != content:
                packages_toml.write_text(new_content, encoding="utf-8")
                self._logger.log("Filtered packages.toml backends to enabled managers")
        except Exception as e:
            error_msg = f"Failed to clean up packages.toml: {e}"
            self._logger.log(error_msg)
            self._errors.append(error_msg)

    def _remove_unified_package_scripts(self) -> None:
        """Remove unified package management files when no managers are enabled."""
        for filepath, remover in [
            ("packages.toml", remove_file_safe),
            ("scripts/pkg-ensure.sh", remove_file_safe),
        ]:
            success, msg = remover(self._root / filepath)
            self._logger.log(msg)
            if not success:
                self._errors.append(msg)

        # Remove backends directory
        success, msg = remove_directory_safe(self._root / "scripts" / "backends")
        self._logger.log(msg)
        if not success:
            self._errors.append(msg)
