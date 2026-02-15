"""Hook implementation for bash template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec


class BashHook(BasePostGenHook):
    """Post-generation hook for bash template.

    This is a low-complexity template with:
    - No feature toggles
    - Single shared script: check-remote-ahead.sh
    - Custom executable patterns for bash project structure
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

    def get_executable_patterns(self) -> list[str]:
        """Return glob patterns for files to make executable.

        Bash projects have executables in multiple locations:
        - bin/*: Main executables (no extension)
        - lib/*.sh, lib/*.bash: Library scripts
        - scripts/*.sh, scripts/*.bash: Utility scripts
        - tests/*.bats, tests/*.sh, tests/*.bash: Test files
        """
        return [
            "bin/*",
            "lib/*.sh",
            "lib/*.bash",
            "scripts/*.sh",
            "scripts/*.bash",
            "tests/*.bats",
            "tests/*.sh",
            "tests/*.bash",
        ]

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just test",
        ]
