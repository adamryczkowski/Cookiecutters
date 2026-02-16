"""Hook implementation for simple-cpp23 template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook


class SimpleCpp23Hook(BasePostGenHook):
    """Post-generation hook for simple-cpp23 template.

    This is a low-complexity template with:
    - No feature toggles
    - Single shared script: check-remote-ahead.sh
    - No shared configs, templates, or justfile modules
    """

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy."""
        return ["check-remote-ahead.sh"]

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just build",
            "just test",
        ]
