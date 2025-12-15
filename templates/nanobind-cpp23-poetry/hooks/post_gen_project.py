#!/usr/bin/env python3
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
import stat


def run(cmd: list[str]) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, check=False, capture_output=True, text=True)
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        combined = "\n".join(x for x in [out, err] if x)
        return p.returncode, combined
    except Exception as e:  # noqa: BLE001
        return 1, str(e)


def ensure_executable_scripts(root: Path, lines: list[str]) -> None:
    scripts_dir = root / "scripts"
    if scripts_dir.exists():
        for p in sorted(scripts_dir.glob("*.sh")):
            try:
                p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                lines.append(f"chmod +x {p.relative_to(root)}: OK")
            except Exception as e:  # noqa: BLE001
                lines.append(f"chmod +x {p.relative_to(root)}: FAILED: {e}")


def main() -> None:
    root = Path.cwd()
    log = root / ".cookiecutter_postgen.log"
    lines: list[str] = []
    lines.append(f"post-gen at: {root}")

    # Initialize a git repository if none exists (idempotent)
    if not (root / ".git").exists():
        code, out = run(["git", "init", "-q"])
        if code == 0:
            lines.append("git init: OK")
        else:
            lines.append(f"git init: FAILED: {out}")

    # Make shell scripts executable for shebang linters and DX
    ensure_executable_scripts(root, lines)

    # Attempt to provision tools and install dependencies
    # Keep steps optional and log-only; don't fail the hook if something is missing.
    if shutil.which("mise") is not None:
        code_m, out_m = run(["mise", "install"])
        lines.append(f"mise install: {'OK' if code_m == 0 else 'FAILED'}")
        if out_m:
            lines.append(out_m)
    else:
        lines.append("mise not found; skipped 'mise install'")

    if shutil.which("poetry") is not None:
        code_pi, out_pi = run(["poetry", "install"])
        lines.append(f"poetry install: {'OK' if code_pi == 0 else 'FAILED'}")
        if out_pi:
            lines.append(out_pi)
    else:
        lines.append("poetry not found; skipped 'poetry install'")

    # Install pre-commit hooks if available
    if shutil.which("pre-commit") is not None:
        code_pc, out_pc = run(["pre-commit", "install"])
        lines.append(f"pre-commit install: {'OK' if code_pc == 0 else 'FAILED'}")
        if out_pc:
            lines.append(out_pc)
    else:
        lines.append("pre-commit not found; skipped 'pre-commit install'")

    # Short guidance for the operator
    lines.append("Next steps:")
    lines.append("  1) mise install            # provision toolchain (Python, CMake, Ninja, Clang/format)")
    lines.append("  2) poetry install          # create venv and install dev deps")
    lines.append("  3) pre-commit install      # enable quality hooks")
    lines.append("  4) just build-bindings     # build editable nanobind extension")
    lines.append("  5) just test-py            # run Python tests")
    lines.append("  6) just cpp-test           # run C++ tests (Debug)")
    lines.append("  7) just coverage-all       # C++ and Python coverage reports")
    lines.append("  8) just validate           # run pre-commit hooks on all files")

    try:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        # Best-effort logging; ignore failures
        pass


if __name__ == "__main__":
    main()