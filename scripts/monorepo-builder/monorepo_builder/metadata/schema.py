"""Schema definitions for .monorepo.yaml file.

This module provides the schema for the .monorepo.yaml metadata file
that tracks monorepo configuration and subproject information.

The actual Pydantic models are defined in core.models and re-exported here
for convenience and to maintain the module structure from the design document.
"""

from __future__ import annotations

from monorepo_builder.core.models import (
    EnvironmentMetadata,
    MonorepoMetadata,
    ProjectMetadata,
)

# Re-export the schema models for convenience
__all__ = [
    "MonorepoMetadata",
    "ProjectMetadata",
    "EnvironmentMetadata",
]

# Schema version constant
SCHEMA_VERSION = "1.0"

# Default file name for monorepo metadata
MONOREPO_METADATA_FILENAME = ".monorepo.yaml"
