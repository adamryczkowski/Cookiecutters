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
    "_enable_diagrams": "{{ cookiecutter._enable_diagrams }}",
    "_enable_math": "{{ cookiecutter._enable_math }}",
    "_enable_tikz": "{{ cookiecutter._enable_tikz }}",
    "_enable_python_plots": "{{ cookiecutter._enable_python_plots }}",
    "typos_language": "{{ cookiecutter.typos_language }}",
    "_license": "{{ cookiecutter._license }}",
    "_initialize_precommit": "{{ cookiecutter._initialize_precommit }}",
    "_ruby_version": "{{ cookiecutter._ruby_version }}",
    "_ruby_source": "{{ cookiecutter._ruby_source }}",
    "_python_version": "{{ cookiecutter._python_version }}",
    "_openjdk_source": "{{ cookiecutter._openjdk_source }}",
    "_graphviz_source": "{{ cookiecutter._graphviz_source }}",
    "_plantuml_source": "{{ cookiecutter._plantuml_source }}",
    "_texlive_source": "{{ cookiecutter._texlive_source }}",
    "_pdf2svg_source": "{{ cookiecutter._pdf2svg_source }}",
    "_bison_source": "{{ cookiecutter._bison_source }}",
    "_flex_source": "{{ cookiecutter._flex_source }}",
    "_libffi_source": "{{ cookiecutter._libffi_source }}",
    "_libxml2_source": "{{ cookiecutter._libxml2_source }}",
    "_gdk_pixbuf_source": "{{ cookiecutter._gdk_pixbuf_source }}",
    "_cairo_source": "{{ cookiecutter._cairo_source }}",
    "_pango_source": "{{ cookiecutter._pango_source }}",
    "_cmake_source": "{{ cookiecutter._cmake_source }}",
    "_fontconfig_source": "{{ cookiecutter._fontconfig_source }}",
    "_libjpeg_turbo_source": "{{ cookiecutter._libjpeg_turbo_source }}",
    "_need_spack": "{{ cookiecutter._need_spack }}",
    "_need_mise": "{{ cookiecutter._need_mise }}",
}

if __name__ == "__main__":
    project_root = Path.cwd()
    hook = AsciidocFrameworkHook(project_root, COOKIECUTTER_CONTEXT)
    sys.exit(hook.run())
