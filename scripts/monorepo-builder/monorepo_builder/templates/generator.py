"""Template generation using cookiecutter."""

from __future__ import annotations

import logging
import os
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

from cookiecutter.exceptions import (
    CookiecutterException,
    OutputDirExistsException,
    RepositoryNotFound,
    UndefinedVariableInTemplate,
)
from cookiecutter.main import cookiecutter

from monorepo_builder.core.exceptions import GenerationError, TemplateNotFoundError
from monorepo_builder.core.models import SubprojectConfig
from monorepo_builder.templates.discovery import TemplateDiscovery, TemplateInfo

logger = logging.getLogger(__name__)

# Environment variable that signals to template hooks that they're running
# in a monorepo context. Hooks should check for this and skip git init.
MONOREPO_BUILDER_ENV_VAR = "MONOREPO_BUILDER"

# Environment variable that tells template hooks where to find shared scripts.
# This is the root of the Cookiecutters repository.
COOKIECUTTER_REPO_ROOT_ENV_VAR = "COOKIECUTTER_REPO_ROOT"


@contextmanager
def monorepo_context(repo_root: Path | None = None) -> Iterator[None]:
    """Context manager that sets environment variables for monorepo generation.

    Sets MONOREPO_BUILDER=1 to signal to template hooks that they're running
    in a monorepo context and should skip git initialization.

    Optionally sets COOKIECUTTER_REPO_ROOT to tell template hooks where to
    find shared scripts and templates.

    Args:
        repo_root: Optional path to the Cookiecutters repository root.
                  If provided, sets COOKIECUTTER_REPO_ROOT environment variable.
    """
    old_monorepo_value = os.environ.get(MONOREPO_BUILDER_ENV_VAR)
    old_repo_root_value = os.environ.get(COOKIECUTTER_REPO_ROOT_ENV_VAR)

    os.environ[MONOREPO_BUILDER_ENV_VAR] = "1"
    if repo_root is not None:
        os.environ[COOKIECUTTER_REPO_ROOT_ENV_VAR] = str(repo_root)

    try:
        yield
    finally:
        # Restore MONOREPO_BUILDER
        if old_monorepo_value is None:
            os.environ.pop(MONOREPO_BUILDER_ENV_VAR, None)
        else:
            os.environ[MONOREPO_BUILDER_ENV_VAR] = old_monorepo_value

        # Restore COOKIECUTTER_REPO_ROOT
        if repo_root is not None:
            if old_repo_root_value is None:
                os.environ.pop(COOKIECUTTER_REPO_ROOT_ENV_VAR, None)
            else:
                os.environ[COOKIECUTTER_REPO_ROOT_ENV_VAR] = old_repo_root_value


@dataclass
class GenerationResult:
    """Result of a template generation operation.

    Attributes:
        success: Whether the generation succeeded
        output_path: Path to the generated project directory
        template_name: Name of the template that was used
        context: The context that was passed to cookiecutter
        error: Error message if generation failed
    """

    success: bool
    output_path: Path | None
    template_name: str
    context: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


