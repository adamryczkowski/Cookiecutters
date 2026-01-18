#!/usr/bin/env python3
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

REQUIRED_RECIPES = ("setup", "format", "validate", "update-prek")

# Legacy alias that may still exist during migration
LEGACY_ALIASES = {"update-prek": "update-pre-commit"}


@dataclass(frozen=True)
class TemplateCheckResult:
    template_dir: Path
    justfile: Path | None
    missing: Tuple[str, ...]


def find_template_roots(templates_dir: Path) -> List[Path]:
    """Find cookiecutter template roots by presence of cookiecutter.json."""
    roots: List[Path] = []
    for cfg in templates_dir.rglob("cookiecutter.json"):
        roots.append(cfg.parent)
    return sorted(roots)


def choose_main_justfile(template_root: Path) -> Path | None:
    """
    Choose the 'main' justfile for a template.

    Heuristic:
    - Ignore the template admin justfile at the template root (if present).
    - Prefer the shallowest justfile under a cookiecutter-rendered directory
      (typically templates/<name>/{{cookiecutter.<var>}}/justfile).
    - Fall back to the root justfile if no nested justfile exists.
    """
    justfiles = [p for p in template_root.rglob("justfile") if p.name == "justfile"]
    if not justfiles:
        return None

    def depth(p: Path) -> int:
        return len(p.relative_to(template_root).parts)

    # Prefer non-root justfiles
    non_root = [p for p in justfiles if p.parent != template_root]
    candidates = non_root if non_root else justfiles

    # Additional preference: paths containing a cookiecutter variable segment
    def has_cookiecutter_segment(p: Path) -> bool:
        return any("{{cookiecutter." in part for part in p.relative_to(template_root).parts)

    candidates.sort(key=lambda p: (not has_cookiecutter_segment(p), depth(p), str(p)))
    return candidates[0]


def recipes_in_justfile(justfile: Path) -> set[str]:
    """
    Parse recipe names and aliases from a justfile using simple regexes.

    Note: Cookiecutter templates often wrap justfiles with {% raw %} ... {% endraw %},
    so the recipe names should be present as plain text. We avoid executing `just`.
    """
    text = justfile.read_text(encoding="utf-8")
    names: set[str] = set()

    # Match recipe definitions: start-of-line name followed by colon.
    # Allows names with dashes/underscores and optional parameters after name.
    recipe_name_re = re.compile(r"(?m)^\s*([A-Za-z0-9_-]+)\s*(?:$|:)")
    for m in recipe_name_re.finditer(text):
        names.add(m.group(1))

    # Match alias definitions: alias name := target
    alias_re = re.compile(r"(?m)^\s*alias\s+([A-Za-z0-9_-]+)\s*:=")
    for m in alias_re.finditer(text):
        names.add(m.group(1))

    return names


def check_template(template_root: Path) -> TemplateCheckResult:
    jf = choose_main_justfile(template_root)
    if jf is None:
        return TemplateCheckResult(
            template_dir=template_root, justfile=None, missing=REQUIRED_RECIPES
        )

    names = recipes_in_justfile(jf)
    # Check for required recipes, accepting legacy aliases during migration
    missing = []
    for req in REQUIRED_RECIPES:
        if req in names:
            continue
        # Check if a legacy alias exists for this recipe
        legacy = LEGACY_ALIASES.get(req)
        if legacy and legacy in names:
            continue
        missing.append(req)
    missing = tuple(missing)
    return TemplateCheckResult(template_dir=template_root, justfile=jf, missing=missing)


def format_result(res: TemplateCheckResult) -> str:
    if res.justfile is None:
        recipes = ", ".join(REQUIRED_RECIPES)
        return (
            f"[ERROR] Template: {res.template_dir} — "
            f"missing justfile; required recipes missing: {recipes}"
        )
    if not res.missing:
        return f"[OK]    Template: {res.template_dir} — justfile: {res.justfile}"
    missing_str = ", ".join(res.missing)
    return (
        f"[FAIL]  Template: {res.template_dir} — "
        f"justfile: {res.justfile} — missing recipes: {missing_str}"
    )


def main(argv: List[str]) -> int:
    repo_root = Path(__file__).resolve().parent.parent
    templates_dir = repo_root / "templates"
    if not templates_dir.is_dir():
        print(f"Templates directory not found: {templates_dir}", file=sys.stderr)
        return 2

    roots = find_template_roots(templates_dir)
    if not roots:
        print(f"No cookiecutter templates found under: {templates_dir}", file=sys.stderr)
        return 3

    results = [check_template(r) for r in roots]
    for res in results:
        print(format_result(res))

    failures = [r for r in results if r.justfile is None or r.missing]
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
