#!/usr/bin/env python3
"""Post-generation hook for asciidoc-framework template."""

import sys
from pathlib import Path

# Get the template directory from cookiecutter context
# _repo_dir is automatically provided by cookiecutter (internal variable)
TEMPLATE_DIR = Path("{{ cookiecutter._repo_dir }}")

# Add cookiecutter_hooks to path using the template directory
HOOKS_DIR = TEMPLATE_DIR.parent.parent / "scripts" / "cookiecutter-hooks"
sys.path.insert(0, str(HOOKS_DIR))

try:
    from cookiecutter_hooks.hooks.asciidoc_framework import AsciidocFrameworkHook
except ImportError as e:
    print(
        "ERROR: cookiecutter-hooks package not installed.\n"
        "Install with: pip install -e scripts/cookiecutter-hooks\n"
        f"Original error: {e}",
        file=sys.stderr,
    )
    sys.exit(1)

COOKIECUTTER_CONTEXT = {
    "project_title": "{{ cookiecutter.project_title }}",
    "project_slug": "{{ cookiecutter.project_slug }}",
    "project_description": "{{ cookiecutter.project_description }}",
    "author_name": "{{ cookiecutter.author_name }}",
    "author_email": "{{ cookiecutter.author_email }}",
    "language": "{{ cookiecutter.language }}",
    "enable_diagrams": "{{ cookiecutter.enable_diagrams }}",
    "enable_math": "{{ cookiecutter.enable_math }}",
    "enable_python_plots": "{{ cookiecutter.enable_python_plots }}",
    "typos_language": "{{ cookiecutter.typos_language }}",
    "_license": "{{ cookiecutter._license }}",
    "_initialize_precommit": "{{ cookiecutter._initialize_precommit }}",
    "_ruby_version": "{{ cookiecutter._ruby_version }}",
    "_python_version": "{{ cookiecutter._python_version }}",
}

if __name__ == "__main__":
    project_root = Path.cwd()
    hook = AsciidocFrameworkHook(project_root, COOKIECUTTER_CONTEXT)
    sys.exit(hook.run())
