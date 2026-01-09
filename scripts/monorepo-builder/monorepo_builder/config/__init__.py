"""Configuration file processors for monorepo-builder.

This module provides processors for manipulating various configuration
file formats while preserving comments and formatting:

- YAMLProcessor: YAML files with comment preservation
- TOMLProcessor: TOML files with comment preservation
- JustfileProcessor: Justfile manipulation for module integration
- GitignoreProcessor: .gitignore file manipulation
"""

from monorepo_builder.config.gitignore_processor import GitignoreProcessor
from monorepo_builder.config.justfile_processor import JustfileProcessor
from monorepo_builder.config.toml_processor import TOMLProcessor
from monorepo_builder.config.yaml_processor import YAMLProcessor

__all__ = [
    "YAMLProcessor",
    "TOMLProcessor",
    "JustfileProcessor",
    "GitignoreProcessor",
]
