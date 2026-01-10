"""Template validation for monorepo compatibility.

This module provides validation functions to check that templates meet
the monorepo compatibility standard as defined in:
docs/monorepo-v2-implementation-plan.md Section 1.

Validation checks:
1. template-meta.toml exists and has valid content
2. Required justfile actions are present
"""

from __future__ import annotations

import logging
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from monorepo_builder.templates.discovery import (
    TemplateDiscovery,
    TemplateInfo,
    TemplateMetadata,
)

logger = logging.getLogger(__name__)

# Required justfile actions that all templates must have
REQUIRED_JUSTFILE_ACTIONS = frozenset(
    {
        "setup",
        "test",
        "format",
        "validate",
        "upgrade-dependencies",
        "clean",
    }
)

# Optional but recommended justfile actions
RECOMMENDED_JUSTFILE_ACTIONS = frozenset(
    {
        "build",
        "package",
        "typecheck",
    }
)


@dataclass
class ValidationIssue:
    """A single validation issue found in a template.

    Attributes:
        template_name: Name of the template with the issue
        severity: "error" or "warning"
        message: Description of the issue
        file_path: Optional path to the file with the issue
    """

    template_name: str
    severity: str  # "error" or "warning"
    message: str
    file_path: Path | None = None

    def __str__(self) -> str:
        """Format the issue for display."""
        prefix = "ERROR" if self.severity == "error" else "WARNING"
        location = f" ({self.file_path})" if self.file_path else ""
        return f"[{prefix}] {self.template_name}{location}: {self.message}"


@dataclass
class ValidationResult:
    """Result of validating a template or set of templates.

    Attributes:
        issues: List of validation issues found
        templates_checked: Number of templates checked
    """

    issues: list[ValidationIssue] = field(default_factory=list)
    templates_checked: int = 0

    @property
    def is_valid(self) -> bool:
        """Check if validation passed (no errors)."""
        return not any(issue.severity == "error" for issue in self.issues)

    @property
    def error_count(self) -> int:
        """Count of error-level issues."""
        return sum(1 for issue in self.issues if issue.severity == "error")

    @property
    def warning_count(self) -> int:
        """Count of warning-level issues."""
        return sum(1 for issue in self.issues if issue.severity == "warning")

    def add_error(
        self,
        template_name: str,
        message: str,
        file_path: Path | None = None,
    ) -> None:
        """Add an error-level issue."""
        self.issues.append(
            ValidationIssue(
                template_name=template_name,
                severity="error",
                message=message,
                file_path=file_path,
            )
        )

    def add_warning(
        self,
        template_name: str,
        message: str,
        file_path: Path | None = None,
    ) -> None:
        """Add a warning-level issue."""
        self.issues.append(
            ValidationIssue(
                template_name=template_name,
                severity="warning",
                message=message,
                file_path=file_path,
            )
        )


