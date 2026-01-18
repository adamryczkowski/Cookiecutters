"""Template requirements extraction.

This module provides functionality to extract cookiecutter arguments
and tool requirements from template metadata files.
"""

from __future__ import annotations

import json
import logging
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TemplateArgument:
    """A cookiecutter argument for a template."""

    name: str
    default_value: str | list[str] | bool
    description: str = ""
    is_private: bool = False

    @property
    def is_version_variable(self) -> bool:
        """Check if this is a version variable (e.g., _python_version)."""
        return self.name.startswith("_") and self.name.endswith("_version")

    @property
    def tool_name(self) -> str | None:
        """Extract tool name from version variable (e.g., _python_version -> python)."""
        if not self.is_version_variable:
            return None
        return self.name[1:-8]  # Remove _ prefix and _version suffix


class TemplateRequirements:
    """Extract requirements from template metadata."""

    def __init__(self, templates_dir: Path) -> None:
        """Initialize with templates directory.

        Args:
            templates_dir: Path to the directory containing template subdirectories
        """
        self.templates_dir = templates_dir

    def get_arguments(
        self,
        template_name: str,
        include_private: bool = False,
    ) -> list[TemplateArgument]:
        """Get cookiecutter arguments for a template.

        Args:
            template_name: Name of the template directory
            include_private: Include private variables (prefixed with _)

        Returns:
            List of TemplateArgument objects
        """
        template_path = self.templates_dir / template_name
        if not template_path.is_dir():
            return []

        cookiecutter_json = template_path / "cookiecutter.json"
        if not cookiecutter_json.exists():
            return []

        try:
            with open(cookiecutter_json) as f:
                config = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            logger.warning("Error reading cookiecutter.json for %s: %s", template_name, e)
            return []

        # Get descriptions from template-meta.toml if available
        descriptions = self.get_argument_descriptions(template_name)

        arguments: list[TemplateArgument] = []
        for name, default_value in config.items():
            is_private = name.startswith("_")

            if not include_private and is_private:
                continue

            # Get description from template-meta.toml or generate default
            description = descriptions.get(name, self._generate_description(name, default_value))

            arguments.append(
                TemplateArgument(
                    name=name,
                    default_value=default_value,
                    description=description,
                    is_private=is_private,
                )
            )

        return arguments

    def get_argument_descriptions(self, template_name: str) -> dict[str, str]:
        """Get descriptions for template arguments from template-meta.toml.

        Args:
            template_name: Name of the template directory

        Returns:
            Dictionary mapping argument names to descriptions
        """
        template_path = self.templates_dir / template_name
        template_meta = template_path / "template-meta.toml"

        if not template_meta.exists():
            return {}

        try:
            with open(template_meta, "rb") as f:
                meta = tomllib.load(f)
        except (tomllib.TOMLDecodeError, OSError) as e:
            logger.warning("Error reading template-meta.toml for %s: %s", template_name, e)
            return {}

        descriptions: dict[str, str] = {}

        # Look for [arguments] or [variables] section
        args_section = meta.get("arguments", meta.get("variables", {}))
        for arg_name, arg_config in args_section.items():
            if isinstance(arg_config, dict) and "description" in arg_config:
                descriptions[arg_name] = arg_config["description"]
            elif isinstance(arg_config, str):
                descriptions[arg_name] = arg_config

        # Also check [tools] section for version variable descriptions
        tools_section = meta.get("tools", {})
        for tool_name, tool_config in tools_section.items():
            version_var = f"_{tool_name}_version"
            if isinstance(tool_config, dict) and "description" in tool_config:
                descriptions[version_var] = tool_config["description"]

        return descriptions

    def _generate_description(self, name: str, default_value: Any) -> str:
        """Generate a default description for an argument.

        Args:
            name: Argument name
            default_value: Default value

        Returns:
            Generated description string
        """
        # Handle version variables
        if name.startswith("_") and name.endswith("_version"):
            tool_name = name[1:-8]
            return f"{tool_name.replace('_', ' ').title()} version"

        # Handle common patterns
        if name.endswith("_name"):
            return f"{name[:-5].replace('_', ' ').title()} name"
        if name.endswith("_email"):
            return "Email address"
        if name.endswith("_description"):
            return "Project description"
        if name.endswith("_slug"):
            return f"{name[:-5].replace('_', ' ').title()} slug (URL-safe identifier)"

        # Handle boolean-like values
        if isinstance(default_value, bool) or default_value in ("y", "n", "yes", "no"):
            return f"Whether to enable {name.replace('_', ' ')}"

        # Handle list values (choices)
        if isinstance(default_value, list):
            return f"Choose from: {', '.join(str(v) for v in default_value)}"

        # Default: humanize the variable name
        return name.replace("_", " ").title()

    def get_public_arguments(self, template_name: str) -> list[TemplateArgument]:
        """Get only public (non-private) cookiecutter arguments.

        Args:
            template_name: Name of the template directory

        Returns:
            List of public TemplateArgument objects
        """
        return self.get_arguments(template_name, include_private=False)

    def get_version_arguments(self, template_name: str) -> list[TemplateArgument]:
        """Get only version-related arguments (e.g., _python_version).

        Args:
            template_name: Name of the template directory

        Returns:
            List of version TemplateArgument objects
        """
        all_args = self.get_arguments(template_name, include_private=True)
        return [arg for arg in all_args if arg.is_version_variable]

    def template_exists(self, template_name: str) -> bool:
        """Check if a template exists.

        Args:
            template_name: Name of the template directory

        Returns:
            True if the template exists and has a cookiecutter.json
        """
        template_path = self.templates_dir / template_name
        return template_path.is_dir() and (template_path / "cookiecutter.json").exists()
