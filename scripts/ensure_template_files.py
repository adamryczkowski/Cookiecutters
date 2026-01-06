#!/usr/bin/env python3
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Sequence


REQUIRED_FILES: Sequence[str] = ("justfile", "README.md", ".gitignore")


@dataclass(frozen=True)
class TemplateFilesCheckResult:
    template_root: Path
    target_dir: Path
    missing: tuple[str, ...]


def find_template_roots(templates_dir: Path) -> List[Path]:
    """
    Find cookiecutter template roots by locating cookiecutter.json files
    and returning their parent directories.
    """
    roots: List[Path] = []
    for cfg in templates_dir.rglob("cookiecutter.json"):
        roots.append(cfg.parent)
    return sorted(roots)


def choose_primary_template_dir(template_root: Path) -> Path:
    """
    Choose the 'template folder' to validate for required files.

    Heuristic:
    - Prefer an immediate child directory whose name contains a cookiecutter variable
      segment like '{{cookiecutter...}}' (typical project root in cookiecutter).
    - If multiple such dirs exist, pick the lexicographically first (stable).
    - If none found, fall back to the template root itself.
    """
    variable_dirs = [
        p
        for p in template_root.iterdir()
        if p.is_dir()
        and any(seg.startswith("{{cookiecutter.") for seg in p.parts[-1].split("/"))
    ]
    if variable_dirs:
        return sorted(variable_dirs)[0]
    return template_root


def check_required_files(target_dir: Path) -> tuple[str, ...]:
    missing = tuple(
        name for name in REQUIRED_FILES if not (target_dir / name).is_file()
    )
    return missing


def format_result(res: TemplateFilesCheckResult) -> str:
    if not res.missing:
        return (
            f"[OK]    Template: {res.template_root} — checked dir: {res.target_dir} — "
            f"all required files present: {', '.join(REQUIRED_FILES)}"
        )
    return (
        f"[FAIL]  Template: {res.template_root} — checked dir: {res.target_dir} — "
        f"missing files: {', '.join(res.missing)} (required: {', '.join(REQUIRED_FILES)})"
    )


def main(argv: List[str]) -> int:
    repo_root = Path(__file__).resolve().parent.parent
    templates_dir = repo_root / "templates"
    if not templates_dir.is_dir():
        print(f"Templates directory not found: {templates_dir}", file=sys.stderr)
        return 2

    roots = find_template_roots(templates_dir)
    if not roots:
        print(
            f"No cookiecutter templates found under: {templates_dir}", file=sys.stderr
        )
        return 3

    results: list[TemplateFilesCheckResult] = []
    for root in roots:
        target_dir = choose_primary_template_dir(root)
        missing = check_required_files(target_dir)
        results.append(
            TemplateFilesCheckResult(
                template_root=root, target_dir=target_dir, missing=missing
            )
        )

    for res in results:
        print(format_result(res))

    failures = [r for r in results if r.missing]
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
