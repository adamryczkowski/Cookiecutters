"""Base class for post-generation hooks.

Provides common infrastructure for copying shared scripts,
rendering shared templates, and setting up justfile modules.
"""

from __future__ import annotations

import glob
import os
import stat
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cookiecutter_hooks.justfile_modules import JustfileModuleManager
from cookiecutter_hooks.logging import PostGenLogger
from cookiecutter_hooks.shared_configs import SharedConfigManager
from cookiecutter_hooks.shared_scripts import SharedScriptManager
from cookiecutter_hooks.shared_templates import SharedTemplateManager
from cookiecutter_hooks.template_context import TemplateContextBuilder, Toolchain
from cookiecutter_hooks.utils import (
    create_directory_safe,
    create_symlink_safe,
    ensure_trailing_newlines,
    remove_directory_safe,
    remove_file_safe,
)


@dataclass
class TemplateSpec:
    """Specification for rendering a shared template.

    Attributes:
        template_name: Name of template (e.g., "spack-ensure", "ensure-environment.sh.j2")
        output_path: Relative path within project for output file
        modules: Validation modules for modular templates (e.g., ["python", "cpp-toolchain"])
        extra_context: Additional context variables for template rendering
        force_modular: Explicit override for modular rendering
    """

    template_name: str
    output_path: str
    modules: list[str] = field(default_factory=list)
    extra_context: dict[str, Any] = field(default_factory=dict)
    force_modular: bool = False

    @property
    def is_modular(self) -> bool:
        """Return True if this template uses modular composition."""
        return self.force_modular or len(self.modules) > 0


