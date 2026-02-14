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
    COOKIECUTTER_REPO_ROOT_ENV_VAR,
    MONOREPO_BUILDER_ENV_VAR,
    GenerationResult,
    TemplateGenerator,
    monorepo_context,
)
from monorepo_builder.templates.source_detector import (
    FALLBACK_TEMPLATES_PATH,
    TemplateSourceDetector,
    TemplateSourceError,
)
from monorepo_builder.templates.source_resolver import TemplateSourceResolver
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
    "COOKIECUTTER_REPO_ROOT_ENV_VAR",
    "CppTemplateAdapter",
    "DependencyFormat",
    "DocumentationTemplateAdapter",
    "FALLBACK_TEMPLATES_PATH",
    "GenerationResult",
    "MixedTemplateAdapter",
    "MobileTemplateAdapter",
    "MONOREPO_BUILDER_ENV_VAR",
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
    "TemplateSourceDetector",
    "TemplateSourceError",
    "TemplateSourceResolver",
    "TemplateValidator",
    "ValidationIssue",
    "ValidationResult",
    "get_adapter_for_category",
    "get_adapter_for_template",
    "monorepo_context",
    "validate_templates",
]
