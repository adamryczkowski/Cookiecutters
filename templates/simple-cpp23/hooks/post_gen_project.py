#!/usr/bin/env python3
from __future__ import annotations

import subprocess
from pathlib import Path
from shutil import which
import stat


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
    if not (root / ".git").exists():
        code, out = run(["git", "init", "-q"])
        if code == 0:
            lines.append("git init: OK")
        else:
            lines.append(f"git init: FAILED: {out}")

    # Try to update pre-commit hooks automatically.
    # Prefer 'just update-pre-commit' if available in this project, otherwise fallback to plain pre-commit.
    ran_update = False
    if which("just") is not None:
        code_sum, out_sum = run(["just", "--summary"])
        names = set(out_sum.split()) if code_sum == 0 else set()
        if "update-pre-commit" in names:
            code_up, out_up = run(["just", "update-pre-commit"])
            lines.append(f"auto: just update-pre-commit: {'OK' if code_up == 0 else 'FAILED'}")
            if code_up != 0 and out_up:
                lines.append(out_up)
            ran_update = (code_up == 0)
    if not ran_update:
        code_pc, out_pc = run(["pre-commit", "autoupdate"])
        lines.append(f"auto: pre-commit autoupdate fallback: {'OK' if code_pc == 0 else 'FAILED'}")
        if code_pc != 0 and out_pc:
            lines.append(out_pc)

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