"""Base class for post-generation hooks.

Provides common infrastructure for copying shared scripts,
rendering shared templates, and setting up justfile modules.
"""

from __future__ import annotations

import os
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


@dataclass
class TemplateSpec:
    """Specification for rendering a shared template.

    Attributes:
        template_name: Name of template (e.g., "spack-ensure", "ensure-environment.sh.j2")
        output_path: Relative path within project for output file
        modules: Validation modules for modular templates (e.g., ["python", "cpp-toolchain"])
        extra_context: Additional context variables for template rendering
    """

    template_name: str
    output_path: str
    modules: list[str] = field(default_factory=list)
    extra_context: dict[str, Any] = field(default_factory=dict)

    @property
    def is_modular(self) -> bool:
        """Return True if this template uses modular composition."""
        return len(self.modules) > 0


class BasePostGenHook(ABC):
    """Base class for post-generation hooks.

    Provides common infrastructure for copying shared scripts,
    rendering shared templates, and setting up justfile modules.

    Subclasses must implement the abstract methods to specify
    which resources to copy/render for their template.
    """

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

    @abstractmethod
    def get_shared_scripts(self) -> list[str]:
        """Return list of shared scripts to copy.

        Returns:
            List of script names from shared-scripts directory.
            Example: ["check-remote-ahead.sh", "run-in-env.sh"]
        """
        ...

    @abstractmethod
    def get_shared_configs(self) -> list[str]:
        """Return list of shared configs to copy.

        Returns:
            List of config names from shared-configs directory.
            Example: ["poetry.toml"]
        """
        ...

    @abstractmethod
    def get_shared_templates(self) -> list[TemplateSpec]:
        """Return list of shared templates to render.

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
        ...

    @abstractmethod
    def get_justfile_modules(self) -> list[str]:
        """Return list of justfile modules to copy.

        Returns:
            List of module names (without .just extension).
            Example: ["common", "prek-hooks", "spack-env", "python-poetry"]
        """
        ...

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

    def run(self, skip_shared_scripts: bool = False) -> int:
        """Execute the post-generation hook.

        Args:
            skip_shared_scripts: If True, skip copying shared scripts.
                                Used in monorepo context where monorepo-builder
                                handles shared scripts at the root level.

        Returns:
            0 on success, non-zero on failure
        """
        self._errors = []

        # Copy shared scripts (unless skipped)
        if not skip_shared_scripts:
            self._copy_shared_scripts()

        # Copy shared configs
        self._copy_shared_configs()

        # Copy justfile modules
        self._copy_justfile_modules()

        # Render shared templates
        self._render_shared_templates()

        # Write log
        self._logger.write()

        # Return non-zero if any errors occurred
        if self._errors:
            return 1
        return 0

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

        success = self._justfile_manager.copy_modules(modules)
        if success:
            self._logger.log(f"Copied justfile modules: {', '.join(modules)}")
        else:
            error_msg = f"Failed to copy justfile modules: {', '.join(modules)}"
            self._logger.log(error_msg)
            self._errors.append(error_msg)
            # Include any errors from the manager
            if self._justfile_manager.errors:
                self._errors.extend(self._justfile_manager.errors)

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
