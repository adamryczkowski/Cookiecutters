"""Template source detection for add-subproject functionality.

This module provides functionality to detect where Cookiecutter templates
are located, enabling the add-subproject feature to find templates for
adding new subprojects to an existing monorepo.

Detection follows a simple two-step strategy:
1. Check .monorepo.yaml for stored template source (primary)
2. Fallback to ~/.local/share/Cookiecutters/templates (standard location)
"""

from __future__ import annotations

from pathlib import Path

from monorepo_builder.core.exceptions import TemplateSourceError
from monorepo_builder.core.models import MonorepoMetadata, TemplateSourceConfig

# Standard fallback location following XDG Base Directory specification
FALLBACK_TEMPLATES_PATH = (
    Path.home() / ".local" / "share" / "Cookiecutters" / "templates"
)

# Re-export TemplateSourceError for convenience
__all__ = ["FALLBACK_TEMPLATES_PATH", "TemplateSourceDetector", "TemplateSourceError"]


class TemplateSourceDetector:
    """Detects the source location of Cookiecutter templates.

    This class implements a simple two-step detection strategy:
    1. Check MonorepoMetadata for stored template source (primary)
    2. Fall back to ~/.local/share/Cookiecutters/templates (standard location)

    Example:
        >>> detector = TemplateSourceDetector()
        >>> metadata = read_monorepo_metadata(monorepo_path)
        >>> source = detector.detect(metadata)
        >>> print(f"Templates at: {source.path}")
    """

    def detect(self, metadata: MonorepoMetadata) -> TemplateSourceConfig:
        """Detect template source from metadata or use fallback.

        Simple two-step detection:
        1. Check metadata for stored source
        2. Fall back to ~/.local/share/Cookiecutters/templates

        Args:
            metadata: Existing monorepo metadata.

        Returns:
            TemplateSourceConfig from metadata or fallback location.

        Raises:
            TemplateSourceError: If neither source is available.
        """
        # Primary: Check metadata for stored source
        source = self.detect_from_metadata(metadata)
        if source is not None:
            return source

        # Fallback: Use standard location
        if FALLBACK_TEMPLATES_PATH.is_dir():
            return TemplateSourceConfig(type="local", path=str(FALLBACK_TEMPLATES_PATH))

        # Neither available - raise clear error
        raise TemplateSourceError(
            f"Template source not found.\n\n"
            f"The monorepo metadata does not contain template source information, "
            f"and the fallback location does not exist:\n"
            f"  {FALLBACK_TEMPLATES_PATH}\n\n"
            f"To fix this, either:\n"
            f"  1. Clone/symlink Cookiecutters to {FALLBACK_TEMPLATES_PATH.parent}\n"
            f"  2. Specify --templates-dir explicitly\n"
            f"  3. Update .monorepo.yaml with template_source information"
        )

    def detect_from_metadata(
        self, metadata: MonorepoMetadata
    ) -> TemplateSourceConfig | None:
        """Detect template source from .monorepo.yaml metadata.

        Args:
            metadata: Existing monorepo metadata.

        Returns:
            TemplateSourceConfig if found in metadata, None otherwise.
        """
        if metadata.template_source is not None:
            return metadata.template_source
        return None
