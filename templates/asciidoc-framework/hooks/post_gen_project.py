#!/usr/bin/env python3
from __future__ import annotations

import stat
import sys
from pathlib import Path

# Cookiecutter options (templated at generation)
# Pre-commit is always enabled (private variable _initialize_precommit = "y")
INITIALIZE_PRECOMMIT = "{{ cookiecutter._initialize_precommit }}".strip().lower()


def _chmod_x(path: Path) -> tuple[bool, str]:
    try:
        mode = path.stat().st_mode
        path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        return True, f"chmod +x {path}"
    except Exception as e:  # noqa: BLE001
        return False, f"chmod failed for {path}: {e}"


def main() -> None:
    root = Path.cwd()
    log = root / ".cookiecutter_postgen.log"
    lines: list[str] = []
    lines.append(f"post-gen at: {root}")

    # Ensure expected directories exist (idempotent)
    ensure_dirs = [
        root / "docs",
        root / "docs" / "images",
        root / "docs" / "includes",
        root / "docs" / "includes" / "partials",
        root / "scripts",
        root / "build",
    ]
    for d in ensure_dirs:
        try:
            d.mkdir(parents=True, exist_ok=True)
            lines.append(f"ensure dir: {d.relative_to(root)}")
        except Exception as e:  # noqa: BLE001
            lines.append(f"ensure dir FAILED: {d.relative_to(root)}: {e}")

    # Placeholders to keep empty dirs in VCS
    for p in [
        root / "docs" / "images" / ".gitkeep",
        root / "docs" / "includes" / "partials" / ".gitkeep",
    ]:
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists():
                p.write_text("", encoding="utf-8")
            lines.append(f"touch {p.relative_to(root)}")
        except Exception as e:  # noqa: BLE001
            lines.append(f"touch FAILED {p.relative_to(root)}: {e}")

    # Make shell scripts executable
    scripts_dir = root / "scripts"
    if scripts_dir.exists():
        for sh in sorted(scripts_dir.glob("*.sh")):
            ok, msg = _chmod_x(sh)
            lines.append(msg)

    # Conditionally remove pre-commit config unless explicitly requested
    pc_path = root / ".pre-commit-config.yaml"
    if INITIALIZE_PRECOMMIT not in {"y", "yes", "true", "1"}:
        if pc_path.exists():
            try:
                pc_path.unlink()
                lines.append("removed .pre-commit-config.yaml (initialize_precommit != 'y')")
            except Exception as e:  # noqa: BLE001
                lines.append(f"failed to remove .pre-commit-config.yaml: {e}")
        else:
            lines.append("no .pre-commit-config.yaml to remove (initialize_precommit != 'y')")
    else:
        lines.append("keeping .pre-commit-config.yaml (initialize_precommit == 'y')")

    # Next step guidance (no git operations to avoid altering repo state)
    lines.append("Next steps:")
    lines.append("  1) just setup      # provision runtimes via Spack and install gems into vendor/bundle")
    lines.append("  2) just build      # builds PDF (default) and HTML")
    lines.append("  3) just serve      # serve HTML locally at http://127.0.0.1:8000")
    lines.append("  4) just watch      # rebuild on changes (requires 'entr')")
    lines.append("  5) just validate   # run pre-commit (if configured) and ensure builds succeed")
    lines.append("  6) just clean      # remove build artifacts (keeps vendor/bundle)")
    lines.append("  7) just clean-deep # remove build artifacts and vendor/bundle")

    try:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        # Swallow any logging error; cookiecutter must complete
        pass


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # Do not raise to avoid cookiecutter cleanup on error
        sys.exit(0)