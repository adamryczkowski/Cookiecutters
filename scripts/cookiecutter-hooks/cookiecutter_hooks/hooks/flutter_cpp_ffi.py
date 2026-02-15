"""Hook implementation for flutter-cpp-ffi template."""

from __future__ import annotations

from cookiecutter_hooks.base_hook import BasePostGenHook, TemplateSpec


class FlutterCppFfiHook(BasePostGenHook):
    """Post-generation hook for flutter-cpp-ffi template.

    This is a medium-complexity template with:
    - Feature toggles: use_riverpod, use_go_router
    - Shared scripts: check-remote-ahead.sh
    - Files to remove when use_go_router=n: lib/src/routing/app_router.dart
    - Directories to remove when use_go_router=n: lib/src/routing (if empty)
    - Directories to create with .gitkeep: assets/images, assets/icons, assets/fonts,
      test/unit, test/widget, golden_test, integration_test
    """

    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy."""
        return ["check-remote-ahead.sh"]

    def get_shared_configs(self) -> list[str]:
        """Return list of shared configs to copy."""
        return []

    def get_shared_templates(self) -> list[TemplateSpec]:
        """Return list of shared templates to render."""
        return []

    def get_justfile_modules(self) -> list[str]:
        """Return list of justfile modules to copy."""
        return []

    def get_files_to_remove(self) -> list[str]:
        """Return list of files to remove based on feature toggles."""
        files = []

        # Remove go_router files if not enabled
        if not self._is_feature_enabled("use_go_router"):
            files.append("lib/src/routing/app_router.dart")

        return files

    def get_directories_to_remove(self) -> list[str]:
        """Return list of directories to remove based on feature toggles."""
        dirs = []

        # Remove routing directory if go_router is not enabled
        # The base class will only remove if empty after file removal
        if not self._is_feature_enabled("use_go_router"):
            dirs.append("lib/src/routing")

        return dirs

    def get_directories_to_create(self) -> list[tuple[str, bool]]:
        """Return list of directories to create with optional .gitkeep files."""
        return [
            # Asset directories
            ("assets/images", True),
            ("assets/icons", True),
            ("assets/fonts", True),
            # Test directories
            ("test/unit", True),
            ("test/widget", True),
            ("golden_test", True),
            ("integration_test", True),
        ]

    def get_trailing_newline_files(self) -> list[str]:
        """Return files to normalize trailing newlines."""
        return [
            "justfile",
            "spack.yaml",
            "mise.toml",
            ".pre-commit-config.yaml",
            "pubspec.yaml",
            "CMakeLists.txt",
        ]

    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user."""
        return [
            "just setup",
            "just run",
            "just test",
        ]