class BasePostGenHook(ABC):
    """Base class for post-generation hooks.

    Provides common infrastructure for copying shared scripts,
    rendering shared templates, and setting up justfile modules.

    Subclasses must implement the abstract methods to specify
    which resources to copy/render for their template.

    Common file groups for feature toggles (use in get_files_to_remove):
        SPACK_FILES: Files to remove when spack is disabled
        DIRENV_FILES: Files to remove when direnv is disabled
        BREW_FILES: Files to remove when brew is disabled
        MAMBA_FILES: Files to remove when mamba is disabled
    """

    # Common file groups for feature toggle removal.
    # Subclasses can use these in get_files_to_remove() to avoid
    # repeating the same file lists across hooks.
    SPACK_FILES: list[str] = ["spack.yaml", "scripts/spack-ensure.sh"]
    DIRENV_FILES: list[str] = [".envrc"]
    BREW_FILES: list[str] = ["Brewfile", "scripts/brew-ensure.sh"]
    MAMBA_FILES: list[str] = ["environment.yml", "scripts/mamba-ensure.sh"]

    def __init__(
        self,
        project_root: Path,
        cookiecutter_context: dict[str, Any],
    ) -> None:
        """Initialize hook with project root and cookiecutter context.

        Args:
            project_root: Root directory of generated project
            cookiecutter_context: Dict of cookiecutter variables captured
                                  via Jinja2 templating at generation time
        """
        self._root = project_root
        self._cookiecutter_context = cookiecutter_context
        self._logger = PostGenLogger(project_root)
        self._script_manager = SharedScriptManager(project_root)
        self._config_manager = SharedConfigManager(project_root)
        self._template_manager = SharedTemplateManager(
            project_root,
            cookiecutter_context=cookiecutter_context,
        )
        self._justfile_manager = JustfileModuleManager(project_root)
        self._context_builder = TemplateContextBuilder(project_root)
        self._errors: list[str] = []

    # ==========================================================================
    # Abstract methods (required)
    # ==========================================================================

    @abstractmethod
    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy.

        Returns:
            List of script names from shared-scripts directory.
            Example: ["check-remote-ahead.sh", "run-in-env.sh"]
        """
        ...

    # ==========================================================================
    # Optional resource methods with defaults (override if needed)
    # ==========================================================================

    def get_shared_configs(self) -> list[str]:
        """Return list of shared configs to copy.

        Override in subclass if template needs shared configs.
        Default: empty list (no shared configs).

        Returns:
            List of config names from shared-configs directory.
            Example: ["poetry.toml"]
        """
        return []

    def get_shared_templates(self) -> list[TemplateSpec]:
        """Return list of shared templates to render.

        Override in subclass if template needs shared templates.
        Default: empty list (no shared templates).

        Returns:
            List of TemplateSpec with template name, output path, and modules.
            Example:
                [
                    TemplateSpec("spack-ensure", "scripts/spack-ensure.sh",
                                modules=["python"]),
                    TemplateSpec("ensure-environment.sh.j2",
                                "scripts/ensure-environment.sh"),
                ]
        """
        return []

    def get_justfile_modules(self) -> list[str]:
        """Return list of justfile modules to copy.

        Override in subclass if template needs justfile modules.
        Default: empty list (no justfile modules).

        Returns:
            List of module names (without .just extension).
            Example: ["common", "prek-hooks", "spack-env", "python-poetry"]
        """
        return []

    # ==========================================================================
    # Abstract methods (required) - continued
    # ==========================================================================

    @abstractmethod
    def get_next_steps(self) -> list[str]:
        """Return list of next step instructions for the user.

        Returns:
            List of command suggestions (e.g., ["just setup", "just test"])
        """
        ...

    # ==========================================================================
    # Optional declarative methods with defaults
    # ==========================================================================

    def get_files_to_remove(self) -> list[str]:
        """Return list of files to remove based on feature toggles."""
        return []

    def get_directories_to_remove(self) -> list[str]:
        """Return list of directories to remove based on feature toggles."""
        return []

    def get_directories_to_create(self) -> list[tuple[str, bool]]:
        """Return list of directories to create with optional .gitkeep files.

        Returns:
            List of (directory_path, add_gitkeep) tuples where:
            - directory_path: Path to create (relative to project root)
            - add_gitkeep: Whether to create a .gitkeep file in the directory
        """
        return []

    def get_symlinks(self) -> list[tuple[str, str]]:
        """Return list of symlinks to create as (source, target) tuples."""
        return []

    def get_executable_patterns(self) -> list[str]:
        """Return glob patterns for files to make executable.

        Default: ["scripts/*.sh"]
        Override for templates with different patterns (e.g., bash template).
        """
        return ["scripts/*.sh"]

    def get_trailing_newline_files(self) -> list[str]:
        """Return files to normalize trailing newlines.

        Default: ["justfile", "spack.yaml", ".pre-commit-config.yaml", "pyproject.toml"]
        Override for templates with different file lists.
        """
        return ["justfile", "spack.yaml", ".pre-commit-config.yaml", "pyproject.toml"]

    def post_run(self) -> None:
        """Hook for template-specific post-processing.

        Called after standard operations but before git init.
        Override for custom logic that doesn't fit declarative methods.
        """
        pass

    # ==========================================================================
    # Helper methods
    # ==========================================================================

    def _is_feature_enabled(self, key: str) -> bool:
        """Check if a feature toggle is enabled in cookiecutter context."""
        value = self._cookiecutter_context.get(key, "n")
        return str(value).lower() in ("y", "yes", "true", "1")

    def get_toolchain(self) -> Toolchain:
        """Return toolchain configuration for this template.

        Reads from template-meta.toml in the template directory (parent of project_root).
        Returns a default Toolchain with unknown language if not found.
        """
        meta_path = self._root.parent / "template-meta.toml"
        if meta_path.exists():
            return Toolchain.from_template_meta(meta_path)
        return Toolchain(primary_language="unknown")

    def _is_monorepo_context(self) -> bool:
        """Check if running in monorepo-builder context."""
        return os.environ.get("MONOREPO_BUILDER") == "1"

    # ==========================================================================
    # Main run method
    # ==========================================================================

    def run(self, skip_shared_scripts: bool = False) -> int:
        """Execute the post-generation hook with correct operation ordering.

        Args:
            skip_shared_scripts: If True, skip copying shared scripts.
                                Used in monorepo context where monorepo-builder
                                handles shared scripts at the root level.

        Returns:
            0 on success, non-zero on failure
        """
        self._errors = []

        # 1. Ensure trailing newlines (early, before modifications)
        self._ensure_trailing_newlines()

        # 2. Remove files based on feature toggles
        self._remove_files()

        # 3. Remove directories based on feature toggles
        self._remove_directories()

        # 4. Create directories (with optional .gitkeep files)
        self._create_directories()

        # 5. Copy shared scripts (unless skipped)
        if not skip_shared_scripts:
            self._copy_shared_scripts()

        # 6. Copy shared configs
        self._copy_shared_configs()

        # 7. Copy justfile modules
        self._copy_justfile_modules()

        # 8. Render shared templates
        self._render_shared_templates()

        # 9. Create symlinks
        self._create_symlinks()

        # 10. Template-specific post-processing
        self.post_run()

        # 11. Initialize git (unless monorepo context)
        if not self._is_monorepo_context():
            self._git_init()

        # 12. Make scripts executable
        self._ensure_executable_scripts()

        # 13. Add next steps
        self._add_next_steps()

        # 14. Write log
        self._logger.write()

        return 1 if self._errors else 0

    # ==========================================================================
    # Internal operation methods
    # ==========================================================================

    def _ensure_trailing_newlines(self) -> None:
        """Ensure files have exactly one trailing newline."""
        files = self.get_trailing_newline_files()
        modified = ensure_trailing_newlines(self._root, files)
        for file_path in modified:
            self._logger.log(f"Normalized trailing newline: {file_path}")

    def _remove_files(self) -> None:
        """Remove files specified by get_files_to_remove()."""
        for file_path in self.get_files_to_remove():
            success, msg = remove_file_safe(self._root / file_path)
            self._logger.log(msg)
            if not success:
                self._errors.append(msg)

    def _remove_directories(self) -> None:
        """Remove directories specified by get_directories_to_remove()."""
        for dir_path in self.get_directories_to_remove():
            success, msg = remove_directory_safe(self._root / dir_path)
            self._logger.log(msg)
            if not success:
                self._errors.append(msg)

    def _create_directories(self) -> None:
        """Create directories specified by get_directories_to_create()."""
        for dir_path, add_gitkeep in self.get_directories_to_create():
            success, msg = create_directory_safe(self._root / dir_path, add_gitkeep)
            self._logger.log(msg)
            if not success:
                self._errors.append(msg)

    def _create_symlinks(self) -> None:
        """Create symlinks specified by get_symlinks().

        Uses force=True to handle cookiecutter's symlink dereferencing behavior,
        where template symlinks are copied as regular files that need to be
        replaced with actual symlinks.
        """
        for source, target in self.get_symlinks():
            success, msg = create_symlink_safe(self._root / source, target, force=True)
            self._logger.log(msg)
            if not success:
                self._errors.append(msg)

    def _git_init(self) -> None:
        """Initialize git repository."""
        try:
            subprocess.run(
                ["git", "init"],
                cwd=self._root,
                capture_output=True,
                check=True,
            )
            self._logger.log("Initialized git repository")
        except subprocess.CalledProcessError as e:
            error_msg = f"Failed to initialize git: {e.stderr.decode() if e.stderr else str(e)}"
            self._logger.log(error_msg)
            self._errors.append(error_msg)
        except FileNotFoundError:
            error_msg = "Git not found, skipping git init"
            self._logger.log(error_msg)

    def _ensure_executable_scripts(self) -> None:
        """Make scripts executable using get_executable_patterns()."""
        patterns = self.get_executable_patterns()
        for pattern in patterns:
            for script_path in glob.glob(str(self._root / pattern)):
                path = Path(script_path)
                if path.is_file():
                    current_mode = path.stat().st_mode
                    # Add execute permission for user, group, and others
                    new_mode = current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
                    path.chmod(new_mode)
                    self._logger.log(f"Made executable: {path.relative_to(self._root)}")

    def _add_next_steps(self) -> None:
        """Add next steps to log using get_next_steps()."""
        steps = self.get_next_steps()
        if steps:
            self._logger.log("")
            self._logger.log("Next steps:")
            for step in steps:
                self._logger.log(f"  {step}")

    def _copy_shared_scripts(self) -> None:
        """Copy shared scripts to the project."""
        scripts = self.get_shared_scripts()
        for script in scripts:
            success = self._script_manager.copy_file(script, "scripts")
            if success:
                self._logger.log(f"Copied script: {script}")
            else:
                error_msg = f"Failed to copy script: {script}"
                self._logger.log(error_msg)
                self._errors.append(error_msg)
                # Include any errors from the manager
                if hasattr(self._script_manager, "errors"):
                    self._errors.extend(self._script_manager.errors)

    def _copy_shared_configs(self) -> None:
        """Copy shared configs to the project."""
        configs = self.get_shared_configs()
        for config in configs:
            success = self._config_manager.copy_file(config, ".")
            if success:
                self._logger.log(f"Copied config: {config}")
            else:
                error_msg = f"Failed to copy config: {config}"
                self._logger.log(error_msg)
                self._errors.append(error_msg)

    def _copy_justfile_modules(self) -> None:
        """Copy justfile modules to the project."""
        modules = self.get_justfile_modules()
        if not modules:
            return

        result = self._justfile_manager.copy_modules_with_result(modules)
        if result.success:
            self._logger.log(f"Copied justfile modules: {', '.join(modules)}")
        else:
            error_msg = f"Failed to copy justfile modules: {', '.join(modules)}"
            self._logger.log(error_msg)
            self._errors.append(error_msg)
            # Include any errors from the result
            self._errors.extend(result.errors)

    def _render_shared_templates(self) -> None:
        """Render shared templates to the project."""
        templates = self.get_shared_templates()
        for spec in templates:
            if spec.is_modular:
                result = self._template_manager.render_modular_script(
                    spec.template_name,
                    spec.modules,
                    spec.output_path,
                    extra_context=spec.extra_context,
                )
            else:
                result = self._template_manager.render_template(
                    spec.template_name,
                    spec.output_path,
                    extra_context=spec.extra_context,
                )

            if result.success:
                self._logger.log(f"Rendered template: {spec.template_name} -> {spec.output_path}")
            else:
                error_msg = f"Failed to render template: {spec.template_name}"
                self._logger.log(error_msg)
                self._errors.append(error_msg)
                self._errors.extend(result.errors)
