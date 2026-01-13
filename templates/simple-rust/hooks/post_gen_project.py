#!/usr/bin/env python3
from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

# Cookiecutter context - these are replaced by cookiecutter during generation
USE_SPACK = "{{ cookiecutter._use_spack }}"


def is_monorepo_context() -> bool:
    """Check if running in monorepo-builder context.

    When MONOREPO_BUILDER=1 is set, the template is being generated
    as a subproject within a monorepo. In this case, git init should
    be skipped because the monorepo has its own git repository.
    """
    return os.environ.get("MONOREPO_BUILDER") == "1"


def should_use_spack() -> bool:
    """Check if Spack/mise should be used for toolchain management."""
    return USE_SPACK.lower() in ("true", "yes", "1")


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
    files_to_check = [
        root / "justfile",
        root / "Cargo.toml",
        root / ".pre-commit-config.yaml",
    ]
    for f in files_to_check:
        if f.exists():
            content = f.read_bytes()
            if content and not content.endswith(b"\n"):
                f.write_bytes(content + b"\n")
                lines.append(f"Added trailing newline: {f.name}")
            elif content.endswith(b"\n\n"):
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

    # Remove Spack/mise files if not using Spack for toolchain management
    if not should_use_spack():
        spack_mise_files = [
            root / "spack.yaml",
            root / "mise.toml",
            root / "scripts" / "rust-ensure.sh",
        ]
        for f in spack_mise_files:
            if f.exists():
                try:
                    f.unlink()
                    lines.append(f"Removed {f.name}: OK (not using Spack)")
                except Exception as e:  # noqa: BLE001
                    lines.append(f"Removed {f.name}: FAILED: {e}")
        lines.append("Spack/mise files removed (using system Rust)")
    else:
        lines.append("Spack/mise files kept (using Spack for toolchain)")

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

    # Ensure shell scripts are executable
    scripts_dir = root / "scripts"
    if scripts_dir.exists():
        for p in sorted(scripts_dir.glob("*.sh")):
            try:
                p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                lines.append(f"chmod +x {p.relative_to(root)}: OK")
            except Exception as e:  # noqa: BLE001
                lines.append(f"chmod +x {p.relative_to(root)}: FAILED: {e}")

    # Leave a short reminder for the user
    lines.append("Next steps:")
    lines.append("  1) just setup      # provision Rust toolchain and prek hooks")
    lines.append("  2) just build      # build the project")
    lines.append("  3) just test       # run tests")
    lines.append("  4) just validate   # run all quality checks")

    try:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass


if __name__ == "__main__":
    main()
