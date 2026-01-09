"""Template discovery and metadata extraction."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class TemplateCategory(str, Enum):
    """Categories for template classification."""

    PYTHON = "python"
    CPP = "cpp"
    DOCUMENTATION = "documentation"
    PRESENTATION = "presentation"
    SHELL = "shell"
    MOBILE = "mobile"
    MIXED = "mixed"


@dataclass(frozen=True)
class TemplateInfo:
    """Information about a cookiecutter template.

    Attributes:
        name: Template directory name (e.g., 'simple-python-1')
        path: Absolute path to the template directory
        description: Human-readable description from cookiecutter.json
        category: Template category for classification
        variables: Dictionary of cookiecutter variables from cookiecutter.json
        excluded: Whether this template is excluded from monorepo building
        exclusion_reason: Reason for exclusion if excluded
    """

    name: str
    path: Path
    description: str
    category: TemplateCategory
    variables: dict[str, Any] = field(default_factory=dict)
    excluded: bool = False
    exclusion_reason: str | None = None

    @property
    def display_name(self) -> str:
        """Human-readable display name derived from template name."""
        return self.name.replace("-", " ").replace("_", " ").title()

    @property
    def has_python(self) -> bool:
        """Check if template involves Python."""
        return self.category in (TemplateCategory.PYTHON, TemplateCategory.MIXED)

    @property
    def has_cpp(self) -> bool:
        """Check if template involves C++."""
        return self.category in (TemplateCategory.CPP, TemplateCategory.MIXED)


# Template metadata that cannot be extracted from cookiecutter.json
# Maps template name to (category, description_override, excluded, exclusion_reason)
_TEMPLATE_METADATA: dict[str, tuple[TemplateCategory, str | None, bool, str | None]] = {
    "simple-python-1": (
        TemplateCategory.PYTHON,
        "Simple Python project with Poetry, pytest, and pre-commit",
        False,
        None,
    ),
    "mcp-server-python": (
        TemplateCategory.PYTHON,
        "MCP (Model Context Protocol) server in Python with FastMCP",
        False,
        None,
    ),
    "simple-cpp23": (
        TemplateCategory.CPP,
        "Modern C++23 project with CMake, Conan, GoogleTest, and Spack",
        False,
        None,
    ),
    "nanobind-cpp23-poetry": (
        TemplateCategory.MIXED,
        "Python bindings for C++23 using nanobind, scikit-build-core, and Poetry",
        False,
        None,
    ),
    "bash": (
        TemplateCategory.SHELL,
        "Bash script project with shellcheck, shfmt, and bats-core testing",
        False,
        None,
    ),
    "asciidoc-framework": (
        TemplateCategory.DOCUMENTATION,
        "AsciiDoc documentation framework with Asciidoctor",
        False,
        None,
    ),
    "slidev-presentation": (
        TemplateCategory.PRESENTATION,
        "Slidev presentation-as-code with Node.js",
        False,
        None,
    ),
    "flutter-cpp-ffi": (
        TemplateCategory.MOBILE,
        "Flutter application with C++ native code via FFI",
        False,
        None,
    ),
    "complex-python-1": (
        TemplateCategory.PYTHON,
        "Complex Python monorepo with library and application subprojects",
        True,
        "Already a monorepo structure; use simple-python-1 for monorepo subprojects",
    ),
}


class TemplateDiscovery:
    """Discovers available cookiecutter templates.

    This class scans a templates directory and extracts metadata from
    cookiecutter.json files to provide information about available templates.

    Attributes:
        templates_dir: Path to the directory containing template subdirectories
    """

    def __init__(self, templates_dir: Path | None = None) -> None:
        """Initialize template discovery.

        Args:
            templates_dir: Path to templates directory. If None, uses the
                default location relative to the Cookiecutters repository.
        """
        if templates_dir is None:
            # Default: assume we're in scripts/monorepo-builder/ within Cookiecutters
            # Navigate up to find templates/
            self.templates_dir = self._find_templates_dir()
        else:
            self.templates_dir = templates_dir

    def _find_templates_dir(self) -> Path:
        """Find the templates directory by searching parent directories.

        Searches in the following order:
        1. Current working directory (./templates)
        2. Parent directories of current working directory
        3. Parent directories of package location

        Returns:
            Path to the templates directory

        Raises:
            FileNotFoundError: If templates directory cannot be found
        """
        search_paths = []

        # First, try from current working directory
        cwd = Path.cwd()
        search_paths.append(cwd)

        # Add parent directories of cwd
        current = cwd
        for _ in range(5):
            current = current.parent
            search_paths.append(current)

        # Also try from the package directory
        pkg_dir = Path(__file__).resolve().parent
        current = pkg_dir
        for _ in range(5):
            if current not in search_paths:
                search_paths.append(current)
            current = current.parent

        # Search all paths for templates directory
        for search_path in search_paths:
            templates_path = search_path / "templates"
            if templates_path.is_dir():
                # Verify it contains cookiecutter templates
                for item in templates_path.iterdir():
                    if item.is_dir() and (item / "cookiecutter.json").is_file():
                        return templates_path

        # If not found, raise an error
        msg = (
            "Could not find templates directory. "
            "Please specify templates_dir explicitly with --templates-dir."
        )
        raise FileNotFoundError(msg)

    def discover_templates(self, include_excluded: bool = False) -> list[TemplateInfo]:
        """Discover all available templates.

        Args:
            include_excluded: If True, include templates marked as excluded

        Returns:
            List of TemplateInfo objects for discovered templates,
            sorted alphabetically by name
        """
        templates: list[TemplateInfo] = []

        if not self.templates_dir.is_dir():
            return templates

        for template_path in sorted(self.templates_dir.iterdir()):
            if not template_path.is_dir():
                continue

            cookiecutter_json = template_path / "cookiecutter.json"
            if not cookiecutter_json.is_file():
                continue

            template_info = self._parse_template(template_path, cookiecutter_json)
            if template_info is not None:
                if include_excluded or not template_info.excluded:
                    templates.append(template_info)

        return templates

    def get_template_info(self, template_name: str) -> TemplateInfo | None:
        """Get detailed info for a specific template.

        Args:
            template_name: Name of the template directory

        Returns:
            TemplateInfo for the template, or None if not found
        """
        template_path = self.templates_dir / template_name
        if not template_path.is_dir():
            return None

        cookiecutter_json = template_path / "cookiecutter.json"
        if not cookiecutter_json.is_file():
            return None

        return self._parse_template(template_path, cookiecutter_json)

    def _parse_template(
        self, template_path: Path, cookiecutter_json: Path
    ) -> TemplateInfo | None:
        """Parse a template directory and extract metadata.

        Args:
            template_path: Path to the template directory
            cookiecutter_json: Path to the cookiecutter.json file

        Returns:
            TemplateInfo for the template, or None if parsing fails
        """
        try:
            with open(cookiecutter_json, encoding="utf-8") as f:
                variables = json.load(f)
        except (json.JSONDecodeError, OSError):
            return None

        template_name = template_path.name

        # Get metadata from our registry, or use defaults
        if template_name in _TEMPLATE_METADATA:
            category, description_override, excluded, exclusion_reason = (
                _TEMPLATE_METADATA[template_name]
            )
        else:
            # Unknown template - try to infer category
            category = self._infer_category(template_name, variables)
            description_override = None
            excluded = False
            exclusion_reason = None

        # Extract description from cookiecutter.json or use override
        description = description_override or self._extract_description(variables)

        return TemplateInfo(
            name=template_name,
            path=template_path.resolve(),
            description=description,
            category=category,
            variables=variables,
            excluded=excluded,
            exclusion_reason=exclusion_reason,
        )

    def _extract_description(self, variables: dict[str, Any]) -> str:
        """Extract description from cookiecutter variables.

        Args:
            variables: Dictionary of cookiecutter variables

        Returns:
            Description string, or a default if not found
        """
        # Try common description field names
        for key in ("project_description", "description", "short_description"):
            if key in variables and isinstance(variables[key], str):
                return variables[key]

        return "No description available"

    def _infer_category(
        self, template_name: str, variables: dict[str, Any]
    ) -> TemplateCategory:
        """Infer template category from name and variables.

        Args:
            template_name: Name of the template
            variables: Dictionary of cookiecutter variables

        Returns:
            Inferred TemplateCategory
        """
        name_lower = template_name.lower()

        # Check for Python indicators
        has_python = "_python_version" in variables or "python" in name_lower

        # Check for C++ indicators
        has_cpp = (
            "_gcc_version" in variables
            or "_llvm_version" in variables
            or "cpp" in name_lower
        )

        if has_python and has_cpp:
            return TemplateCategory.MIXED
        if has_python:
            return TemplateCategory.PYTHON
        if has_cpp:
            return TemplateCategory.CPP

        # Check for other categories
        if "bash" in name_lower or "shell" in name_lower:
            return TemplateCategory.SHELL
        if "doc" in name_lower or "asciidoc" in name_lower:
            return TemplateCategory.DOCUMENTATION
        if "slide" in name_lower or "presentation" in name_lower:
            return TemplateCategory.PRESENTATION
        if "flutter" in name_lower or "mobile" in name_lower:
            return TemplateCategory.MOBILE

        return TemplateCategory.PYTHON  # Default fallback

    def get_templates_by_category(
        self, category: TemplateCategory
    ) -> list[TemplateInfo]:
        """Get all templates in a specific category.

        Args:
            category: The category to filter by

        Returns:
            List of TemplateInfo objects in the specified category
        """
        return [t for t in self.discover_templates() if t.category == category]

    def get_available_categories(self) -> list[TemplateCategory]:
        """Get list of categories that have at least one template.

        Returns:
            List of TemplateCategory values with available templates
        """
        templates = self.discover_templates()
        categories = {t.category for t in templates}
        return sorted(categories, key=lambda c: c.value)
