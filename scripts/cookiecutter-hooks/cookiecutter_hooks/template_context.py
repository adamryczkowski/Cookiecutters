"""Build context for shared templates from multiple sources."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Self

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib


@dataclass
class Toolchain:
    """Toolchain configuration for template rendering.

    Flexible structure that supports all template combinations:
    - asciidoc-framework: Python + Ruby
    - flutter-cpp-ffi: Flutter + C++
    - streamlit-component: Python + Node.js
    - nanobind-cpp23-poetry: Python + C++

    IMPORTANT: validation_modules is an explicit opt-in list.
    Templates without validation (like simple-python-1) have an empty list.
    Templates with validation (like nanobind) explicitly list their modules.
    """

    primary_language: str  # "python", "cpp", "rust", "node", "flutter", etc.
    secondary_languages: list[str] = field(default_factory=list)
    package_managers: list[str] = field(default_factory=list)  # ["spack", "mise", "mamba"]
    spack_categories: list[str] = field(default_factory=list)
    mise_categories: list[str] = field(default_factory=list)
    # Explicit list of validation modules to include (opt-in)
    validation_modules: list[str] = field(default_factory=list)

    @classmethod
    def from_template_meta(cls, meta_path: Path) -> Self:
        """Create Toolchain from template-meta.toml.

        Parses existing template-meta.toml structure:
        - [environment].tools -> package_managers
        - [environment.spack].categories -> spack_categories
        - [environment.mise].categories -> mise_categories
        - [environment.validation].modules -> validation_modules (NEW)

        If [environment.validation] is not present, validation_modules
        defaults to empty list (no validation).
        """
        if not meta_path.exists():
            raise FileNotFoundError(f"Template meta file not found: {meta_path}")

        with meta_path.open("rb") as f:
            data = tomllib.load(f)

        env = data.get("environment", {})

        # Extract package managers
        package_managers = env.get("tools", [])

        # Extract spack categories
        spack_config = env.get("spack", {})
        spack_categories = spack_config.get("categories", [])

        # Extract mise categories
        mise_config = env.get("mise", {})
        mise_categories = mise_config.get("categories", [])

        # Extract validation modules (opt-in)
        validation_config = env.get("validation", {})
        validation_modules = validation_config.get("modules", [])

        # Infer primary language from categories
        primary_language = cls._infer_primary_language(spack_categories, mise_categories)
        secondary_languages = cls._infer_secondary_languages(
            spack_categories, mise_categories, primary_language
        )

        return cls(
            primary_language=primary_language,
            secondary_languages=secondary_languages,
            package_managers=package_managers,
            spack_categories=spack_categories,
            mise_categories=mise_categories,
            validation_modules=validation_modules,
        )

    @staticmethod
    def _infer_primary_language(spack_categories: list[str], mise_categories: list[str]) -> str:
        """Infer primary language from categories."""
        all_categories = spack_categories + mise_categories

        # Priority order for primary language
        if "python" in all_categories:
            return "python"
        if "cpp-toolchain" in all_categories:
            return "cpp"
        if "rust" in all_categories:
            return "rust"
        if "node" in all_categories:
            return "node"
        if "flutter" in all_categories:
            return "flutter"
        if "ruby" in all_categories:
            return "ruby"

        return "unknown"

    @staticmethod
    def _infer_secondary_languages(
        spack_categories: list[str],
        mise_categories: list[str],
        primary: str,
    ) -> list[str]:
        """Infer secondary languages from categories."""
        all_categories = spack_categories + mise_categories
        secondary = []

        language_map = {
            "python": "python",
            "cpp-toolchain": "cpp",
            "rust": "rust",
            "node": "node",
            "flutter": "flutter",
            "ruby": "ruby",
            "java": "java",
        }

        for category, language in language_map.items():
            if category in all_categories and language != primary:
                secondary.append(language)

        return secondary

    def get_spack_modules(self) -> list[str]:
        """Return spack-ensure validation modules for this toolchain.

        Returns validation_modules directly - no automatic mapping.
        Templates must explicitly opt-in to validation modules via
        [environment.validation].modules in template-meta.toml.
        """
        return self.validation_modules

    @property
    def has_python(self) -> bool:
        """Check if toolchain includes Python."""
        return (
            self.primary_language == "python"
            or "python" in self.secondary_languages
            or "python" in self.spack_categories
        )

    @property
    def has_cpp(self) -> bool:
        """Check if toolchain includes C++."""
        return (
            self.primary_language == "cpp"
            or "cpp" in self.secondary_languages
            or "cpp-toolchain" in self.spack_categories
        )

    @property
    def has_node(self) -> bool:
        """Check if toolchain includes Node.js."""
        return (
            self.primary_language == "node"
            or "node" in self.secondary_languages
            or "node" in self.spack_categories
        )

    @property
    def has_rust(self) -> bool:
        """Check if toolchain includes Rust."""
        return (
            self.primary_language == "rust"
            or "rust" in self.secondary_languages
            or "rust" in self.spack_categories
        )


class TemplateContextBuilder:
    """Builds context for shared templates from multiple sources.

    Combines cookiecutter context, template metadata, and toolchain
    configuration into a unified context for template rendering.
    """

    def __init__(self, project_root: Path | None = None) -> None:
        """Initialize with optional project root directory."""
        self._project_root = project_root
        self._cookiecutter_context: dict[str, Any] = {}
        self._toolchain: Toolchain | None = None
        self._extra_context: dict[str, Any] = {}
        self._validation_modules: list[str] = []

    def from_cookiecutter_context(self, context: dict[str, Any]) -> Self:
        """Add cookiecutter context variables."""
        self._cookiecutter_context = context.copy()
        return self

    def from_template_meta(self, meta_path: Path) -> Self:
        """Add variables from template-meta.toml."""
        self._toolchain = Toolchain.from_template_meta(meta_path)
        return self

    def with_toolchain(self, toolchain: Toolchain) -> Self:
        """Add toolchain-specific variables."""
        self._toolchain = toolchain
        return self

    def with_validation_modules(self, modules: list[str]) -> Self:
        """Override validation modules (for testing or explicit configuration)."""
        self._validation_modules = modules.copy()
        return self

    def with_extra(self, **kwargs: Any) -> Self:
        """Add extra context variables."""
        self._extra_context.update(kwargs)
        return self

    def build(self) -> dict[str, Any]:
        """Build final context dictionary."""
        context: dict[str, Any] = {}

        # Add toolchain context if available
        if self._toolchain:
            context["toolchain"] = self._toolchain
            context["package_managers"] = self._toolchain.package_managers

            # Add validation modules (from toolchain or override)
            if self._validation_modules:
                context["validation_modules"] = self._validation_modules
            else:
                context["validation_modules"] = self._toolchain.validation_modules

        # Add extra context
        context.update(self._extra_context)

        # Add cookiecutter context (can override other values)
        if self._cookiecutter_context:
            context["cookiecutter"] = self._cookiecutter_context

        return context


def get_default_templates_dir() -> Path:
    """Return the default templates directory.

    Checks SHARED_TEMPLATES_DIR environment variable first,
    then falls back to the standard location.
    """
    env_dir = os.environ.get("SHARED_TEMPLATES_DIR")
    if env_dir:
        return Path(env_dir)

    # Navigate from cookiecutter_hooks/ to scripts/shared-templates/
    return Path(__file__).parent.parent.parent / "shared-templates"
