"""Custom exceptions for monorepo-builder."""


class MonorepoBuilderError(Exception):
    """Base exception for all monorepo-builder errors.

    All custom exceptions in this package inherit from this class,
    allowing users to catch all monorepo-builder errors with a single
    except clause.
    """

    def __init__(self, message: str) -> None:
        """Initialize the exception with a message.

        Args:
            message: Human-readable error description.
        """
        self.message = message
        super().__init__(message)


class TemplateNotFoundError(MonorepoBuilderError):
    """Raised when a requested template cannot be found.

    This error occurs when:
    - The template name doesn't match any known template
    - The template directory doesn't exist
    - The template is missing required files (e.g., cookiecutter.json)
    """

    def __init__(
        self, template_name: str, available_templates: list[str] | None = None
    ) -> None:
        """Initialize the exception.

        Args:
            template_name: Name of the template that was not found.
            available_templates: Optional list of available template names.
        """
        self.template_name = template_name
        self.available_templates = available_templates or []

        message = f"Template '{template_name}' not found."
        if self.available_templates:
            templates_str = ", ".join(self.available_templates)
            message += f" Available templates: {templates_str}"

        super().__init__(message)


class InvalidConfigurationError(MonorepoBuilderError):
    """Raised when configuration validation fails.

    This error occurs when:
    - Required fields are missing
    - Field values don't meet validation constraints
    - Configuration file has invalid syntax
    """

    def __init__(
        self,
        message: str,
        field: str | None = None,
        value: object = None,
    ) -> None:
        """Initialize the exception.

        Args:
            message: Description of the validation error.
            field: Optional name of the field that failed validation.
            value: Optional value that failed validation.
        """
        self.field = field
        self.value = value

        if field:
            full_message = f"Invalid configuration for '{field}': {message}"
        else:
            full_message = f"Invalid configuration: {message}"

        super().__init__(full_message)


class CircularDependencyError(MonorepoBuilderError):
    """Raised when circular dependencies are detected between subprojects.

    This error occurs when the dependency graph contains cycles,
    making it impossible to determine a valid build order.
    """

    def __init__(self, cycle: list[str]) -> None:
        """Initialize the exception.

        Args:
            cycle: List of project names forming the cycle.
                   The first and last elements should be the same.
        """
        self.cycle = cycle

        cycle_str = " -> ".join(cycle)
        message = f"Circular dependency detected: {cycle_str}"

        super().__init__(message)


class SubprojectExistsError(MonorepoBuilderError):
    """Raised when trying to add a subproject that already exists.

    This error occurs when:
    - A subproject with the same name already exists
    - A subproject at the same path already exists
    """

    def __init__(self, name: str, path: str | None = None) -> None:
        """Initialize the exception.

        Args:
            name: Name of the subproject that already exists.
            path: Optional path where the subproject exists.
        """
        self.name = name
        self.path = path

        if path:
            message = f"Subproject '{name}' already exists at '{path}'."
        else:
            message = f"Subproject '{name}' already exists."

        super().__init__(message)


class MonorepoNotFoundError(MonorepoBuilderError):
    """Raised when an expected monorepo is not found.

    This error occurs when:
    - Trying to add to a monorepo that doesn't exist
    - The .monorepo.yaml file is missing
    - The directory is not a valid monorepo
    """

    def __init__(self, path: str) -> None:
        """Initialize the exception.

        Args:
            path: Path where the monorepo was expected.
        """
        self.path = path
        message = f"No monorepo found at '{path}'. Missing .monorepo.yaml file."
        super().__init__(message)


class GenerationError(MonorepoBuilderError):
    """Raised when template generation fails.

    This error occurs when:
    - Cookiecutter fails to generate the template
    - Post-generation hooks fail
    - File system operations fail during generation
    """

    def __init__(
        self,
        message: str,
        template_name: str | None = None,
        cause: Exception | None = None,
    ) -> None:
        """Initialize the exception.

        Args:
            message: Description of the generation error.
            template_name: Optional name of the template that failed.
            cause: Optional underlying exception that caused the error.
        """
        self.template_name = template_name
        self.cause = cause

        if template_name:
            full_message = f"Failed to generate template '{template_name}': {message}"
        else:
            full_message = f"Generation failed: {message}"

        super().__init__(full_message)


class TemplateSourceError(MonorepoBuilderError):
    """Raised when template source cannot be resolved.

    This error occurs when:
    - The metadata doesn't contain template source information
    - The fallback location doesn't exist
    - The specified source path doesn't exist

    Attributes:
        source: Optional template source configuration that failed.
        suggestions: List of actionable suggestions for resolving the error.
    """

    def __init__(
        self,
        message: str,
        source: object = None,
        suggestions: list[str] | None = None,
    ) -> None:
        """Initialize the exception.

        Args:
            message: Human-readable error description.
            source: Optional template source configuration that failed.
            suggestions: Optional list of actionable suggestions.
        """
        self.source = source
        self.suggestions = suggestions or [
            "Specify templates directory with --templates-dir",
            "Clone/symlink Cookiecutters to ~/.local/share/Cookiecutters",
            "Update .monorepo.yaml with template_source information",
        ]
        super().__init__(message)
