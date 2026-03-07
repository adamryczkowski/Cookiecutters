#!/usr/bin/env python3
"""Post-generation hook for nanobind-cpp23-poetry template."""

import sys
from pathlib import Path

# Get the template directory from cookiecutter context
# _repo_dir is automatically provided by cookiecutter (internal variable)
TEMPLATE_DIR = Path("{{ cookiecutter._repo_dir }}")

# Add cookiecutter_hooks to path using the template directory
HOOKS_DIR = TEMPLATE_DIR.parent.parent / "scripts" / "cookiecutter-hooks"
sys.path.insert(0, str(HOOKS_DIR))

try:
    from cookiecutter_hooks.hooks.nanobind_cpp23_poetry import NanobindCpp23PoetryHook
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
    "package_name": "{{ cookiecutter.package_name }}",
    "project_description": "{{ cookiecutter.project_description }}",
    "author_name": "{{ cookiecutter.author_name }}",
    "author_email": "{{ cookiecutter.author_email }}",
    "_python_version": "{{ cookiecutter._python_version }}",
    "_gcc_version": "{{ cookiecutter._gcc_version }}",
    "_llvm_version": "{{ cookiecutter._llvm_version }}",
    "_cmake_version": "{{ cookiecutter._cmake_version }}",
    "_ninja_version": "{{ cookiecutter._ninja_version }}",
    "_use_direnv": "{{ cookiecutter._use_direnv }}",
    "_use_spack": "{{ cookiecutter._use_spack }}",
}

if __name__ == "__main__":
    project_root = Path.cwd()
    hook = NanobindCpp23PoetryHook(project_root, COOKIECUTTER_CONTEXT)
    sys.exit(hook.run())
