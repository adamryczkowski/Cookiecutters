"""Tests for template validation functionality."""

from __future__ import annotations

from pathlib import Path

import pytest

from monorepo_builder.templates.validation import (
    TemplateValidator,
    ValidationIssue,
    ValidationResult,
    validate_templates,
)


class TestValidationIssue:
    """Tests for ValidationIssue dataclass."""

    def test_create_error_issue(self) -> None:
        """Test creating an error issue."""
        issue = ValidationIssue(
            template_name="test-template",
            severity="error",
            message="Test error message",
        )
        assert issue.template_name == "test-template"
        assert issue.severity == "error"
        assert issue.message == "Test error message"
        assert issue.file_path is None

    def test_create_warning_issue(self) -> None:
        """Test creating a warning issue."""
        issue = ValidationIssue(
            template_name="test-template",
            severity="warning",
            message="Test warning message",
        )
        assert issue.severity == "warning"

    def test_create_issue_with_file_path(self) -> None:
        """Test creating an issue with file path."""
        issue = ValidationIssue(
            template_name="test-template",
            severity="warning",
            message="Test warning",
            file_path=Path("/tmp/test.toml"),
        )
        assert issue.file_path == Path("/tmp/test.toml")

    def test_str_format_error(self) -> None:
        """Test string formatting for error issues."""
        issue = ValidationIssue(
            template_name="my-template",
            severity="error",
            message="Something is wrong",
        )
        assert "[ERROR]" in str(issue)
        assert "my-template" in str(issue)
        assert "Something is wrong" in str(issue)

    def test_str_format_warning(self) -> None:
        """Test string formatting for warning issues."""
        issue = ValidationIssue(
            template_name="my-template",
            severity="warning",
            message="Something might be wrong",
        )
        assert "[WARNING]" in str(issue)


class TestValidationResult:
    """Tests for ValidationResult dataclass."""

    def test_empty_result_is_valid(self) -> None:
        """Test that empty result is valid."""
        result = ValidationResult()
        assert result.is_valid is True
        assert result.error_count == 0
        assert result.warning_count == 0
        assert result.templates_checked == 0

    def test_result_with_warnings_is_valid(self) -> None:
        """Test that result with only warnings is still valid."""
        result = ValidationResult()
        result.add_warning("test", "Warning message")
        assert result.is_valid is True
        assert result.error_count == 0
        assert result.warning_count == 1

    def test_result_with_errors_is_invalid(self) -> None:
        """Test that result with errors is invalid."""
        result = ValidationResult()
        result.add_error("test", "Error message")
        assert result.is_valid is False
        assert result.error_count == 1
        assert result.warning_count == 0

    def test_mixed_issues_count(self) -> None:
        """Test counting mixed issues."""
        result = ValidationResult()
        result.add_error("test", "Error 1")
        result.add_error("test", "Error 2")
        result.add_warning("test", "Warning 1")
        assert result.is_valid is False
        assert result.error_count == 2
        assert result.warning_count == 1

    def test_add_error_with_file_path(self) -> None:
        """Test adding error with file path."""
        result = ValidationResult()
        result.add_error("test", "Error message", Path("/tmp/file.txt"))
        assert result.issues[0].file_path == Path("/tmp/file.txt")

    def test_add_warning_with_file_path(self) -> None:
        """Test adding warning with file path."""
        result = ValidationResult()
        result.add_warning("test", "Warning message", Path("/tmp/file.txt"))
        assert result.issues[0].file_path == Path("/tmp/file.txt")


class TestTemplateValidator:
    """Tests for TemplateValidator class."""

    def test_validator_creation(self, temp_templates_dir: Path) -> None:
        """Test creating a validator."""
        validator = TemplateValidator(temp_templates_dir)
        assert validator is not None

    def test_validate_nonexistent_template(self, temp_templates_dir: Path) -> None:
        """Test validating a non-existent template."""
        validator = TemplateValidator(temp_templates_dir)

        result = validator.validate_template("nonexistent")
        assert result.is_valid is False
        assert result.error_count >= 1
        # Should have an error about template not found
        assert any("not found" in issue.message.lower() for issue in result.issues)

    def test_validate_all_empty_directory(self, temp_templates_dir: Path) -> None:
        """Test validating an empty templates directory."""
        validator = TemplateValidator(temp_templates_dir)
        result = validator.validate_all()
        assert result.templates_checked == 0
        assert result.is_valid is True


class TestTemplateValidatorWithRealTemplates:
    """Tests that run against real templates if available."""

    def test_validate_all_templates(self, real_templates_dir: Path | None) -> None:
        """Test validating all real templates."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        validator = TemplateValidator(real_templates_dir)
        result = validator.validate_all()

        assert result.templates_checked >= 8  # At least 8 templates

        # Check for missing template-meta.toml errors
        meta_errors = [
            issue
            for issue in result.issues
            if "template-meta.toml" in issue.message and issue.severity == "error"
        ]
        assert len(meta_errors) == 0, (
            f"Some templates are missing template-meta.toml: "
            f"{[e.template_name for e in meta_errors]}"
        )

    def test_all_templates_have_required_justfile_actions(
        self, real_templates_dir: Path | None
    ) -> None:
        """Test that all templates have required justfile actions.

        Required actions per the implementation plan:
        - setup
        - test
        - format
        - validate
        - upgrade-dependencies
        - clean
        """
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        validator = TemplateValidator(real_templates_dir)
        result = validator.validate_all()

        # Check for missing required action errors
        missing_action_errors = [
            issue
            for issue in result.issues
            if "Missing required justfile action" in issue.message
            and issue.severity == "error"
        ]

        if missing_action_errors:
            # Group by template
            by_template: dict[str, list[str]] = {}
            for issue in missing_action_errors:
                if issue.template_name not in by_template:
                    by_template[issue.template_name] = []
                by_template[issue.template_name].append(issue.message)

            error_msg = "\n".join(
                f"  {name}: {', '.join(msgs)}" for name, msgs in by_template.items()
            )
            pytest.fail(f"Templates missing required justfile actions:\n{error_msg}")

    def test_validate_simple_python_1(self, real_templates_dir: Path | None) -> None:
        """Test validating simple-python-1 template specifically."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        validator = TemplateValidator(real_templates_dir)
        result = validator.validate_template("simple-python-1")

        # Should have no errors (warnings are OK)
        errors = [issue for issue in result.issues if issue.severity == "error"]
        assert len(errors) == 0, (
            f"simple-python-1 has validation errors: {[e.message for e in errors]}"
        )

    def test_recommended_actions_generate_warnings(
        self, real_templates_dir: Path | None
    ) -> None:
        """Test that missing recommended actions generate warnings, not errors."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        validator = TemplateValidator(real_templates_dir)
        result = validator.validate_all()

        # Check that recommended action issues are warnings, not errors
        for issue in result.issues:
            if "Missing recommended justfile action" in issue.message:
                assert issue.severity == "warning", (
                    f"Missing recommended action in {issue.template_name} should be "
                    f"a warning, not {issue.severity}"
                )


class TestValidateTemplatesFunction:
    """Tests for the validate_templates convenience function."""

    def test_validate_templates_function(self, temp_templates_dir: Path) -> None:
        """Test the validate_templates convenience function."""
        result = validate_templates(temp_templates_dir)
        assert isinstance(result, ValidationResult)

    def test_validate_templates_with_real_templates(
        self, real_templates_dir: Path | None
    ) -> None:
        """Test validate_templates with real templates."""
        if real_templates_dir is None:
            pytest.skip("Real templates directory not available")

        result = validate_templates(real_templates_dir)
        assert result.templates_checked >= 8
