"""Git-related utilities for cookiecutter post-generation hooks."""

from __future__ import annotations

import stat
from pathlib import Path

from cookiecutter_hooks.core import is_monorepo_context, run


def git_init(root: Path) -> tuple[bool, str]:
    """Initialize a git repository if none exists.

    Skips initialization when running in monorepo context (MONOREPO_BUILDER=1).

    Args:
        root: Root directory of the project.

    Returns:
        Tuple of (success, message).
    """
    if is_monorepo_context():
        return True, "git init: SKIPPED (monorepo context)"

    if (root / ".git").exists():
        return True, "git init: SKIPPED (already exists)"

    code, out = run(["git", "init", "-q"])
    if code == 0:
        return True, "git init: OK"
    return False, f"git init: FAILED: {out}"


def ensure_executable_scripts(
    root: Path,
    patterns: list[str] | None = None,
) -> list[str]:
    """Ensure shell scripts are executable.

    Args:
        root: Root directory of the project.
        patterns: List of glob patterns to match. Defaults to ["scripts/*.sh"].

    Returns:
        List of messages describing modifications made.
    """
    messages: list[str] = []

    if patterns is None:
        patterns = ["scripts/*.sh"]

    for pattern in patterns:
        for p in sorted(root.glob(pattern)):
            try:
                current_mode = p.stat().st_mode
                new_mode = current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
                if current_mode != new_mode:
                    p.chmod(new_mode)
                    messages.append(f"chmod +x {p.relative_to(root)}: OK")
            except Exception as e:  # noqa: BLE001
                messages.append(f"chmod +x {p.relative_to(root)}: FAILED: {e}")

    return messages