class TemplateGenerator:
    """Generates projects from cookiecutter templates.

    This class wraps the cookiecutter library to provide a clean interface
    for generating projects from templates, with proper error handling
    and context management.

    Attributes:
        discovery: TemplateDiscovery instance for finding templates
    """

    def __init__(self, discovery: TemplateDiscovery | None = None) -> None:
        """Initialize the template generator.

        Args:
            discovery: Optional TemplateDiscovery instance. If not provided,
                a new instance will be created.
        """
        self.discovery = discovery or TemplateDiscovery()

    def generate(
        self,
        template: TemplateInfo | str,
        output_dir: Path,
        extra_context: dict[str, Any] | None = None,
        *,
        overwrite: bool = False,
        accept_hooks: bool = True,
        keep_on_failure: bool = False,
    ) -> GenerationResult:
        """Generate a project from a template.

        Args:
            template: TemplateInfo object or template name string
            output_dir: Directory where the project will be created
            extra_context: Additional context variables to pass to cookiecutter.
                These override the default values in cookiecutter.json.
            overwrite: If True, overwrite existing output directory
            accept_hooks: If True, run pre/post generation hooks
            keep_on_failure: If True, keep generated files even if generation fails

        Returns:
            GenerationResult with success status and output path

        Raises:
            TemplateNotFoundError: If the template cannot be found
            GenerationError: If template generation fails
        """
        # Resolve template info if string was passed
        template_info = self._resolve_template(template)

        # Prepare context
        context = self._prepare_context(template_info, extra_context)

        # Ensure output directory exists
        output_dir = Path(output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            "Generating project from template '%s' in '%s'",
            template_info.name,
            output_dir,
        )
        logger.debug("Using context: %s", context)

        try:
            # Call cookiecutter
            result_path = cookiecutter(
                template=str(template_info.path),
                output_dir=str(output_dir),
                no_input=True,  # We provide all context programmatically
                extra_context=context,
                overwrite_if_exists=overwrite,
                accept_hooks=accept_hooks,
                keep_project_on_failure=keep_on_failure,
            )

            result_path = Path(result_path)
            logger.info("Successfully generated project at '%s'", result_path)

            return GenerationResult(
                success=True,
                output_path=result_path,
                template_name=template_info.name,
                context=context,
            )

        except OutputDirExistsException:
            error_msg = "Output directory already exists. Use overwrite=True to replace it."
            logger.error(error_msg)
            return GenerationResult(
                success=False,
                output_path=None,
                template_name=template_info.name,
                context=context,
                error=error_msg,
            )

        except UndefinedVariableInTemplate as e:
            error_msg = f"Template has undefined variable: {e}"
            logger.error(error_msg)
            raise GenerationError(
                message=str(e),
                template_name=template_info.name,
                cause=e,
            ) from e

        except RepositoryNotFound as e:
            error_msg = f"Template repository not found: {e}"
            logger.error(error_msg)
            raise TemplateNotFoundError(
                template_name=template_info.name,
                available_templates=[t.name for t in self.discovery.discover_templates()],
            ) from e

        except CookiecutterException as e:
            error_msg = f"Cookiecutter error: {e}"
            logger.error(error_msg)
            raise GenerationError(
                message=str(e),
                template_name=template_info.name,
                cause=e,
            ) from e

        except OSError as e:
            error_msg = f"File system error during generation: {e}"
            logger.error(error_msg)
            raise GenerationError(
                message=str(e),
                template_name=template_info.name,
                cause=e,
            ) from e

    def generate_subproject(
        self,
        config: SubprojectConfig,
        monorepo_path: Path,
        *,
        overwrite: bool = False,
        accept_hooks: bool = True,
    ) -> GenerationResult:
        """Generate a subproject within a monorepo.

        This is a convenience method that generates a project from a template
        and places it at the configured path within the monorepo.

        The MONOREPO_BUILDER environment variable is set during generation
        to signal to template hooks that they should skip git initialization.
        The COOKIECUTTER_REPO_ROOT environment variable is also set to tell
        template hooks where to find shared scripts and templates.

        Args:
            config: SubprojectConfig with template and context information
            monorepo_path: Root path of the monorepo
            overwrite: If True, overwrite existing subproject directory
            accept_hooks: If True, run pre/post generation hooks

        Returns:
            GenerationResult with success status and output path

        Raises:
            TemplateNotFoundError: If the template cannot be found
            GenerationError: If template generation fails
        """
        # Get template info
        template_info = self._resolve_template(config.template)

        # Determine the output directory (parent of where project will be created)
        # Cookiecutter creates a subdirectory based on project_slug
        # We want the project at monorepo_path / config.path
        target_path = monorepo_path / config.path
        output_dir = target_path.parent

        # Build context from template defaults and config overrides
        context = self._build_subproject_context(config, template_info)

        logger.info(
            "Generating subproject '%s' from template '%s' at '%s'",
            config.name,
            config.template,
            target_path,
        )

        # Determine the Cookiecutters repository root from templates directory
        # templates_dir is the parent of individual template directories
        # repo_root is the parent of templates_dir
        repo_root = self.discovery.templates_dir.parent

        # Use monorepo_context to set environment variables:
        # - MONOREPO_BUILDER=1: signals to template hooks to skip git init
        # - COOKIECUTTER_REPO_ROOT: tells hooks where to find shared scripts
        with monorepo_context(repo_root=repo_root):
            result = self.generate(
                template=template_info,
                output_dir=output_dir,
                extra_context=context,
                overwrite=overwrite,
                accept_hooks=accept_hooks,
            )

        # Verify the output path matches expected location
        if result.success and result.output_path:
            if result.output_path.name != config.path.name:
                # The generated directory name doesn't match the expected path
                # This can happen if the project_slug differs from config.path
                logger.warning(
                    "Generated project at '%s' but expected '%s'. "
                    "Consider renaming or adjusting template context.",
                    result.output_path,
                    target_path,
                )

        return result

    def _resolve_template(self, template: TemplateInfo | str) -> TemplateInfo:
        """Resolve a template name or TemplateInfo to TemplateInfo.

        Args:
            template: Either a TemplateInfo object or a template name string

        Returns:
            TemplateInfo for the template

        Raises:
            TemplateNotFoundError: If template name cannot be resolved
        """
        if isinstance(template, TemplateInfo):
            return template

        template_info = self.discovery.get_template_info(template)
        if template_info is None:
            available = [t.name for t in self.discovery.discover_templates()]
            raise TemplateNotFoundError(
                template_name=template,
                available_templates=available,
            )

        return template_info

    def _prepare_context(
        self,
        template_info: TemplateInfo,
        extra_context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Prepare the context for template generation.

        Merges extra_context with any default overrides.

        Args:
            template_info: Template information
            extra_context: Additional context from caller

        Returns:
            Merged context dictionary
        """
        context: dict[str, Any] = {}

        # Add any extra context provided
        if extra_context:
            context.update(extra_context)

        return context

    def _build_subproject_context(
        self,
        config: SubprojectConfig,
        template_info: TemplateInfo,
    ) -> dict[str, Any]:
        """Build context for subproject generation.

        Creates context that ensures the generated project has the correct
        name and path within the monorepo.

        Args:
            config: Subproject configuration
            template_info: Template information

        Returns:
            Context dictionary for cookiecutter
        """
        context: dict[str, Any] = {}

        # Start with any template_context from config
        context.update(config.template_context)

        # Determine the primary slug/name variable for this template
        # Different templates use different variable names
        slug_candidates = [
            "_project_slug",  # simple-python-1, mcp-server-python
            "project_slug",  # bash
            "project_name",  # various templates
        ]

        # Find which variable the template uses for the output directory name
        template_vars = template_info.variables
        for candidate in slug_candidates:
            if candidate in template_vars and candidate not in context:
                # Set the slug to match the desired path name
                context[candidate] = config.path.name
                break

        return context

    def get_template_variables(self, template: TemplateInfo | str) -> dict[str, Any]:
        """Get the variables defined in a template's cookiecutter.json.

        Args:
            template: TemplateInfo object or template name string

        Returns:
            Dictionary of variable names to their default values

        Raises:
            TemplateNotFoundError: If template cannot be found
        """
        template_info = self._resolve_template(template)
        return dict(template_info.variables)

    def get_required_variables(self, template: TemplateInfo | str) -> list[str]:
        """Get the list of variables that should be provided for a template.

        This returns variables that don't have computed defaults (i.e., don't
        reference other cookiecutter variables in their default value).

        Args:
            template: TemplateInfo object or template name string

        Returns:
            List of variable names that should be provided

        Raises:
            TemplateNotFoundError: If template cannot be found
        """
        template_info = self._resolve_template(template)
        required: list[str] = []

        for name, default in template_info.variables.items():
            # Skip private variables (start with _)
            if name.startswith("_"):
                continue

            # Check if default references other variables
            if isinstance(default, str) and "{{" in default and "cookiecutter." in default:
                # This is a computed variable, skip it
                continue

            required.append(name)

        return required
