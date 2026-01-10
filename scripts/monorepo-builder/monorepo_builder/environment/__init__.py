"""Environment tool detection and management for monorepo-builder.

This module provides functionality to detect, parse, and manage environment
tool configurations (Spack, mise, mamba) across subprojects in a monorepo.

Key components:
- EnvironmentTool: Enum of supported environment management tools
- EnvironmentRequirements: Dataclass representing detected requirements
- EnvironmentDetector: Detects environment tools from subproject directories
"""

from __future__ import annotations

from monorepo_builder.environment.detector import (
    EnvironmentDetector,
    EnvironmentRequirements,
    EnvironmentTool,
)

__all__ = [
    "EnvironmentDetector",
    "EnvironmentRequirements",
    "EnvironmentTool",
]
