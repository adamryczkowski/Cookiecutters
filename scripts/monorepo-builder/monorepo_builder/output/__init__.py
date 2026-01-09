"""Output module for generating root-level monorepo files.

This module provides generators for creating root-level files
in a monorepo, including the root justfile, pre-commit config,
README, and shared recipes.
"""

from __future__ import annotations

from monorepo_builder.output.readme import ReadmeGenerator
from monorepo_builder.output.root_files import RootFileGenerator
from monorepo_builder.output.shared_recipes import SharedRecipesGenerator

__all__ = [
    "ReadmeGenerator",
    "RootFileGenerator",
    "SharedRecipesGenerator",
]
