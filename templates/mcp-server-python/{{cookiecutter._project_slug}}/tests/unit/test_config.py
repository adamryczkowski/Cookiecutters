"""Unit tests for configuration module."""

import pytest

from {{ cookiecutter.package_name }}.config import Settings, settings


class TestSettings:
    """Tests for the Settings class."""

    def test_default_settings(self) -> None:
        """Test that default settings are loaded correctly."""
        assert settings.mcp_server_name == "{{ cookiecutter._project_slug }}"
        assert settings.mcp_server_port == {{ cookiecutter.mcp_server_port }}
        assert settings.log_level == "INFO"
        assert settings.debug_mode is False

    def test_settings_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that settings can be overridden via environment variables."""
        monkeypatch.setenv("{{ cookiecutter.package_name | upper }}_MCP_SERVER_NAME", "custom-server")
        monkeypatch.setenv("{{ cookiecutter.package_name | upper }}_DEBUG_MODE", "true")

        # Create new settings instance to pick up env vars
        new_settings = Settings()

        assert new_settings.mcp_server_name == "custom-server"
        assert new_settings.debug_mode is True

    def test_settings_port_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that port can be set via environment variable."""
        monkeypatch.setenv("{{ cookiecutter.package_name | upper }}_MCP_SERVER_PORT", "9999")

        new_settings = Settings()

        assert new_settings.mcp_server_port == 9999
