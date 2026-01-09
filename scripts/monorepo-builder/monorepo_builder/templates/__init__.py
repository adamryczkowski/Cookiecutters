"""Templates module for template discovery, generation, and adaptation."""

from monorepo_builder.templates.adapters import (
    AdapterRegistry,
    CppTemplateAdapter,
    DocumentationTemplateAdapter,
    MixedTemplateAdapter,
    MobileTemplateAdapter,
    PresentationTemplateAdapter,
    PythonTemplateAdapter,
    ShellTemplateAdapter,
    TemplateAdapter,
    get_adapter_for_category,
    get_adapter_for_template,
)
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
    "AdapterRegistry",
    "CppTemplateAdapter",
    "DocumentationTemplateAdapter",
    "GenerationResult",
    "MixedTemplateAdapter",
    "MobileTemplateAdapter",
    "PresentationTemplateAdapter",
    "PythonTemplateAdapter",
    "ShellTemplateAdapter",
    "TemplateAdapter",
    "TemplateCategory",
    "TemplateDiscovery",
    "TemplateGenerator",
    "TemplateInfo",
    "get_adapter_for_category",
    "get_adapter_for_template",
]
