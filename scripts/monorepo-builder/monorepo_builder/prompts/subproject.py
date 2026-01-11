"""Subproject configuration interactive prompts."""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING, Any

import questionary
from questionary import Choice
from rich.console import Console

from monorepo_builder.core.models import SubprojectConfig
from monorepo_builder.prompts.validators import (
    validate_unique_name,
)

if TYPE_CHECKING:
    from monorepo_builder.templates.discovery import TemplateInfo

logger = logging.getLogger(__name__)


def _get_git_config(key: str) -> str | None:
    """Get a value from git configuration.

    Args:
        key: Git config key (e.g., "user.name", "user.email").

    Returns:
        The config value, or None if not found or git is not available.
    """
    try:
        result = subprocess.run(
            ["git", "config", "--get", key],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except FileNotFoundError:
        logger.debug("Git not found, cannot read config")
    except Exception as e:  # noqa: BLE001
        logger.debug("Failed to read git config %s: %s", key, e)
    return None


def get_git_user_defaults() -> dict[str, str]:
    """Get user defaults from git configuration.

    Returns:
        Dictionary with 'author_name' and 'author_email' keys if available.
    """
    defaults: dict[str, str] = {}

    name = _get_git_config("user.name")
    if name:
        defaults["author_name"] = name

    email = _get_git_config("user.email")
    if email:
        defaults["author_email"] = email

    return defaults


class SubprojectPrompter:
    """Handles interactive prompts for subproject configuration.

    This class provides methods to interactively prompt users for
    subproject configuration including template selection, naming,
    and template-specific context variables.

    Attributes:
        console: Rich console for styled output.
        existing_names: Set of subproject names already in use.
    """

    def __init__(
        self,
        console: Console | None = None,
        existing_names: set[str] | None = None,
    ) -> None:
        """Initialize the prompter.

        Args:
            console: Optional Rich console for output.
            existing_names: Set of names already used by other subprojects.
        """
        self.console = console or Console()
        self.existing_names: set[str] = existing_names or set()

    def prompt_template_selection(
        self,
        available_templates: list[TemplateInfo],
    ) -> TemplateInfo:
        """Prompt user to select a template.

        Args:
            available_templates: List of available templates to choose from.

        Returns:
            The selected TemplateInfo.

        Raises:
            KeyboardInterrupt: If the user cancels the prompt.
            ValueError: If no templates are available.
        """
        if not available_templates:
            msg = "No templates available for selection"
            raise ValueError(msg)

        # Create choices with descriptions
        choices = [
            Choice(
                title=f"{t.name} - {t.description}",
                value=t,
            )
            for t in available_templates
        ]

        result = questionary.select(
            "Select a template for the subproject:",
            choices=choices,
            instruction="(use arrow keys to navigate, Enter to select)",
        ).ask()

        if result is None:
            raise KeyboardInterrupt("User cancelled the prompt")

        return result

    def prompt_subproject_name(
        self,
        default: str = "",
        template_name: str | None = None,
    ) -> str:
        """Prompt for the subproject name.

        Args:
            default: Default name to suggest.
            template_name: Optional template name to derive default from.

        Returns:
            The validated subproject name.

        Raises:
            KeyboardInterrupt: If the user cancels the prompt.
        """
        # Generate a default name from template if not provided
        if not default and template_name:
            # Convert template name to a suitable subproject name
            base_name = template_name.replace("-", "_").split("_")[0]
            default = base_name

            # Ensure uniqueness
            counter = 1
            candidate = default
            while candidate in self.existing_names:
                candidate = f"{default}_{counter}"
                counter += 1
            default = candidate

        # Use unique name validator
        validator = validate_unique_name(self.existing_names)

        result = questionary.text(
            "What is the name of this subproject?",
            default=default,
            validate=validator,
            instruction="(lowercase, letters/numbers/hyphens/underscores)",
        ).ask()

        if result is None:
            raise KeyboardInterrupt("User cancelled the prompt")

        return result

    def prompt_subproject_path(
        self,
        default: str = "",
        subproject_name: str | None = None,
    ) -> Path:
        """Prompt for the subproject path within the monorepo.

        Args:
            default: Default path to suggest.
            subproject_name: Optional name to derive default path from.

        Returns:
            The relative path for the subproject.

        Raises:
            KeyboardInterrupt: If the user cancels the prompt.
        """
        if not default and subproject_name:
            default = subproject_name

        result = questionary.text(
            "What is the relative path for this subproject?",
            default=default,
            validate=lambda x: bool(x.strip()) or "Path cannot be empty",
            instruction="(relative to monorepo root)",
        ).ask()

        if result is None:
            raise KeyboardInterrupt("User cancelled the prompt")

        return Path(result)

    def prompt_template_context(
        self,
        template: TemplateInfo,
    ) -> dict[str, Any]:
        """Prompt for template-specific context variables.

        This method prompts the user for values of public (non-private)
        template variables that don't have obvious defaults.

        For author_name and author_email, defaults are read from git config
        to provide sane defaults matching standalone project instantiation.

        Args:
            template: The template to prompt context for.

        Returns:
            Dictionary of context variable values.

        Raises:
            KeyboardInterrupt: If the user cancels any prompt.
        """
        context: dict[str, Any] = {}

        # Get public variables (those not starting with _)
        public_vars = {
            k: v for k, v in template.variables.items() if not k.startswith("_")
        }

        if not public_vars:
            return context

        # Get git user defaults for author fields
        git_defaults = get_git_user_defaults()

        self.console.print()
        self.console.print(
            f"[dim]Configure template variables for {template.name}:[/dim]"
        )

        for var_name, default_value in public_vars.items():
            # Skip certain common variables that will be set automatically
            if var_name in ("project_name", "project_slug", "package_name"):
                continue

            # Use git config defaults for author fields if available
            effective_default = default_value
            if var_name in git_defaults:
                effective_default = git_defaults[var_name]

            # Handle different types of defaults
            if isinstance(default_value, list):
                # Choice from a list
                result = questionary.select(
                    f"{var_name}:",
                    choices=default_value,
                    default=default_value[0] if default_value else None,
                ).ask()
            elif isinstance(default_value, bool):
                # Boolean confirmation
                result = questionary.confirm(
                    f"{var_name}?",
                    default=default_value,
                ).ask()
            else:
                # Text input - use effective_default which may come from git config
                result = questionary.text(
                    f"{var_name}:",
                    default=str(effective_default) if effective_default else "",
                ).ask()

            if result is None:
                raise KeyboardInterrupt("User cancelled the prompt")

            context[var_name] = result

        return context

    def prompt_add_another(self) -> bool:
        """Ask if the user wants to add another subproject.

        Returns:
            True if the user wants to add another, False otherwise.

        Raises:
            KeyboardInterrupt: If the user cancels the prompt.
        """
        result = questionary.confirm(
            "Add another subproject?",
            default=True,
        ).ask()

        if result is None:
            raise KeyboardInterrupt("User cancelled the prompt")

        return result

    def prompt_subproject_config(
        self,
        available_templates: list[TemplateInfo],
        monorepo_path: Path | None = None,
    ) -> SubprojectConfig:
        """Prompt for complete subproject configuration.

        This is a convenience method that prompts for all subproject
        configuration in sequence, including interactive version selection
        for template-specific tools (Python, GCC, Node.js, etc.).

        The version selection provides the same experience as using
        `just apply-the-template` for standalone projects.

        Args:
            available_templates: List of available templates.
            monorepo_path: Optional path to the monorepo root.

        Returns:
            SubprojectConfig with the user's choices.

        Raises:
            KeyboardInterrupt: If the user cancels any prompt.
        """
        self.console.print()
        self.console.print("[bold blue]Subproject Configuration[/bold blue]")
        self.console.print()

        # Select template
        template = self.prompt_template_selection(available_templates)

        # Get subproject name
        name = self.prompt_subproject_name(template_name=template.name)

        # Add to existing names to prevent duplicates
        self.existing_names.add(name)

        # Get subproject path
        path = self.prompt_subproject_path(subproject_name=name)

        # Get template context (public variables like description, author, etc.)
        template_context = self.prompt_template_context(template)

        # Prompt for template-specific version selections
        # This provides the same experience as `just apply-the-template`
        version_context = self.prompt_version_selections(template)
        template_context.update(version_context)

        return SubprojectConfig(
            name=name,
            template=template.name,
            path=path,
            dependencies=[],  # Dependencies are handled separately
            template_context=template_context,
        )

    def prompt_version_selections(
        self,
        template: TemplateInfo,
    ) -> dict[str, Any]:
        """Prompt for template-specific tool version selections.

        This method provides interactive version selection dialogs for
        template-specific tools (Python, GCC, LLVM, Node.js, etc.),
        matching the experience of `just apply-the-template`.

        Args:
            template: The template to prompt version selections for.

        Returns:
            Dictionary of template context variables for tool versions.
            These are private variables (prefixed with _) like _python_version.

        Raises:
            KeyboardInterrupt: If the user cancels any prompt.
        """
        from monorepo_builder.prompts.version_selection import (
            VersionSelectionPrompter,
        )

        # Create the version selection prompter
        version_prompter = VersionSelectionPrompter(console=self.console)

        # Prompt for all version selections required by this template
        selections = version_prompter.prompt_for_template(template)

        # Convert selections to template context variables
        return selections.to_template_context()

    def prompt_multiple_subprojects(
        self,
        available_templates: list[TemplateInfo],
        monorepo_path: Path | None = None,
        min_subprojects: int = 1,
    ) -> list[SubprojectConfig]:
        """Prompt for multiple subproject configurations.

        Args:
            available_templates: List of available templates.
            monorepo_path: Optional path to the monorepo root.
            min_subprojects: Minimum number of subprojects required.

        Returns:
            List of SubprojectConfig objects.

        Raises:
            KeyboardInterrupt: If the user cancels any prompt.
        """
        subprojects: list[SubprojectConfig] = []

        while True:
            config = self.prompt_subproject_config(
                available_templates=available_templates,
                monorepo_path=monorepo_path,
            )
            subprojects.append(config)

            # Show summary
            self.console.print()
            self.console.print(
                f"[green]✓[/green] Added subproject: [bold]{config.name}[/bold] "
                f"(template: {config.template})"
            )

            # Check if we need more subprojects
            if len(subprojects) < min_subprojects:
                self.console.print(
                    f"[dim]({min_subprojects - len(subprojects)} more required)[/dim]"
                )
                continue

            # Ask if user wants to add more
            if not self.prompt_add_another():
                break

        return subprojects

    def display_subprojects_summary(
        self,
        subprojects: list[SubprojectConfig],
    ) -> None:
        """Display a summary of configured subprojects.

        Args:
            subprojects: List of subproject configurations.
        """
        self.console.print()
        self.console.print("[bold]Configured Subprojects:[/bold]")

        for i, sp in enumerate(subprojects, 1):
            self.console.print(f"  {i}. [green]{sp.name}[/green]")
            self.console.print(f"     Template: {sp.template}")
            self.console.print(f"     Path: {sp.path}")
            if sp.dependencies:
                deps = ", ".join(sp.dependencies)
                self.console.print(f"     Dependencies: {deps}")
