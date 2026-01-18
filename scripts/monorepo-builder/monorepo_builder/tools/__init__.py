"""Tool discovery and version management for monorepo-builder."""

from monorepo_builder.tools.discovery import (
    ToolDiscovery,
    ToolRequirement,
    ToolVersion,
)
from monorepo_builder.tools.requirements import (
    TemplateArgument,
    TemplateRequirements,
)

__all__ = [
    "TemplateArgument",
    "TemplateRequirements",
    "ToolDiscovery",
    "ToolRequirement",
    "ToolVersion",
]
