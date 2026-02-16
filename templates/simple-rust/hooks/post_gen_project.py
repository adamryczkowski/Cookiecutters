#!/usr/bin/env python3
"""Post-generation hook for simple-rust template."""

import sys
from pathlib import Path

# Get the template directory from cookiecutter context
# _repo_dir is automatically provided by cookiecutter (internal variable)
TEMPLATE_DIR = Path("{{ cookiecutter._repo_dir }}")

# Add cookiecutter_hooks to path using the template directory
HOOKS_DIR = TEMPLATE_DIR.parent.parent / "scripts" / "cookiecutter-hooks"
sys.path.insert(0, str(HOOKS_DIR))

try:
    from cookiecutter_hooks.hooks.simple_rust import SimpleRustHook
except ImportError as e:
    print(
        "ERROR: cookiecutter-hooks package not installed.\n"
        "Install with: pip install -e scripts/cookiecutter-hooks\n"
        f"Original error: {e}",
        file=sys.stderr,
    )
    sys.exit(1)

COOKIECUTTER_CONTEXT = {
    "project_name": "{{ cookiecutter.project_name }}",
    "project_slug": "{{ cookiecutter.project_slug }}",
    "_rust_version": "{{ cookiecutter._rust_version }}",
    "_rust_edition": "{{ cookiecutter._rust_edition }}",
    "_use_spack": "{{ cookiecutter._use_spack }}",
}

if __name__ == "__main__":
    project_root = Path.cwd()
    hook = SimpleRustHook(project_root, COOKIECUTTER_CONTEXT)
    sys.exit(hook.run())
