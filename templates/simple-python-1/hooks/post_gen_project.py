#!/usr/bin/env python3
from __future__ import annotations

import os
import subprocess
from pathlib import Path


def is_monorepo_context() -> bool:
    """Check if running in monorepo-builder context.

    When MONOREPO_BUILDER=1 is set, the template is being generated
    as a subproject within a monorepo. In this case, git init should
    be skipped because the monorepo has its own git repository.
    """
    return os.environ.get("MONOREPO_BUILDER") == "1"


def run(cmd: list[str]) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, check=False, capture_output=True, text=True)
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        return p.returncode, "\n".join(x for x in [out, err] if x)
    except Exception as e:  # noqa: BLE001
        return 1, str(e)


def ensure_trailing_newlines(root: Path, lines: list[str]) -> None:
    """Ensure all text files have exactly one trailing newline."""
    # Files that commonly need trailing newline fixes after Jinja2 processing
    files_to_check = [
        root / "justfile",
        root / "spack.yaml",
        root / ".pre-commit-config.yaml",
    ]
    for f in files_to_check:
        if f.exists():
            content = f.read_bytes()
            if content and not content.endswith(b"\n"):
                f.write_bytes(content + b"\n")
                lines.append(f"Added trailing newline: {f.name}")
            elif content.endswith(b"\n\n"):
                # Remove extra trailing newlines
                while content.endswith(b"\n\n"):
                    content = content[:-1]
                f.write_bytes(content)
                lines.append(f"Removed extra trailing newlines: {f.name}")


def main() -> None:
    root = Path.cwd()
    log = root / ".cookiecutter_postgen.log"
    lines: list[str] = []
    lines.append(f"post-gen at: {root}")

    # Ensure trailing newlines in generated files
    ensure_trailing_newlines(root, lines)

    # Note: Spack files are always included in the template.
    # The justfile's install-deps recipe handles both Spack and non-Spack cases
    # by checking for spack.yaml and spack availability at runtime.

    # Initialize a git repository if none exists
    # Skip git init when running in monorepo context (MONOREPO_BUILDER=1)
    if is_monorepo_context():
        lines.append("git init: SKIPPED (monorepo context)")
    elif not (root / ".git").exists():
        code, out = run(["git", "init", "-q"])
        if code == 0:
            lines.append("git init: OK")
        else:
            lines.append(f"git init: FAILED: {out}")

    # Leave a short reminder for the user
    lines.append("Next steps:")
    lines.append("  1) just setup      # install deps, install pre-commit hooks")
    lines.append("  2) just test       # run tests with coverage")
    lines.append("  3) just validate   # run pre-commit hooks on all files")
    lines.append("  4) just package    # build wheel into dist/")
    lines.append("  5) just clean      # remove build artifacts")

    try:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass


if __name__ == "__main__":
    main()
