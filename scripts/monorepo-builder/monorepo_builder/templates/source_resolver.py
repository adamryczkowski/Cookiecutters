"""Template source resolution for add-subproject functionality.

This module provides functionality to resolve template source configurations
to local paths, handling both local directories and remote Git repositories.

The resolver integrates with Cookiecutter's repository module for Git cloning,
providing a unified interface for template source resolution.
"""

from __future__ import annotations

import logging
from pathlib import Path

from cookiecutter.exceptions import RepositoryNotFound
from cookiecutter.repository import determine_repo_dir

from monorepo_builder.core.exceptions import TemplateSourceError
from monorepo_builder.core.models import TemplateSourceConfig

logger = logging.getLogger(__name__)

# Default cache directory for cloned repositories
DEFAULT_CACHE_DIR = Path.home() / ".cache" / "monorepo-builder"

__all__ = ["TemplateSourceResolver"]


class TemplateSourceResolver:
    """Resolves template sources to local paths.

    This class handles resolution of template source configurations to local
    filesystem paths. It supports:

    - Local paths: Validates existence and returns the path
    - Git/GitHub URLs: Clones the repository using Cookiecutter's machinery

    For Git repositories, the resolver uses Cookiecutter's `determine_repo_dir`
    function which handles cloning, caching, and checkout operations.

    Attributes:
        cache_dir: Directory for caching cloned Git repositories.

    Example:
        >>> resolver = TemplateSourceResolver()
        >>> source = TemplateSourceConfig(type="local", path="/path/to/templates")
        >>> templates_dir = resolver.resolve(source)
        >>> print(f"Templates at: {templates_dir}")
    """

    def __init__(self, cache_dir: Path | None = None) -> None:
        """Initialize the resolver.

        Args:
            cache_dir: Directory for caching cloned repositories.
                If None, uses ~/.cache/monorepo-builder.
        """
        self.cache_dir = cache_dir or DEFAULT_CACHE_DIR
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def resolve(self, source: TemplateSourceConfig) -> Path:
        """Resolve a template source to a local templates directory.

        Args:
            source: Template source configuration.

        Returns:
            Path to the local templates directory.

        Raises:
            TemplateSourceError: If the source cannot be resolved.
        """
        if source.type == "local":
            return self._resolve_local(source)
        elif source.type in ("git", "github"):
            return self._resolve_git(source)
        else:
            raise TemplateSourceError(
                f"Unknown source type: {source.type}",
                source=source,
            )

    def _resolve_local(self, source: TemplateSourceConfig) -> Path:
        """Resolve a local template source.

        Args:
            source: Template source configuration with type="local".

        Returns:
            Path to the local templates directory.

        Raises:
            TemplateSourceError: If the path is None or doesn't exist.
        """
        if source.path is None:
            raise TemplateSourceError(
                "Local template source requires a path",
                source=source,
            )

        path = Path(source.path)
        if not path.exists():
            raise TemplateSourceError(
                f"Local path does not exist: {path}",
                source=source,
            )

        logger.debug("Resolved local template source: %s", path)
        return path

    def _resolve_git(self, source: TemplateSourceConfig) -> Path:
        """Clone or update a Git repository and return templates path.

        Uses Cookiecutter's `determine_repo_dir` function to handle cloning
        and caching of Git repositories.

        Args:
            source: Template source configuration with type="git" or "github".

        Returns:
            Path to the templates directory within the cloned repository.

        Raises:
            TemplateSourceError: If cloning fails or URL is not provided.
        """
        if source.url is None:
            raise TemplateSourceError(
                "Git template source requires a URL",
                source=source,
            )

        logger.info("Resolving Git template source: %s", source.url)

        try:
            # Use cookiecutter's repository module for cloning
            repo_dir, cleanup = determine_repo_dir(
                template=source.url,
                abbreviations={},
                clone_to_dir=str(self.cache_dir),
                checkout=source.checkout,
                no_input=True,
                password=None,
                directory=None,
            )

            logger.debug(
                "Cloned repository to: %s (cleanup=%s)",
                repo_dir,
                cleanup,
            )

            # Look for templates/ subdirectory
            templates_dir = Path(repo_dir) / "templates"
            if templates_dir.is_dir():
                logger.debug("Found templates directory: %s", templates_dir)
                return templates_dir

            # If no templates/ subdirectory, assume repo root contains templates
            logger.debug(
                "No templates/ subdirectory found, using repo root: %s",
                repo_dir,
            )
            return Path(repo_dir)

        except RepositoryNotFound as e:
            raise TemplateSourceError(
                f"Git repository not found: {source.url}",
                source=source,
            ) from e
        except OSError as e:
            raise TemplateSourceError(
                f"Failed to clone Git repository: {e}",
                source=source,
            ) from e
        except Exception as e:
            # Catch any other exceptions from cookiecutter
            raise TemplateSourceError(
                f"Failed to resolve Git template source: {e}",
                source=source,
            ) from e
