#!/usr/bin/env python3
"""Post-generation hook for {{ cookiecutter.project_name }} template."""

from __future__ import annotations

import os
import shutil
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


def run(cmd: list[str]) -> tuple[int, str]:
    """Run a command and return exit code and output."""
    try:
        p = subprocess.run(cmd, check=False, capture_output=True, text=True)
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        return p.returncode, "\n".join(x for x in [out, err] if x)
    except Exception as e:  # noqa: BLE001
        return 1, str(e)


def remove_go_router_files() -> None:
    """Remove go_router related files if not enabled."""
    files_to_remove = [
        Path("lib/src/routing/app_router.dart"),
    ]
    for f in files_to_remove:
        if f.exists():
            f.unlink()
            print(f"Removed: {f}")

    # Remove empty routing directory
    routing_dir = Path("lib/src/routing")
    if routing_dir.exists() and not any(routing_dir.iterdir()):
        routing_dir.rmdir()
        print(f"Removed empty directory: {routing_dir}")


def create_asset_directories() -> None:
    """Create asset directories for Flutter."""
    asset_dirs = [
        Path("assets/images"),
        Path("assets/icons"),
        Path("assets/fonts"),
    ]
    for d in asset_dirs:
        d.mkdir(parents=True, exist_ok=True)
        # Create .gitkeep to preserve empty directories
        gitkeep = d / ".gitkeep"
        gitkeep.touch()


def create_test_directories() -> None:
    """Create test directories."""
    test_dirs = [
        Path("test/unit"),
        Path("test/widget"),
        Path("golden_test"),
        Path("integration_test"),
    ]
    for d in test_dirs:
        d.mkdir(parents=True, exist_ok=True)
        gitkeep = d / ".gitkeep"
        gitkeep.touch()


def make_scripts_executable() -> None:
    """Make shell scripts executable."""
    scripts_dir = Path("scripts")
    if scripts_dir.exists():
        for p in sorted(scripts_dir.glob("*.sh")):
            try:
                p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                print(f"chmod +x {p}: OK")
            except Exception as e:  # noqa: BLE001
                print(f"chmod +x {p}: FAILED: {e}")


def main() -> None:
    """Main post-generation hook."""
    root = Path.cwd()
    log = root / ".cookiecutter_postgen.log"
    lines: list[str] = []
    lines.append(f"post-gen at: {root}")

    # Get cookiecutter variables
    use_riverpod = "{{ cookiecutter.use_riverpod }}"
    use_go_router = "{{ cookiecutter.use_go_router }}"

    lines.append(f"use_riverpod: {use_riverpod}")
    lines.append(f"use_go_router: {use_go_router}")

    # Remove go_router files if not enabled
    if use_go_router != "y":
        remove_go_router_files()
        lines.append("Removed go_router files")

    # Create asset directories
    create_asset_directories()
    lines.append("Created asset directories")

    # Create test directories
    create_test_directories()
    lines.append("Created test directories")

    # Make scripts executable
    make_scripts_executable()

    # Initialize git repository if none exists
    # Skip git init when running in monorepo context (MONOREPO_BUILDER=1)
    if is_monorepo_context():
        lines.append("git init: SKIPPED (monorepo context)")
    elif not (root / ".git").exists():
        code, out = run(["git", "init", "-q"])
        if code == 0:
            lines.append("git init: OK")
        else:
            lines.append(f"git init: FAILED: {out}")

    # Print next steps
    lines.append("")
    lines.append("=" * 50)
    lines.append("Next steps:")
    lines.append("  1) cd {{ cookiecutter.project_slug }}")
    lines.append("  2) just setup      # Install dependencies and pre-commit hooks")
    lines.append("  3) just build-native  # Build native C++ library")
    lines.append("  4) just run        # Run the app")
    lines.append("  5) just test       # Run tests")
    lines.append("  6) just validate   # Run pre-commit hooks")
    lines.append("=" * 50)

    # Write log file
    try:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass

    # Print to console
    for line in lines:
        print(line)


if __name__ == "__main__":
    main()
