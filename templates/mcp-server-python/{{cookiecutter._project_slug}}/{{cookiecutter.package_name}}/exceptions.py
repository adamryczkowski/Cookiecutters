"""Custom exceptions for the MCP server.

This module defines application-specific exceptions for better error handling.
"""


class MCPServerError(Exception):
    """Base exception for all MCP server errors."""

    def __init__(self, message: str, details: str | None = None) -> None:
        """Initialize the exception.

        Args:
            message: Human-readable error message.
            details: Optional additional details about the error.
        """
        super().__init__(message)
        self.message = message
        self.details = details


class ConfigurationError(MCPServerError):
    """Raised when there is a configuration error."""


class ValidationError(MCPServerError):
    """Raised when input validation fails."""


class ResourceNotFoundError(MCPServerError):
    """Raised when a requested resource is not found."""


class ToolExecutionError(MCPServerError):
    """Raised when a tool fails to execute."""


class TransportError(MCPServerError):
    """Raised when there is a transport-related error."""
