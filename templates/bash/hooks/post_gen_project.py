#!/usr/bin/env python3
from __future__ import annotations

import os
import subprocess
import stat
from pathlib import Path
from shutil import which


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
    files_to_check = list(root.rglob("*.sh")) + list(root.rglob("*.bash")) + list(root.rglob("*.bats"))
    files_to_check += [
        root / "justfile",
        root / ".pre-commit-config.yaml",
        root / ".gitignore",
        root / "README.md",
    ]
    # Also check files in bin/ that may not have extensions
    bin_dir = root / "bin"
    if bin_dir.exists():
        files_to_check += list(bin_dir.iterdir())

    for f in files_to_check:
        if f.exists() and f.is_file():
            try:
                content = f.read_bytes()
                if content and not content.endswith(b"\n"):
                    f.write_bytes(content + b"\n")
                    lines.append(f"Added trailing newline: {f.relative_to(root)}")
                elif content.endswith(b"\n\n"):
                    # Remove extra trailing newlines
                    while content.endswith(b"\n\n"):
                        content = content[:-1]
                    f.write_bytes(content)
                    lines.append(f"Removed extra trailing newlines: {f.relative_to(root)}")
            except Exception:  # noqa: BLE001
                pass


def main() -> None:
    root = Path.cwd()
    log = root / ".cookiecutter_postgen.log"
    lines: list[str] = []
    lines.append(f"post-gen at: {root}")

    # Ensure trailing newlines in generated files
    ensure_trailing_newlines(root, lines)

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

    # Try to update prek hooks automatically.
    ran_update = False
    if which("just") is not None:
        code_sum, out_sum = run(["just", "--summary"])
        names = set(out_sum.split()) if code_sum == 0 else set()
        if "update-prek" in names:
            code_up, out_up = run(["just", "update-prek"])
            lines.append(f"auto: just update-prek: {'OK' if code_up == 0 else 'FAILED'}")
            if code_up != 0 and out_up:
                lines.append(out_up)
            ran_update = code_up == 0
    if not ran_update:
        code_pc, out_pc = run(["prek", "auto-update"])
        lines.append(f"auto: prek auto-update fallback: {'OK' if code_pc == 0 else 'FAILED'}")
        if code_pc != 0 and out_pc:
            lines.append(out_pc)

    # Ensure shell scripts are executable (shebang checkers expect +x)
    for script_dir in [root / "bin", root / "lib", root / "scripts", root / "tests"]:
        if script_dir.exists():
            # Make .sh files executable
            for p in sorted(script_dir.rglob("*.sh")):
                try:
                    p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                    lines.append(f"chmod +x {p.relative_to(root)}: OK")
                except Exception as e:  # noqa: BLE001
                    lines.append(f"chmod +x {p.relative_to(root)}: FAILED: {e}")
            # Make .bats files executable
            for p in sorted(script_dir.rglob("*.bats")):
                try:
                    p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                    lines.append(f"chmod +x {p.relative_to(root)}: OK")
                except Exception as e:  # noqa: BLE001
                    lines.append(f"chmod +x {p.relative_to(root)}: FAILED: {e}")
            # Make .bash files executable
            for p in sorted(script_dir.rglob("*.bash")):
                try:
                    p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                    lines.append(f"chmod +x {p.relative_to(root)}: OK")
                except Exception as e:  # noqa: BLE001
                    lines.append(f"chmod +x {p.relative_to(root)}: FAILED: {e}")

    # Make all files in bin/ executable (they are CLI entry points)
    bin_dir = root / "bin"
    if bin_dir.exists():
        for p in sorted(bin_dir.iterdir()):
            if p.is_file():
                try:
                    p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                    lines.append(f"chmod +x {p.relative_to(root)}: OK")
                except Exception as e:  # noqa: BLE001
                    lines.append(f"chmod +x {p.relative_to(root)}: FAILED: {e}")

    # Short reminder
    lines.append("Next steps:")
    lines.append("  1) just setup      # install bats-core, prek hooks")
    lines.append("  2) just test       # run bats tests")
    lines.append("  3) just validate   # run prek hooks on all files")
    lines.append("  4) just lint       # run shellcheck on all scripts")

    try:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass


if __name__ == "__main__":
    main()