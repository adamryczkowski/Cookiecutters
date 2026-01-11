#!/usr/bin/env python3
from __future__ import annotations

import os
import subprocess
from pathlib import Path

# This hook runs in the root of the rendered project


def is_monorepo_context() -> bool:
    """Check if running in monorepo-builder context.

    When MONOREPO_BUILDER=1 is set, the template is being generated
    as a subproject within a monorepo. In this case, git init should
    be skipped because the monorepo has its own git repository.
    """
    return os.environ.get("MONOREPO_BUILDER") == "1"


LIB = "{{cookiecutter.project_lib_name}}"
APP = "{{cookiecutter.project_app_name}}"

ROOT = Path.cwd()
SUBS = [LIB, APP]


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


def _safe_symlink_or_copy(link: Path, target_rel: Path, target_abs: Path) -> None:
    try:
        needs_link = True
        if link.exists() or link.is_symlink():
            if link.is_symlink():
                try:
                    current = os.readlink(str(link))
                except OSError:
                    current = None
                if current == str(target_rel):
                    needs_link = False
                else:
                    try:
                        link.unlink()
                    except Exception:
                        pass
            else:
                # It's a regular file/dir; try to remove to replace with a symlink
                try:
                    if link.is_dir():
                        # Do not remove directories; fall back to copy behavior below
                        needs_link = True
                    else:
                        link.unlink()
                except Exception:
                    pass
        if needs_link:
            try:
                link.symlink_to(target_rel)
            except Exception:
                if target_abs.exists():
                    try:
                        link.write_text(target_abs.read_text())
                    except Exception:
                        pass
    except Exception:
        # Last-resort fallback (copy if possible)
        if target_abs.exists():
            try:
                link.write_text(target_abs.read_text())
            except Exception:
                pass


def main() -> None:
    log_path = ROOT / ".cookiecutter_postgen.log"
    try:
        msgs: list[str] = []
        msgs.append("ROOT=" + str(ROOT))

        # Ensure trailing newlines in generated files
        ensure_trailing_newlines(ROOT, msgs)

        # Note: Spack files are always included in the template.
        # The justfile's install-deps recipe handles both Spack and non-Spack cases
        # by checking for spack.yaml and spack availability at runtime.

        for sub in SUBS:
            subdir = ROOT / sub
            subdir.mkdir(parents=True, exist_ok=True)

            # .env -> ../.env
            _safe_symlink_or_copy(
                link=subdir / ".env",
                target_rel=Path("..") / ".env",
                target_abs=ROOT / ".env",
            )
            msgs.append(f"linked .env for {sub}")

            # justfile-common-subproject.just -> ../justfile-common-subproject.just
            _safe_symlink_or_copy(
                link=subdir / "justfile-common-subproject.just",
                target_rel=Path("..") / "justfile-common-subproject.just",
                target_abs=ROOT / "justfile-common-subproject.just",
            )
            msgs.append(f"linked justfile-common-subproject.just for {sub}")

        # Initialize a git repository if none exists
        # Skip git init in monorepo context - the monorepo has its own git repository
        if is_monorepo_context():
            msgs.append("git init: SKIPPED (monorepo context)")
        elif not (ROOT / ".git").exists():
            code, out = run(["git", "init", "-q"])
            if code == 0:
                msgs.append("git init: OK")
            else:
                msgs.append(f"git init: FAILED: {out}")

        # Leave a short reminder for the user
        msgs.append("Next steps:")
        msgs.append("  1) just setup      # install deps, install pre-commit hooks")
        msgs.append("  2) just test       # run tests with coverage")
        msgs.append("  3) just validate   # run pre-commit hooks on all files")
        msgs.append("  4) just clean      # remove build artifacts")

        msgs.append("post_gen_project.py: OK")
    except Exception as e:  # noqa: BLE001
        try:
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write("post_gen error: " + str(e) + "\n")
        except Exception:
            pass
        # Swallow exceptions to avoid Cookiecutter cleanup
        return
    else:
        try:
            with log_path.open("w", encoding="utf-8") as fh:
                for m in msgs:
                    fh.write(m + "\n")
        except Exception:
            pass


if __name__ == "__main__":
    main()
