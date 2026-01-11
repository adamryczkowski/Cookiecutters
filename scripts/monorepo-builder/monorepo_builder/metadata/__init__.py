"""Metadata module for .monorepo.yaml file handling.

This module provides functionality for reading, writing, and managing
the .monorepo.yaml metadata file that tracks monorepo configuration.
"""

from monorepo_builder.metadata.reader import MetadataReader
from monorepo_builder.metadata.schema import (
    MONOREPO_METADATA_FILENAME,
    SCHEMA_VERSION,
    EnvironmentMetadata,
    MonorepoMetadata,
    ProjectMetadata,
    TemplateSourceConfig,
)
from monorepo_builder.metadata.writer import MetadataWriter

__all__ = [
    # Reader and Writer
    "MetadataReader",
    "MetadataWriter",
    # Schema models (re-exported for convenience)
    "MonorepoMetadata",
    "ProjectMetadata",
    "EnvironmentMetadata",
    "TemplateSourceConfig",
    # Constants
    "SCHEMA_VERSION",
    "MONOREPO_METADATA_FILENAME",
]
