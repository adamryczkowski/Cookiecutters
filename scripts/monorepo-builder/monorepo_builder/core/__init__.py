"""Core module containing models, exceptions, and the main builder."""

from monorepo_builder.core.builder import (
    BuildProgress,
    BuildResult,
    BuildState,
    MonorepoBuilder,
)
from monorepo_builder.core.exceptions import (
    CircularDependencyError,
    GenerationError,
    InvalidConfigurationError,
    MonorepoBuilderError,
    MonorepoNotFoundError,
    SubprojectExistsError,
    TemplateNotFoundError,
)
from monorepo_builder.core.models import (
    EnvironmentConfig,
    EnvironmentMetadata,
    MonorepoConfig,
    MonorepoMetadata,
    ProjectMetadata,
    SubprojectConfig,
    TemplateInfo,
)

__all__ = [
    # Builder
    "MonorepoBuilder",
    "BuildResult",
    "BuildProgress",
    "BuildState",
    # Exceptions
    "MonorepoBuilderError",
    "TemplateNotFoundError",
    "InvalidConfigurationError",
    "CircularDependencyError",
    "SubprojectExistsError",
    "MonorepoNotFoundError",
    "GenerationError",
    # Models
    "SubprojectConfig",
    "MonorepoConfig",
    "EnvironmentConfig",
    "TemplateInfo",
    "ProjectMetadata",
    "MonorepoMetadata",
    "EnvironmentMetadata",
]
