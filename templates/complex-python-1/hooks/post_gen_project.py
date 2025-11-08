#!/usr/bin/env python3
import os
from pathlib import Path
from typing import List

# This hook runs in the root of the rendered project

LIB = "{{cookiecutter.project_lib_name}}"
APP = "{{cookiecutter.project_app_name}}"

ROOT = Path.cwd()
SUBS = [LIB, APP]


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
        msgs: List[str] = []
        msgs.append("ROOT=" + str(ROOT))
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
