"""Configuration management using Pydantic Settings.

This module provides centralized configuration with environment variable support.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support.

    Environment variables are prefixed with {{ cookiecutter.package_name | upper }}_.
    For example: {{ cookiecutter.package_name | upper }}_MCP_SERVER_NAME
    """

    model_config = SettingsConfigDict(
        env_prefix="{{ cookiecutter.package_name | upper }}_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Server configuration
    mcp_server_name: str = "{{ cookiecutter._project_slug }}"
    mcp_server_port: int = {{ cookiecutter.mcp_server_port }}

    # Logging configuration
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # Feature flags
    debug_mode: bool = False


# Global settings instance
settings = Settings()
