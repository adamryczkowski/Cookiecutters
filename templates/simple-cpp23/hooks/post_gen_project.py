#!/usr/bin/env python3
from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path


def is_monorepo_context() -> bool:
    """Check if running in monorepo-builder context.

    When MONOREPO_BUILDER=1 is set, the template is being generated
    as a subproject within a monorepo. In this case, git init should
    be skipped because the monorepo has its own git repository.
    """
    return os.environ.get("MONOREPO_BUILDER") == "1"


# Cookiecutter context variables
# Note: USE_SPACK is now a runtime setting in .project-config, not a cookiecutter variable
# The .project-config file is created by the root justfile after template generation
# Version variables are private (underscore prefix) to avoid cookiecutter prompts
GCC_VERSION = "{{ cookiecutter._gcc_version }}"
LLVM_VERSION = "{{ cookiecutter._llvm_version }}"


def run(cmd: list[str]) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, check=False, capture_output=True, text=True)
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        return p.returncode, "\n".join(x for x in [out, err] if x)
    except Exception as e:  # noqa: BLE001
        return 1, str(e)


def main() -> None:
    root = Path.cwd()
    log = root / ".cookiecutter_postgen.log"
    lines: list[str] = []
    lines.append(f"post-gen at: {root}")
    lines.append(f"compilers: GCC@{GCC_VERSION}, LLVM@{LLVM_VERSION}")

    # Initialize a git repository if none exists
    # Skip git init in monorepo context - the monorepo has its own git repository
    if is_monorepo_context():
        lines.append("git init: SKIPPED (monorepo context)")
    elif not (root / ".git").exists():
        code, out = run(["git", "init", "-q"])
        if code == 0:
            lines.append("git init: OK")
        else:
            lines.append(f"git init: FAILED: {out}")

    # Note: pre-commit autoupdate is NOT run automatically here because it's slow
    # (requires network access to check GitHub for latest versions).
    # The root justfile will prompt the user to run 'just update-pre-commit' after generation.

    # Ensure shell scripts are executable (shebang checkers expect +x)
    scripts_dir = root / "scripts"
    if scripts_dir.exists():
        for p in sorted(scripts_dir.glob("*.sh")):
            try:
                p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                lines.append(f"chmod +x {p.relative_to(root)}: OK")
            except Exception as e:  # noqa: BLE001
                lines.append(f"chmod +x {p.relative_to(root)}: FAILED: {e}")

    # Short reminder
    lines.append("Next steps:")
    lines.append("  1) just setup      # provision Spack, compilers, and pre-commit hooks")
    lines.append("  2) just build      # configure and build")
    lines.append("  3) just test       # run test matrix")
    lines.append("  4) just validate   # run pre-commit hooks on all files")

    try:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass


if __name__ == "__main__":
    main()