"""Manage parameterized Jinja2 templates for generated projects."""

from __future__ import annotations

import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar

from jinja2 import Environment, FileSystemLoader, TemplateNotFound

from cookiecutter_hooks.modular_script_composer import ModularScriptComposer
from cookiecutter_hooks.template_context import TemplateContextBuilder, get_default_templates_dir


@dataclass
class TemplateInfo:
    """Metadata about a shared template."""

    description: str
    output_executable: bool
    required_context: list[str]
    optional_context: list[str] = field(default_factory=list)
    is_modular: bool = False


@dataclass
class RenderResult:
    """Result of template rendering operation."""

    output_path: Path | None
    content: str
    errors: list[str] = field(default_factory=list)

    @property
    def success(self) -> bool:
        """True if rendering succeeded without errors."""
        return len(self.errors) == 0 and self.output_path is not None


class SharedTemplateManager:
    """Manages parameterized Jinja2 templates for generated projects.

    Renders templates from shared-templates directory using context
    built from cookiecutter variables and template metadata.
    """

    AVAILABLE_TEMPLATES: ClassVar[dict[str, TemplateInfo]] = {
        "spack-ensure": TemplateInfo(
            description="Spack environment setup (modular)",
            output_executable=True,
            required_context=["toolchain"],
            is_modular=True,
        ),
        "ensure-environment.sh.j2": TemplateInfo(
            description="Environment activation",
            output_executable=True,
            required_context=["package_managers"],
        ),
        "spack.yaml.j2": TemplateInfo(
            description="Spack environment spec",
            output_executable=False,
            required_context=["toolchain"],
            optional_context=["specs"],
        ),
        "environment.yml.j2": TemplateInfo(
            description="Conda environment",
            output_executable=False,
            required_context=[],
            optional_context=["package_name", "python_version", "channels", "dependencies"],
        ),
    }

    def __init__(
        self,
        project_root: Path,
        templates_source: Path | None = None,
        cookiecutter_context: dict[str, Any] | None = None,
    ) -> None:
        """Initialize with project root and rendering context.

        Args:
            project_root: Root directory of generated project
            templates_source: Override default templates location
            cookiecutter_context: Cookiecutter variables for template rendering
        """
        self._project_root = project_root
        self._templates_source = templates_source or self._get_default_source()
        self._cookiecutter_context = cookiecutter_context or {}
        self._composer = ModularScriptComposer(self._templates_source)
        self._context_builder = TemplateContextBuilder(project_root)
        self._env = self._create_jinja_env()
        self._rendered_files: list[Path] = []
        self._errors: list[str] = []

    def _get_default_source(self) -> Path:
        """Return the default templates source directory."""
        return get_default_templates_dir()

    def _create_jinja_env(self) -> Environment:
        """Create a Jinja2 environment with the templates directory."""
        return Environment(
            loader=FileSystemLoader(str(self._templates_source)),
            keep_trailing_newline=True,
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def get_available_templates(self) -> dict[str, TemplateInfo]:
        """Return dict of available templates and their metadata."""
        return self.AVAILABLE_TEMPLATES.copy()

    def render_template(
        self,
        template_name: str,
        output_path: str,
        extra_context: dict[str, Any] | None = None,
    ) -> RenderResult:
        """Render a template with context to output path.

        The context includes:
        - cookiecutter: Dict of cookiecutter variables (from hook)
        - toolchain: Toolchain configuration (from template-meta.toml)
        - Any extra_context provided

        Args:
            template_name: Name of template (e.g., "ensure-environment.sh.j2")
            output_path: Relative path within project_root
            extra_context: Additional context to merge

        Returns:
            RenderResult with output path and any errors
        """
        errors: list[str] = []

        # Check if template exists
        if template_name not in self.AVAILABLE_TEMPLATES:
            errors.append(f"Unknown template: {template_name}")
            return RenderResult(output_path=None, content="", errors=errors)

        template_info = self.AVAILABLE_TEMPLATES[template_name]

        # Modular templates use a different rendering path
        if template_info.is_modular:
            errors.append(
                f"Template '{template_name}' is modular. Use render_modular_script() instead."
            )
            return RenderResult(output_path=None, content="", errors=errors)

        # Build context
        context = self._build_context(extra_context)

        # Validate required context
        for required in template_info.required_context:
            if required not in context:
                errors.append(f"Missing required context: {required}")

        if errors:
            return RenderResult(output_path=None, content="", errors=errors)

        # Render template
        try:
            template = self._env.get_template(template_name)
            content = template.render(**context)
        except TemplateNotFound as e:
            errors.append(f"Template file not found: {e}")
            return RenderResult(output_path=None, content="", errors=errors)
        except Exception as e:
            errors.append(f"Template rendering error: {e}")
            return RenderResult(output_path=None, content="", errors=errors)

        # Write to output path
        full_output_path = self._project_root / output_path
        try:
            full_output_path.parent.mkdir(parents=True, exist_ok=True)
            full_output_path.write_text(content)

            # Make executable if needed
            if template_info.output_executable:
                self._make_executable(full_output_path)

            self._rendered_files.append(full_output_path)
        except OSError as e:
            errors.append(f"Failed to write output: {e}")
            return RenderResult(output_path=None, content=content, errors=errors)

        return RenderResult(output_path=full_output_path, content=content, errors=errors)

    def render_modular_script(
        self,
        script_name: str,
        validation_modules: list[str],
        output_path: str,
        extra_context: dict[str, Any] | None = None,
    ) -> RenderResult:
        """Render a modular script by composing base + validation modules.

        For spack-ensure.sh, this composes:
        - spack-ensure/base.sh.j2 (always included)
        - spack-ensure/python-validation.sh.j2 (if in validation_modules)
        - spack-ensure/cpp-validation.sh.j2 (if in validation_modules)

        Args:
            script_name: Base name of modular script (e.g., "spack-ensure")
            validation_modules: List of validation modules to include
                               (from Toolchain.validation_modules)
            output_path: Relative path within project_root
            extra_context: Additional context to merge

        Returns:
            RenderResult with output path and any errors
        """
        errors: list[str] = []

        # Check if this is a known modular template
        if script_name not in self.AVAILABLE_TEMPLATES:
            errors.append(f"Unknown modular script: {script_name}")
            return RenderResult(output_path=None, content="", errors=errors)

        template_info = self.AVAILABLE_TEMPLATES[script_name]
        if not template_info.is_modular:
            errors.append(
                f"Template '{script_name}' is not modular. Use render_template() instead."
            )
            return RenderResult(output_path=None, content="", errors=errors)

        # Build context
        context = self._build_context(extra_context)

        # Compose the script
        try:
            content = self._composer.compose(script_name, validation_modules, context)
        except ValueError as e:
            errors.append(f"Composition error: {e}")
            return RenderResult(output_path=None, content="", errors=errors)
        except Exception as e:
            errors.append(f"Unexpected error during composition: {e}")
            return RenderResult(output_path=None, content="", errors=errors)

        # Write to output path
        full_output_path = self._project_root / output_path
        try:
            full_output_path.parent.mkdir(parents=True, exist_ok=True)
            full_output_path.write_text(content)

            # Modular scripts are always executable
            self._make_executable(full_output_path)

            self._rendered_files.append(full_output_path)
        except OSError as e:
            errors.append(f"Failed to write output: {e}")
            return RenderResult(output_path=None, content=content, errors=errors)

        return RenderResult(output_path=full_output_path, content=content, errors=errors)

    def _build_context(
        self,
        extra_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Build rendering context from all sources.

        Merges:
        1. context_builder output (toolchain, package_managers, etc.)
        2. cookiecutter context (from hook initialization)
        3. extra_context (from caller)
        """
        # Start with context builder output
        context = self._context_builder.build()

        # Add cookiecutter context
        if self._cookiecutter_context:
            context["cookiecutter"] = self._cookiecutter_context

        # Merge extra context
        if extra_context:
            context.update(extra_context)

        return context

    def configure_from_template_meta(self, meta_path: Path) -> None:
        """Configure context builder from template-meta.toml."""
        self._context_builder = self._context_builder.from_template_meta(meta_path)

    def configure_cookiecutter_context(self, context: dict[str, Any]) -> None:
        """Update cookiecutter context."""
        self._cookiecutter_context = context.copy()
        self._context_builder = self._context_builder.from_cookiecutter_context(context)

    @staticmethod
    def _make_executable(path: Path) -> None:
        """Make a file executable."""
        current_mode = path.stat().st_mode
        path.chmod(current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    @property
    def rendered_files(self) -> list[Path]:
        """Return list of files that were rendered."""
        return self._rendered_files.copy()

    @property
    def errors(self) -> list[str]:
        """Return list of errors encountered."""
        return self._errors.copy()
