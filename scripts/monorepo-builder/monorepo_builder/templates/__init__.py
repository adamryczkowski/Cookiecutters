"""Templates module for template discovery and generation."""

from monorepo_builder.templates.discovery import (
    TemplateCategory,
    TemplateDiscovery,
    TemplateInfo,
)
from monorepo_builder.templates.generator import (
    GenerationResult,
    TemplateGenerator,
)

__all__ = [
    "GenerationResult",
    "TemplateCategory",
    "TemplateDiscovery",
    "TemplateGenerator",
    "TemplateInfo",
]
