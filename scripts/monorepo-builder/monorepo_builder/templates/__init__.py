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
    DependencyFormat,
    TemplateCategory,
    TemplateDiscovery,
    TemplateInfo,
    TemplateMetadata,
)
from monorepo_builder.templates.generator import (
    GenerationResult,
    TemplateGenerator,
)
from monorepo_builder.templates.validation import (
    RECOMMENDED_JUSTFILE_ACTIONS,
    REQUIRED_JUSTFILE_ACTIONS,
    TemplateValidator,
    ValidationIssue,
    ValidationResult,
    validate_templates,
)

__all__ = [
    "AdapterRegistry",
    "CppTemplateAdapter",
    "DependencyFormat",
    "DocumentationTemplateAdapter",
    "GenerationResult",
    "MixedTemplateAdapter",
    "MobileTemplateAdapter",
    "PresentationTemplateAdapter",
    "PythonTemplateAdapter",
    "RECOMMENDED_JUSTFILE_ACTIONS",
    "REQUIRED_JUSTFILE_ACTIONS",
    "ShellTemplateAdapter",
    "TemplateAdapter",
    "TemplateCategory",
    "TemplateDiscovery",
    "TemplateGenerator",
    "TemplateInfo",
    "TemplateMetadata",
    "TemplateValidator",
    "ValidationIssue",
    "ValidationResult",
    "get_adapter_for_category",
    "get_adapter_for_template",
    "validate_templates",
]
