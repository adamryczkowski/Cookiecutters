"""Unit tests for monorepo_builder.core.exceptions."""

import pytest

from monorepo_builder.core.exceptions import (
    CircularDependencyError,
    GenerationError,
    InvalidConfigurationError,
    MonorepoBuilderError,
    MonorepoNotFoundError,
    SubprojectExistsError,
    TemplateNotFoundError,
)


class TestMonorepoBuilderError:
    """Tests for the base MonorepoBuilderError."""

    def test_basic_error(self) -> None:
        """Test creating a basic error with a message."""
        error = MonorepoBuilderError("Something went wrong")
        assert str(error) == "Something went wrong"
        assert error.message == "Something went wrong"

    def test_error_inheritance(self) -> None:
        """Test that MonorepoBuilderError inherits from Exception."""
        error = MonorepoBuilderError("Test error")
        assert isinstance(error, Exception)

    def test_error_can_be_raised_and_caught(self) -> None:
        """Test that the error can be raised and caught."""
        with pytest.raises(MonorepoBuilderError) as exc_info:
            raise MonorepoBuilderError("Test error")
        assert "Test error" in str(exc_info.value)


class TestTemplateNotFoundError:
    """Tests for TemplateNotFoundError."""

    def test_basic_error(self) -> None:
        """Test creating a basic template not found error."""
        error = TemplateNotFoundError("nonexistent-template")
        assert "nonexistent-template" in str(error)
        assert error.template_name == "nonexistent-template"
        assert error.available_templates == []

    def test_error_with_available_templates(self) -> None:
        """Test error with list of available templates."""
        available = ["simple-python-1", "bash", "asciidoc-framework"]
        error = TemplateNotFoundError("nonexistent", available_templates=available)

        assert "nonexistent" in str(error)
        assert "simple-python-1" in str(error)
        assert "bash" in str(error)
        assert error.available_templates == available

    def test_inherits_from_base(self) -> None:
        """Test that it inherits from MonorepoBuilderError."""
        error = TemplateNotFoundError("test")
        assert isinstance(error, MonorepoBuilderError)


class TestInvalidConfigurationError:
    """Tests for InvalidConfigurationError."""

    def test_basic_error(self) -> None:
        """Test creating a basic configuration error."""
        error = InvalidConfigurationError("Value must be positive")
        assert "Value must be positive" in str(error)

    def test_error_with_field(self) -> None:
        """Test error with field name."""
        error = InvalidConfigurationError(
            "must be a valid path",
            field="output_dir",
        )
        assert "output_dir" in str(error)
        assert "must be a valid path" in str(error)
        assert error.field == "output_dir"

    def test_error_with_field_and_value(self) -> None:
        """Test error with field name and value."""
        error = InvalidConfigurationError(
            "must be positive",
            field="count",
            value=-5,
        )
        assert error.field == "count"
        assert error.value == -5

    def test_inherits_from_base(self) -> None:
        """Test that it inherits from MonorepoBuilderError."""
        error = InvalidConfigurationError("test")
        assert isinstance(error, MonorepoBuilderError)


class TestCircularDependencyError:
    """Tests for CircularDependencyError."""

    def test_simple_cycle(self) -> None:
        """Test error with a simple two-node cycle."""
        cycle = ["a", "b", "a"]
        error = CircularDependencyError(cycle)

        assert "a -> b -> a" in str(error)
        assert error.cycle == cycle

    def test_complex_cycle(self) -> None:
        """Test error with a multi-node cycle."""
        cycle = ["lib-a", "lib-b", "lib-c", "lib-a"]
        error = CircularDependencyError(cycle)

        assert "lib-a -> lib-b -> lib-c -> lib-a" in str(error)
        assert "circular" in str(error).lower()

    def test_inherits_from_base(self) -> None:
        """Test that it inherits from MonorepoBuilderError."""
        error = CircularDependencyError(["a", "a"])
        assert isinstance(error, MonorepoBuilderError)


class TestSubprojectExistsError:
    """Tests for SubprojectExistsError."""

    def test_basic_error(self) -> None:
        """Test creating a basic subproject exists error."""
        error = SubprojectExistsError("lib-core")
        assert "lib-core" in str(error)
        assert error.name == "lib-core"
        assert error.path is None

    def test_error_with_path(self) -> None:
        """Test error with path information."""
        error = SubprojectExistsError("lib-core", path="/tmp/monorepo/lib-core")
        assert "lib-core" in str(error)
        assert "/tmp/monorepo/lib-core" in str(error)
        assert error.path == "/tmp/monorepo/lib-core"

    def test_inherits_from_base(self) -> None:
        """Test that it inherits from MonorepoBuilderError."""
        error = SubprojectExistsError("test")
        assert isinstance(error, MonorepoBuilderError)


class TestMonorepoNotFoundError:
    """Tests for MonorepoNotFoundError."""

    def test_basic_error(self) -> None:
        """Test creating a basic monorepo not found error."""
        error = MonorepoNotFoundError("/tmp/my-project")
        assert "/tmp/my-project" in str(error)
        assert ".monorepo.yaml" in str(error)
        assert error.path == "/tmp/my-project"

    def test_inherits_from_base(self) -> None:
        """Test that it inherits from MonorepoBuilderError."""
        error = MonorepoNotFoundError("/tmp/test")
        assert isinstance(error, MonorepoBuilderError)


class TestGenerationError:
    """Tests for GenerationError."""

    def test_basic_error(self) -> None:
        """Test creating a basic generation error."""
        error = GenerationError("Failed to create directory")
        assert "Failed to create directory" in str(error)

    def test_error_with_template_name(self) -> None:
        """Test error with template name."""
        error = GenerationError(
            "Hook failed",
            template_name="simple-python-1",
        )
        assert "simple-python-1" in str(error)
        assert "Hook failed" in str(error)
        assert error.template_name == "simple-python-1"

    def test_error_with_cause(self) -> None:
        """Test error with underlying cause."""
        cause = OSError("Permission denied")
        error = GenerationError(
            "Could not write file",
            cause=cause,
        )
        assert error.cause is cause
        assert isinstance(error.cause, OSError)

    def test_error_with_all_fields(self) -> None:
        """Test error with all optional fields."""
        cause = ValueError("Invalid value")
        error = GenerationError(
            "Template rendering failed",
            template_name="mcp-server-python",
            cause=cause,
        )
        assert error.template_name == "mcp-server-python"
        assert error.cause is cause
        assert "mcp-server-python" in str(error)

    def test_inherits_from_base(self) -> None:
        """Test that it inherits from MonorepoBuilderError."""
        error = GenerationError("test")
        assert isinstance(error, MonorepoBuilderError)


class TestExceptionHierarchy:
    """Tests for the exception hierarchy."""

    def test_all_exceptions_catchable_by_base(self) -> None:
        """Test that all custom exceptions can be caught by the base class."""
        exceptions = [
            TemplateNotFoundError("test"),
            InvalidConfigurationError("test"),
            CircularDependencyError(["a", "a"]),
            SubprojectExistsError("test"),
            MonorepoNotFoundError("/test"),
            GenerationError("test"),
        ]

        for exc in exceptions:
            with pytest.raises(MonorepoBuilderError):
                raise exc
