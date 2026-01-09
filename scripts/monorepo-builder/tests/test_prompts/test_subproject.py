"""Tests for subproject prompts."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from rich.console import Console

from monorepo_builder.core.models import SubprojectConfig
from monorepo_builder.prompts.subproject import SubprojectPrompter
from monorepo_builder.templates.discovery import TemplateCategory, TemplateInfo


@pytest.fixture
def sample_templates() -> list[TemplateInfo]:
    """Create sample templates for testing."""
    return [
        TemplateInfo(
            name="simple-python-1",
            path=Path("/templates/simple-python-1"),
            description="Simple Python project",
            category=TemplateCategory.PYTHON,
            variables={"project_name": "my-project", "author": "Test Author"},
        ),
        TemplateInfo(
            name="bash",
            path=Path("/templates/bash"),
            description="Bash script project",
            category=TemplateCategory.SHELL,
            variables={"project_name": "my-script"},
        ),
    ]


class TestSubprojectPrompterInit:
    """Tests for SubprojectPrompter initialization."""

    def test_default_console(self) -> None:
        """Default console is created if not provided."""
        prompter = SubprojectPrompter()
        assert isinstance(prompter.console, Console)

    def test_custom_console(self) -> None:
        """Custom console is used if provided."""
        console = Console()
        prompter = SubprojectPrompter(console=console)
        assert prompter.console is console

    def test_default_existing_names(self) -> None:
        """Default existing_names is empty set."""
        prompter = SubprojectPrompter()
        assert prompter.existing_names == set()

    def test_custom_existing_names(self) -> None:
        """Custom existing_names is used if provided."""
        existing = {"lib-core", "app-main"}
        prompter = SubprojectPrompter(existing_names=existing)
        assert prompter.existing_names == existing


class TestPromptTemplateSelection:
    """Tests for prompt_template_selection method."""

    @patch("monorepo_builder.prompts.subproject.questionary.select")
    def test_returns_selected_template(
        self, mock_select: MagicMock, sample_templates: list[TemplateInfo]
    ) -> None:
        """Returns the template selected by user."""
        mock_select.return_value.ask.return_value = sample_templates[0]

        prompter = SubprojectPrompter()
        result = prompter.prompt_template_selection(sample_templates)

        assert result == sample_templates[0]
        mock_select.assert_called_once()

    @patch("monorepo_builder.prompts.subproject.questionary.select")
    def test_raises_on_cancel(
        self, mock_select: MagicMock, sample_templates: list[TemplateInfo]
    ) -> None:
        """Raises KeyboardInterrupt when user cancels."""
        mock_select.return_value.ask.return_value = None

        prompter = SubprojectPrompter()

        with pytest.raises(KeyboardInterrupt):
            prompter.prompt_template_selection(sample_templates)

    def test_raises_on_empty_templates(self) -> None:
        """Raises ValueError when no templates available."""
        prompter = SubprojectPrompter()

        with pytest.raises(ValueError, match="No templates available"):
            prompter.prompt_template_selection([])


class TestPromptSubprojectName:
    """Tests for prompt_subproject_name method."""

    @patch("monorepo_builder.prompts.subproject.questionary.text")
    def test_returns_valid_name(self, mock_text: MagicMock) -> None:
        """Returns the name entered by user."""
        mock_text.return_value.ask.return_value = "lib-core"

        prompter = SubprojectPrompter()
        result = prompter.prompt_subproject_name()

        assert result == "lib-core"

    @patch("monorepo_builder.prompts.subproject.questionary.text")
    def test_uses_default_from_template(self, mock_text: MagicMock) -> None:
        """Derives default from template name."""
        mock_text.return_value.ask.return_value = "simple"

        prompter = SubprojectPrompter()
        prompter.prompt_subproject_name(template_name="simple-python-1")

        call_kwargs = mock_text.call_args[1]
        assert call_kwargs["default"] == "simple"

    @patch("monorepo_builder.prompts.subproject.questionary.text")
    def test_ensures_unique_default(self, mock_text: MagicMock) -> None:
        """Generates unique default when name already exists."""
        mock_text.return_value.ask.return_value = "simple_1"

        prompter = SubprojectPrompter(existing_names={"simple"})
        prompter.prompt_subproject_name(template_name="simple-python-1")

        call_kwargs = mock_text.call_args[1]
        assert call_kwargs["default"] == "simple_1"

    @patch("monorepo_builder.prompts.subproject.questionary.text")
    def test_raises_on_cancel(self, mock_text: MagicMock) -> None:
        """Raises KeyboardInterrupt when user cancels."""
        mock_text.return_value.ask.return_value = None

        prompter = SubprojectPrompter()

        with pytest.raises(KeyboardInterrupt):
            prompter.prompt_subproject_name()


class TestPromptSubprojectPath:
    """Tests for prompt_subproject_path method."""

    @patch("monorepo_builder.prompts.subproject.questionary.text")
    def test_returns_path(self, mock_text: MagicMock) -> None:
        """Returns Path object for the subproject path."""
        mock_text.return_value.ask.return_value = "lib-core"

        prompter = SubprojectPrompter()
        result = prompter.prompt_subproject_path()

        assert isinstance(result, Path)
        assert result == Path("lib-core")

    @patch("monorepo_builder.prompts.subproject.questionary.text")
    def test_uses_name_as_default(self, mock_text: MagicMock) -> None:
        """Uses subproject name as default path."""
        mock_text.return_value.ask.return_value = "my-lib"

        prompter = SubprojectPrompter()
        prompter.prompt_subproject_path(subproject_name="my-lib")

        call_kwargs = mock_text.call_args[1]
        assert call_kwargs["default"] == "my-lib"

    @patch("monorepo_builder.prompts.subproject.questionary.text")
    def test_raises_on_cancel(self, mock_text: MagicMock) -> None:
        """Raises KeyboardInterrupt when user cancels."""
        mock_text.return_value.ask.return_value = None

        prompter = SubprojectPrompter()

        with pytest.raises(KeyboardInterrupt):
            prompter.prompt_subproject_path()


class TestPromptTemplateContext:
    """Tests for prompt_template_context method."""

    @patch("monorepo_builder.prompts.subproject.questionary.text")
    def test_prompts_for_public_variables(
        self, mock_text: MagicMock, sample_templates: list[TemplateInfo]
    ) -> None:
        """Prompts for public (non-private) variables."""
        mock_text.return_value.ask.return_value = "Custom Author"

        prompter = SubprojectPrompter()
        result = prompter.prompt_template_context(sample_templates[0])

        # Should prompt for 'author' but skip 'project_name'
        assert "author" in result
        assert result["author"] == "Custom Author"

    def test_returns_empty_for_no_public_vars(self) -> None:
        """Returns empty dict when no public variables."""
        template = TemplateInfo(
            name="test",
            path=Path("/test"),
            description="Test",
            category=TemplateCategory.PYTHON,
            variables={"_private": "value"},
        )

        prompter = SubprojectPrompter()
        result = prompter.prompt_template_context(template)

        assert result == {}

    @patch("monorepo_builder.prompts.subproject.questionary.select")
    def test_handles_list_variables(self, mock_select: MagicMock) -> None:
        """Uses select for list-type variables."""
        mock_select.return_value.ask.return_value = "option1"

        template = TemplateInfo(
            name="test",
            path=Path("/test"),
            description="Test",
            category=TemplateCategory.PYTHON,
            variables={"choice": ["option1", "option2"]},
        )

        prompter = SubprojectPrompter()
        result = prompter.prompt_template_context(template)

        assert result["choice"] == "option1"
        mock_select.assert_called_once()

    @patch("monorepo_builder.prompts.subproject.questionary.confirm")
    def test_handles_bool_variables(self, mock_confirm: MagicMock) -> None:
        """Uses confirm for boolean variables."""
        mock_confirm.return_value.ask.return_value = True

        template = TemplateInfo(
            name="test",
            path=Path("/test"),
            description="Test",
            category=TemplateCategory.PYTHON,
            variables={"use_feature": False},
        )

        prompter = SubprojectPrompter()
        result = prompter.prompt_template_context(template)

        assert result["use_feature"] is True
        mock_confirm.assert_called_once()


class TestPromptAddAnother:
    """Tests for prompt_add_another method."""

    @patch("monorepo_builder.prompts.subproject.questionary.confirm")
    def test_returns_true_on_yes(self, mock_confirm: MagicMock) -> None:
        """Returns True when user says yes."""
        mock_confirm.return_value.ask.return_value = True

        prompter = SubprojectPrompter()
        result = prompter.prompt_add_another()

        assert result is True

    @patch("monorepo_builder.prompts.subproject.questionary.confirm")
    def test_returns_false_on_no(self, mock_confirm: MagicMock) -> None:
        """Returns False when user says no."""
        mock_confirm.return_value.ask.return_value = False

        prompter = SubprojectPrompter()
        result = prompter.prompt_add_another()

        assert result is False

    @patch("monorepo_builder.prompts.subproject.questionary.confirm")
    def test_raises_on_cancel(self, mock_confirm: MagicMock) -> None:
        """Raises KeyboardInterrupt when user cancels."""
        mock_confirm.return_value.ask.return_value = None

        prompter = SubprojectPrompter()

        with pytest.raises(KeyboardInterrupt):
            prompter.prompt_add_another()


class TestPromptSubprojectConfig:
    """Tests for prompt_subproject_config method."""

    @patch("monorepo_builder.prompts.subproject.questionary.text")
    @patch("monorepo_builder.prompts.subproject.questionary.select")
    def test_returns_subproject_config(
        self,
        mock_select: MagicMock,
        mock_text: MagicMock,
        sample_templates: list[TemplateInfo],
    ) -> None:
        """Returns SubprojectConfig with user choices."""
        mock_select.return_value.ask.return_value = sample_templates[0]
        mock_text.return_value.ask.side_effect = [
            "lib-core",  # name
            "lib-core",  # path
            "Test Author",  # author variable
        ]

        prompter = SubprojectPrompter()
        result = prompter.prompt_subproject_config(sample_templates)

        assert isinstance(result, SubprojectConfig)
        assert result.name == "lib-core"
        assert result.template == "simple-python-1"
        assert result.path == Path("lib-core")

    @patch("monorepo_builder.prompts.subproject.questionary.text")
    @patch("monorepo_builder.prompts.subproject.questionary.select")
    def test_adds_name_to_existing(
        self,
        mock_select: MagicMock,
        mock_text: MagicMock,
        sample_templates: list[TemplateInfo],
    ) -> None:
        """Adds the new name to existing_names set."""
        mock_select.return_value.ask.return_value = sample_templates[0]
        mock_text.return_value.ask.side_effect = [
            "new-lib",
            "new-lib",
            "Author",
        ]

        prompter = SubprojectPrompter()
        prompter.prompt_subproject_config(sample_templates)

        assert "new-lib" in prompter.existing_names


class TestPromptMultipleSubprojects:
    """Tests for prompt_multiple_subprojects method."""

    @patch("monorepo_builder.prompts.subproject.questionary.confirm")
    @patch("monorepo_builder.prompts.subproject.questionary.text")
    @patch("monorepo_builder.prompts.subproject.questionary.select")
    def test_returns_list_of_configs(
        self,
        mock_select: MagicMock,
        mock_text: MagicMock,
        mock_confirm: MagicMock,
        sample_templates: list[TemplateInfo],
    ) -> None:
        """Returns list of SubprojectConfig objects."""
        mock_select.return_value.ask.return_value = sample_templates[0]
        mock_text.return_value.ask.side_effect = [
            "lib-1",
            "lib-1",
            "Author",
        ]
        mock_confirm.return_value.ask.return_value = False  # Don't add another

        prompter = SubprojectPrompter()
        result = prompter.prompt_multiple_subprojects(sample_templates)

        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], SubprojectConfig)

    @patch("monorepo_builder.prompts.subproject.questionary.confirm")
    @patch("monorepo_builder.prompts.subproject.questionary.text")
    @patch("monorepo_builder.prompts.subproject.questionary.select")
    def test_enforces_minimum_subprojects(
        self,
        mock_select: MagicMock,
        mock_text: MagicMock,
        mock_confirm: MagicMock,
        sample_templates: list[TemplateInfo],
    ) -> None:
        """Continues prompting until minimum is reached."""
        mock_select.return_value.ask.return_value = sample_templates[0]
        mock_text.return_value.ask.side_effect = [
            "lib-1",
            "lib-1",
            "Author",
            "lib-2",
            "lib-2",
            "Author",
        ]
        mock_confirm.return_value.ask.return_value = False

        prompter = SubprojectPrompter()
        result = prompter.prompt_multiple_subprojects(
            sample_templates, min_subprojects=2
        )

        assert len(result) == 2


class TestDisplaySubprojectsSummary:
    """Tests for display_subprojects_summary method."""

    def test_displays_summary(self) -> None:
        """Displays summary without errors."""
        subprojects = [
            SubprojectConfig(
                name="lib-core",
                template="simple-python-1",
                path=Path("lib-core"),
                dependencies=[],
            ),
            SubprojectConfig(
                name="app-main",
                template="mcp-server-python",
                path=Path("app-main"),
                dependencies=["lib-core"],
            ),
        ]

        prompter = SubprojectPrompter()
        # Should not raise
        prompter.display_subprojects_summary(subprojects)
