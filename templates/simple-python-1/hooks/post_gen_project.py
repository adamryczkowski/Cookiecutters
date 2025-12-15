#!/usr/bin/env python3
from __future__ import annotations

import subprocess
from pathlib import Path

# Cookiecutter context variables
USE_SPACK = "{{ cookiecutter.use_spack }}" in ("true", "True", "yes", "1")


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


def remove_spack_files(root: Path, lines: list[str]) -> None:
    """Remove Spack-related files when use_spack is false."""
    spack_files = [
        root / "spack.yaml",
        root / "scripts" / "spack-ensure.sh",
    ]
    for f in spack_files:
        if f.exists():
            f.unlink()
            lines.append(f"Removed (use_spack=false): {f.name}")

    # Remove scripts directory if empty
    scripts_dir = root / "scripts"
    if scripts_dir.exists() and not any(scripts_dir.iterdir()):
        scripts_dir.rmdir()
        lines.append("Removed empty scripts directory")


def main() -> None:
    root = Path.cwd()
    log = root / ".cookiecutter_postgen.log"
    lines: list[str] = []
    lines.append(f"post-gen at: {root}")
    lines.append(f"use_spack: {USE_SPACK}")

    # Ensure trailing newlines in generated files
    ensure_trailing_newlines(root, lines)

    # Remove Spack files if use_spack is false
    if not USE_SPACK:
        remove_spack_files(root, lines)

    # Initialize a git repository if none exists
    if not (root / ".git").exists():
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
