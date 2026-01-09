"""Tests for monorepo prompts."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from rich.console import Console

from monorepo_builder.core.models import EnvironmentConfig
from monorepo_builder.prompts.monorepo import MonorepoPrompter


class TestMonorepoPrompterInit:
    """Tests for MonorepoPrompter initialization."""

    def test_default_console(self) -> None:
        """Default console is created if not provided."""
        prompter = MonorepoPrompter()
        assert isinstance(prompter.console, Console)

    def test_custom_console(self) -> None:
        """Custom console is used if provided."""
        console = Console()
        prompter = MonorepoPrompter(console=console)
        assert prompter.console is console


class TestPromptName:
    """Tests for prompt_name method."""

    @patch("monorepo_builder.prompts.monorepo.questionary.text")
    def test_returns_valid_name(self, mock_text: MagicMock) -> None:
        """Returns the name entered by user."""
        mock_text.return_value.ask.return_value = "my-monorepo"

        prompter = MonorepoPrompter()
        result = prompter.prompt_name()

        assert result == "my-monorepo"
        mock_text.assert_called_once()

    @patch("monorepo_builder.prompts.monorepo.questionary.text")
    def test_uses_default_value(self, mock_text: MagicMock) -> None:
        """Uses provided default value."""
        mock_text.return_value.ask.return_value = "custom-name"

        prompter = MonorepoPrompter()
        prompter.prompt_name(default="custom-default")

        call_kwargs = mock_text.call_args[1]
        assert call_kwargs["default"] == "custom-default"

    @patch("monorepo_builder.prompts.monorepo.questionary.text")
    def test_raises_on_cancel(self, mock_text: MagicMock) -> None:
        """Raises KeyboardInterrupt when user cancels."""
        mock_text.return_value.ask.return_value = None

        prompter = MonorepoPrompter()

        with pytest.raises(KeyboardInterrupt):
            prompter.prompt_name()


class TestPromptLocation:
    """Tests for prompt_location method."""

    @patch("monorepo_builder.prompts.monorepo.questionary.path")
    def test_returns_path(self, mock_path: MagicMock, tmp_path: Path) -> None:
        """Returns Path object for the location."""
        location = tmp_path / "new-monorepo"
        mock_path.return_value.ask.return_value = str(location)

        prompter = MonorepoPrompter()
        result = prompter.prompt_location()

        assert isinstance(result, Path)
        assert result == location.resolve()

    @patch("monorepo_builder.prompts.monorepo.questionary.path")
    def test_uses_default_value(self, mock_path: MagicMock) -> None:
        """Uses provided default value."""
        mock_path.return_value.ask.return_value = "/some/path"

        prompter = MonorepoPrompter()
        prompter.prompt_location(default="/custom/path")

        call_kwargs = mock_path.call_args[1]
        assert call_kwargs["default"] == "/custom/path"

    @patch("monorepo_builder.prompts.monorepo.questionary.path")
    def test_raises_on_cancel(self, mock_path: MagicMock) -> None:
        """Raises KeyboardInterrupt when user cancels."""
        mock_path.return_value.ask.return_value = None

        prompter = MonorepoPrompter()

        with pytest.raises(KeyboardInterrupt):
            prompter.prompt_location()


class TestPromptEnvironmentOptions:
    """Tests for prompt_environment_options method."""

    @patch("monorepo_builder.prompts.monorepo.questionary.confirm")
    @patch("monorepo_builder.prompts.monorepo.questionary.text")
    def test_returns_environment_config(
        self, mock_text: MagicMock, mock_confirm: MagicMock
    ) -> None:
        """Returns EnvironmentConfig with user choices."""
        mock_text.return_value.ask.return_value = "3.12"
        mock_confirm.return_value.ask.side_effect = [True, False]  # mise, spack

        prompter = MonorepoPrompter()
        result = prompter.prompt_environment_options()

        assert isinstance(result, EnvironmentConfig)
        assert result.python_version == "3.12"
        assert result.use_mise is True
        assert result.use_spack is False

    @patch("monorepo_builder.prompts.monorepo.questionary.confirm")
    @patch("monorepo_builder.prompts.monorepo.questionary.text")
    def test_uses_custom_defaults(
        self, mock_text: MagicMock, mock_confirm: MagicMock
    ) -> None:
        """Uses provided default values."""
        mock_text.return_value.ask.return_value = "3.11"
        mock_confirm.return_value.ask.side_effect = [False, True]

        prompter = MonorepoPrompter()
        prompter.prompt_environment_options(
            default_python_version="3.11",
            default_use_mise=False,
            default_use_spack=True,
        )

        # Check text was called with custom default
        text_kwargs = mock_text.call_args[1]
        assert text_kwargs["default"] == "3.11"

    @patch("monorepo_builder.prompts.monorepo.questionary.text")
    def test_raises_on_python_version_cancel(self, mock_text: MagicMock) -> None:
        """Raises KeyboardInterrupt when user cancels Python version prompt."""
        mock_text.return_value.ask.return_value = None

        prompter = MonorepoPrompter()

        with pytest.raises(KeyboardInterrupt):
            prompter.prompt_environment_options()

    @patch("monorepo_builder.prompts.monorepo.questionary.confirm")
    @patch("monorepo_builder.prompts.monorepo.questionary.text")
    def test_raises_on_mise_cancel(
        self, mock_text: MagicMock, mock_confirm: MagicMock
    ) -> None:
        """Raises KeyboardInterrupt when user cancels mise prompt."""
        mock_text.return_value.ask.return_value = "3.12"
        mock_confirm.return_value.ask.return_value = None

        prompter = MonorepoPrompter()

        with pytest.raises(KeyboardInterrupt):
            prompter.prompt_environment_options()


class TestPromptFullConfig:
    """Tests for prompt_full_config method."""

    @patch("monorepo_builder.prompts.monorepo.questionary.confirm")
    @patch("monorepo_builder.prompts.monorepo.questionary.path")
    @patch("monorepo_builder.prompts.monorepo.questionary.text")
    def test_returns_complete_config(
        self,
        mock_text: MagicMock,
        mock_path: MagicMock,
        mock_confirm: MagicMock,
        tmp_path: Path,
    ) -> None:
        """Returns tuple of (name, path, environment_config)."""
        location = tmp_path / "test-monorepo"
        mock_text.return_value.ask.side_effect = ["test-monorepo", "3.12"]
        mock_path.return_value.ask.return_value = str(location)
        mock_confirm.return_value.ask.side_effect = [True, False]

        prompter = MonorepoPrompter()
        name, path, env = prompter.prompt_full_config()

        assert name == "test-monorepo"
        assert path == location.resolve()
        assert isinstance(env, EnvironmentConfig)


class TestConfirmConfiguration:
    """Tests for confirm_configuration method."""

    @patch("monorepo_builder.prompts.monorepo.questionary.confirm")
    def test_returns_true_on_confirm(
        self, mock_confirm: MagicMock, tmp_path: Path
    ) -> None:
        """Returns True when user confirms."""
        mock_confirm.return_value.ask.return_value = True

        prompter = MonorepoPrompter()
        env = EnvironmentConfig()
        result = prompter.confirm_configuration("test", tmp_path, env)

        assert result is True

    @patch("monorepo_builder.prompts.monorepo.questionary.confirm")
    def test_returns_false_on_decline(
        self, mock_confirm: MagicMock, tmp_path: Path
    ) -> None:
        """Returns False when user declines."""
        mock_confirm.return_value.ask.return_value = False

        prompter = MonorepoPrompter()
        env = EnvironmentConfig()
        result = prompter.confirm_configuration("test", tmp_path, env)

        assert result is False

    @patch("monorepo_builder.prompts.monorepo.questionary.confirm")
    def test_raises_on_cancel(self, mock_confirm: MagicMock, tmp_path: Path) -> None:
        """Raises KeyboardInterrupt when user cancels."""
        mock_confirm.return_value.ask.return_value = None

        prompter = MonorepoPrompter()
        env = EnvironmentConfig()

        with pytest.raises(KeyboardInterrupt):
            prompter.confirm_configuration("test", tmp_path, env)
