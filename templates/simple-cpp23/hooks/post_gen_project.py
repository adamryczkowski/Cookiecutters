#!/usr/bin/env python3
from __future__ import annotations

import subprocess
from pathlib import Path
from shutil import which
import stat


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

    # Initialize a git repository if none exists
    if not (root / ".git").exists():
        code, out = run(["git", "init", "-q"])
        if code == 0:
            lines.append("git init: OK")
        else:
            lines.append(f"git init: FAILED: {out}")

    # Trust mise config files in this project to avoid interactive prompts later
    if which("mise") is not None:
        code_trust, out_trust = run(["mise", "trust", "-a"])
        lines.append(f"mise trust -a: {'OK' if code_trust == 0 else 'FAILED'}")
        if code_trust != 0 and out_trust:
            lines.append(out_trust)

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
    lines.append("  1) just setup      # provision tools and pre-commit hooks")
    lines.append("  2) just build      # configure and build")
    lines.append("  3) just test       # run test matrix")
    lines.append("  4) just validate   # run pre-commit hooks and build matrix")

    try:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass


if __name__ == "__main__":
    main()