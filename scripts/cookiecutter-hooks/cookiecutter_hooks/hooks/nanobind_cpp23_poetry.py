"""Hook implementation for nanobind-cpp23-poetry template."""

from __future__ import annotations

import shutil

from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec
from cookiecutter_hooks.utils import run_command_safe


class NanobindCpp23PoetryHook(BasePostGenHook):
    """Post-generation hook for nanobind-cpp23-poetry template.

    This is a medium-complexity template with:
    - Feature toggle: _use_direnv
    - Shared scripts: check-remote-ahead.sh, run-in-env.sh
    - Files to remove when _use_direnv=n: .envrc
    - Custom post_run(): run poetry install and pre-commit install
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
        files = []

        # Remove .envrc if direnv is not enabled
        if not self._is_feature_enabled("_use_direnv"):
            files.append(".envrc")

        return files

    def get_trailing_newline_files(self) -> list[str]:
        """Return files to normalize trailing newlines."""
        return [
            "justfile",
            "spack.yaml",
            ".pre-commit-config.yaml",
            "pyproject.toml",
            "CMakeLists.txt",
            "conanfile.txt",
        ]

    def post_run(self) -> None:
        """Run poetry install and pre-commit install after generation."""
        # Disable keyring to prevent hangs when D-Bus/SecretService is unavailable
        # See: https://github.com/python-poetry/poetry/issues/9416
        import os

        env = os.environ.copy()
        env["PYTHON_KEYRING_BACKEND"] = "keyring.backends.null.Keyring"

        # Run poetry install if poetry is available
        if shutil.which("poetry") is not None:
            exit_code, output = run_command_safe(["poetry", "install"], cwd=self._root)
            status = "OK" if exit_code == 0 else "FAILED"
            self._logger.log(f"poetry install: {status}")
            if output:
                self._logger.log(output)
        else:
            self._logger.log("poetry not found; skipped 'poetry install'")

        # Run pre-commit install if pre-commit is available
        if shutil.which("pre-commit") is not None:
            exit_code, output = run_command_safe(["pre-commit", "install"], cwd=self._root)
            status = "OK" if exit_code == 0 else "FAILED"
            self._logger.log(f"pre-commit install: {status}")
            if output:
                self._logger.log(output)
        else:
            self._logger.log("pre-commit not found; skipped 'pre-commit install'")

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just build",
            "just test",
        ]
