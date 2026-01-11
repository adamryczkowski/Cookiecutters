#!/usr/bin/env python3
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
import stat


def is_monorepo_context() -> bool:
    """Check if running in monorepo-builder context.

    When MONOREPO_BUILDER=1 is set, the template is being generated
    as a subproject within a monorepo. In this case, git init should
    be skipped because the monorepo has its own git repository.
    """
    return os.environ.get("MONOREPO_BUILDER") == "1"


def run(cmd: list[str], env: dict[str, str] | None = None) -> tuple[int, str]:
    """Run a command and return (returncode, combined stdout+stderr).

    Args:
        cmd: Command and arguments to run.
        env: Optional environment variables to set (merged with os.environ).
    """
    try:
        run_env = os.environ.copy()
        if env:
            run_env.update(env)
        p = subprocess.run(cmd, check=False, capture_output=True, text=True, env=run_env)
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
    # Skip git init when running in monorepo context (MONOREPO_BUILDER=1)
    if is_monorepo_context():
        lines.append("git init: SKIPPED (monorepo context)")
    elif not (root / ".git").exists():
        code, out = run(["git", "init", "-q"])
        if code == 0:
            lines.append("git init: OK")
        else:
            lines.append(f"git init: FAILED: {out}")

    # Make shell scripts executable for shebang linters and DX
    ensure_executable_scripts(root, lines)

    # Attempt to provision tools and install dependencies
    # Keep steps optional and log-only; don't fail the hook if something is missing.
    # Note: Spack provisioning is handled by 'just setup' via spack-ensure.sh
    # We don't run it here as it may take a long time on first run

    # Check if spack-ensure.sh exists and is executable
    spack_ensure = root / "scripts" / "spack-ensure.sh"
    if spack_ensure.exists():
        lines.append("spack-ensure.sh found; will be run by 'just setup'")
    else:
        lines.append("WARNING: spack-ensure.sh not found")

    # Disable keyring to prevent hangs when D-Bus/SecretService is unavailable
    # See: https://github.com/python-poetry/poetry/issues/9416
    poetry_env = {"PYTHON_KEYRING_BACKEND": "keyring.backends.null.Keyring"}

    if shutil.which("poetry") is not None:
        code_pi, out_pi = run(["poetry", "install"], env=poetry_env)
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
    lines.append("  1) just setup              # provision Spack env (Python, GCC, LLVM, CMake, Ninja) + Poetry deps + hooks")
    lines.append("  2) just build-bindings     # build editable nanobind extension")
    lines.append("  3) just test-py            # run Python tests")
    lines.append("  4) just cpp-test           # run C++ tests (Debug)")
    lines.append("  5) just coverage-all       # C++ and Python coverage reports")
    lines.append("  6) just validate           # run pre-commit hooks on all files")

    try:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        # Best-effort logging; ignore failures
        pass


if __name__ == "__main__":
    main()
