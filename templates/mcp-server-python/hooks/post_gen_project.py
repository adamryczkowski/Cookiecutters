#!/usr/bin/env python3
"""Post-generation hook for mcp-server-python template."""

import sys
from pathlib import Path

# Get the template directory from cookiecutter context
# _repo_dir is automatically provided by cookiecutter (internal variable)
TEMPLATE_DIR = Path("{{ cookiecutter._repo_dir }}")

# Add cookiecutter_hooks to path using the template directory
HOOKS_DIR = TEMPLATE_DIR.parent.parent / "scripts" / "cookiecutter-hooks"
sys.path.insert(0, str(HOOKS_DIR))

try:
    from cookiecutter_hooks.hooks.mcp_server_python import McpServerPythonHook
except ImportError as e:
    print(
        "ERROR: cookiecutter-hooks package not installed.\n"
        "Install with: pip install -e scripts/cookiecutter-hooks\n"
        f"Original error: {e}",
        file=sys.stderr,
    )
    sys.exit(1)

COOKIECUTTER_CONTEXT = {
    "_project_slug": "{{ cookiecutter._project_slug }}",
    "project_name": "{{ cookiecutter.project_name }}",
    "package_name": "{{ cookiecutter.package_name }}",
    "_python_version": "{{ cookiecutter._python_version }}",
    "_use_mamba": "{{ cookiecutter._use_mamba }}",
    "_use_brew": "{{ cookiecutter._use_brew }}",
    "_use_direnv": "{{ cookiecutter._use_direnv }}",
    "_use_spack": "{{ cookiecutter._use_spack }}",
}

if __name__ == "__main__":
    project_root = Path.cwd()
    hook = McpServerPythonHook(project_root, COOKIECUTTER_CONTEXT)
    sys.exit(hook.run())