class TemplateValidator:
    """Validates templates for monorepo compatibility.

    This class checks that templates meet the compatibility standard:
    1. Have a valid template-meta.toml file
    2. Have all required justfile actions
    """

    def __init__(self, templates_dir: Path | None = None) -> None:
        """Initialize the validator.

        Args:
            templates_dir: Path to templates directory. If None, uses default.
        """
        self._discovery = TemplateDiscovery(templates_dir)

    def validate_all(self, include_excluded: bool = True) -> ValidationResult:
        """Validate all discovered templates.

        Args:
            include_excluded: If True, also validate excluded templates

        Returns:
            ValidationResult with all issues found
        """
        result = ValidationResult()
        templates = self._discovery.discover_templates(
            include_excluded=include_excluded
        )

        for template in templates:
            self._validate_template(template, result)
            result.templates_checked += 1

        return result

    def validate_template(self, template_name: str) -> ValidationResult:
        """Validate a specific template by name.

        Args:
            template_name: Name of the template to validate

        Returns:
            ValidationResult with issues found
        """
        result = ValidationResult()
        template = self._discovery.get_template_info(template_name)

        if template is None:
            result.add_error(template_name, "Template not found")
            return result

        self._validate_template(template, result)
        result.templates_checked = 1

        return result

    def _validate_template(
        self,
        template: TemplateInfo,
        result: ValidationResult,
    ) -> None:
        """Validate a single template.

        Args:
            template: TemplateInfo to validate
            result: ValidationResult to add issues to
        """
        # Check template-meta.toml
        self._validate_template_meta(template, result)

        # Check justfile actions
        self._validate_justfile_actions(template, result)

    def _validate_template_meta(
        self,
        template: TemplateInfo,
        result: ValidationResult,
    ) -> None:
        """Validate template-meta.toml file.

        Args:
            template: TemplateInfo to validate
            result: ValidationResult to add issues to
        """
        meta_path = template.path / "template-meta.toml"

        if not meta_path.exists():
            result.add_error(
                template.name,
                "Missing template-meta.toml file",
                meta_path,
            )
            return

        # Check that metadata was parsed successfully
        # (TemplateMetadata defaults are used if parsing failed)
        if template.metadata == TemplateMetadata():
            # Check if the file exists but couldn't be parsed
            try:
                import tomllib

                with open(meta_path, "rb") as f:
                    data = tomllib.load(f)
                if "template" not in data:
                    result.add_error(
                        template.name,
                        "template-meta.toml missing [template] section",
                        meta_path,
                    )
            except Exception as e:
                result.add_error(
                    template.name,
                    f"Failed to parse template-meta.toml: {e}",
                    meta_path,
                )

    def _validate_justfile_actions(
        self,
        template: TemplateInfo,
        result: ValidationResult,
    ) -> None:
        """Validate that required justfile actions are present.

        Args:
            template: TemplateInfo to validate
            result: ValidationResult to add issues to
        """
        # Find the justfile in the template output directory
        justfile_path = self._find_template_justfile(template.path)

        if justfile_path is None:
            result.add_error(
                template.name,
                "No justfile found in template output directory",
            )
            return

        # Get available actions from the justfile
        available_actions = self._get_justfile_actions(justfile_path)

        if available_actions is None:
            result.add_warning(
                template.name,
                "Could not parse justfile to check actions",
                justfile_path,
            )
            return

        # Check for required actions
        missing_required = REQUIRED_JUSTFILE_ACTIONS - available_actions
        for action in sorted(missing_required):
            result.add_error(
                template.name,
                f"Missing required justfile action: {action}",
                justfile_path,
            )

        # Check for recommended actions (warnings only)
        missing_recommended = RECOMMENDED_JUSTFILE_ACTIONS - available_actions
        for action in sorted(missing_recommended):
            result.add_warning(
                template.name,
                f"Missing recommended justfile action: {action}",
                justfile_path,
            )

    def _find_template_justfile(self, template_path: Path) -> Path | None:
        """Find the justfile in a template's output directory.

        Templates have a structure like:
        template_name/
            cookiecutter.json
            {{cookiecutter.project_slug}}/
                justfile

        Args:
            template_path: Path to the template directory

        Returns:
            Path to the justfile, or None if not found
        """
        # Look for directories that look like cookiecutter output dirs
        for item in template_path.iterdir():
            if item.is_dir() and item.name.startswith("{{"):
                justfile = item / "justfile"
                if justfile.exists():
                    return justfile

        # Also check for justfile directly in template (for monorepo templates)
        direct_justfile = template_path / "justfile"
        if direct_justfile.exists():
            return direct_justfile

        return None

    def _get_justfile_actions(self, justfile_path: Path) -> set[str] | None:
        """Get the list of available actions from a justfile.

        Uses `just --list` if available, otherwise parses the file directly.

        Args:
            justfile_path: Path to the justfile

        Returns:
            Set of action names, or None if parsing failed
        """
        # Try using just --list first (most reliable)
        try:
            result = subprocess.run(
                ["just", "--justfile", str(justfile_path), "--list", "--unsorted"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                return self._parse_just_list_output(result.stdout)
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

        # Fall back to parsing the file directly
        return self._parse_justfile_directly(justfile_path)

    def _parse_just_list_output(self, output: str) -> set[str]:
        """Parse the output of `just --list`.

        Args:
            output: stdout from `just --list`

        Returns:
            Set of action names
        """
        actions = set()
        for line in output.strip().split("\n"):
            # Skip header line and empty lines
            if not line or line.startswith("Available"):
                continue
            # Extract action name (first word, may have # comment after)
            match = re.match(r"^\s*(\S+)", line)
            if match:
                action = match.group(1)
                # Skip private actions (starting with _)
                if not action.startswith("_"):
                    actions.add(action)
        return actions

    def _parse_justfile_directly(self, justfile_path: Path) -> set[str] | None:
        """Parse a justfile directly to extract action names.

        This is a fallback when `just` is not available.

        Args:
            justfile_path: Path to the justfile

        Returns:
            Set of action names, or None if parsing failed
        """
        try:
            content = justfile_path.read_text(encoding="utf-8")
        except OSError:
            return None

        actions = set()

        # Match recipe definitions: name: or name arg1 arg2:
        # Also match alias definitions: alias name := target
        recipe_pattern = re.compile(
            r"^([a-zA-Z_][a-zA-Z0-9_-]*)\s*(?:[^:]*)?:", re.MULTILINE
        )
        alias_pattern = re.compile(
            r"^alias\s+([a-zA-Z_][a-zA-Z0-9_-]*)\s*:=", re.MULTILINE
        )

        for match in recipe_pattern.finditer(content):
            action = match.group(1)
            # Skip private actions and special keywords
            if not action.startswith("_") and action not in ("set", "import", "mod"):
                actions.add(action)

        for match in alias_pattern.finditer(content):
            action = match.group(1)
            if not action.startswith("_"):
                actions.add(action)

        return actions


def validate_templates(
    templates_dir: Path | None = None,
    include_excluded: bool = True,
) -> ValidationResult:
    """Validate all templates in a directory.

    This is a convenience function that creates a TemplateValidator
    and runs validation on all templates.

    Args:
        templates_dir: Path to templates directory. If None, uses default.
        include_excluded: If True, also validate excluded templates

    Returns:
        ValidationResult with all issues found
    """
    validator = TemplateValidator(templates_dir)
    return validator.validate_all(include_excluded=include_excluded)
