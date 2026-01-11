"""Environment tool detection and management for monorepo-builder.

This module provides functionality to detect, parse, and manage environment
tool configurations (Spack, mise, mamba) across subprojects in a monorepo.

Key components:
- EnvironmentTool: Enum of supported environment management tools
- EnvironmentRequirements: Dataclass representing detected requirements
- EnvironmentDetector: Detects environment tools from subproject directories
- MonorepoEnvironmentInference: Infers environment state from root config files
- MonorepoEnvironmentState: Current state of environment tools in a monorepo
- EnvironmentRemover: Removes environment contributions when subprojects are deleted
- RemovalResult: Result of removing a subproject's environment contributions
- EnvironmentCompatibilityChecker: Checks compatibility when adding subprojects
- EnvironmentConfigGenerator: Generates minimal config files for new tools
- EnvironmentToolConflict: Represents conflicts when adding new environment tools
"""

from __future__ import annotations

from monorepo_builder.environment.config_generator import (
    EnvironmentCompatibilityChecker,
    EnvironmentConfigGenerator,
    EnvironmentToolConflict,
)
from monorepo_builder.environment.detector import (
    EnvironmentDetector,
    EnvironmentRequirements,
    EnvironmentTool,
)
from monorepo_builder.environment.inference import (
    MonorepoEnvironmentInference,
    MonorepoEnvironmentState,
)
from monorepo_builder.environment.remover import (
    EnvironmentRemover,
    RemovalResult,
)

__all__ = [
    "EnvironmentCompatibilityChecker",
    "EnvironmentConfigGenerator",
    "EnvironmentDetector",
    "EnvironmentRemover",
    "EnvironmentRequirements",
    "EnvironmentTool",
    "EnvironmentToolConflict",
    "MonorepoEnvironmentInference",
    "MonorepoEnvironmentState",
    "RemovalResult",
]
