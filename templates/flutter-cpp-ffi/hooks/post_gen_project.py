#!/usr/bin/env python3
"""Post-generation hook for flutter-cpp-ffi template."""

import sys
from pathlib import Path

# Get the template directory from cookiecutter context
# _repo_dir is automatically provided by cookiecutter (internal variable)
TEMPLATE_DIR = Path("{{ cookiecutter._repo_dir }}")

# Add cookiecutter_hooks to path using the template directory
HOOKS_DIR = TEMPLATE_DIR.parent.parent / "scripts" / "cookiecutter-hooks"
sys.path.insert(0, str(HOOKS_DIR))

try:
    from cookiecutter_hooks.hooks.flutter_cpp_ffi import FlutterCppFfiHook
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
    "project_description": "{{ cookiecutter.project_description }}",
    "author_name": "{{ cookiecutter.author_name }}",
    "author_email": "{{ cookiecutter.author_email }}",
    "min_android_sdk": "{{ cookiecutter.min_android_sdk }}",
    "target_android_sdk": "{{ cookiecutter.target_android_sdk }}",
    "android_ndk_version": "{{ cookiecutter.android_ndk_version }}",
    "flutter_version": "{{ cookiecutter.flutter_version }}",
    "dart_version": "{{ cookiecutter.dart_version }}",
    "java_version": "{{ cookiecutter.java_version }}",
    "use_riverpod": "{{ cookiecutter.use_riverpod }}",
    "use_go_router": "{{ cookiecutter.use_go_router }}",
    "_flutter_riverpod_version": "{{ cookiecutter._flutter_riverpod_version }}",
    "_go_router_version": "{{ cookiecutter._go_router_version }}",
    "_ffigen_version": "{{ cookiecutter._ffigen_version }}",
    "_ffi_version": "{{ cookiecutter._ffi_version }}",
    "_gcc_version": "{{ cookiecutter._gcc_version }}",
    "_llvm_version": "{{ cookiecutter._llvm_version }}",
    "_cmake_version": "{{ cookiecutter._cmake_version }}",
    "_ninja_version": "{{ cookiecutter._ninja_version }}",
}

if __name__ == "__main__":
    project_root = Path.cwd()
    hook = FlutterCppFfiHook(project_root, COOKIECUTTER_CONTEXT)
    sys.exit(hook.run())
