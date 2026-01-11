"""Monorepo-level interactive prompts."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import questionary
from rich.console import Console

from monorepo_builder.core.models import EnvironmentConfig
from monorepo_builder.prompts.validators import (
    validate_monorepo_name,
    validate_path_not_exists,
)

if TYPE_CHECKING:
    pass


class MonorepoPrompter:
    """Handles interactive prompts for monorepo configuration.

    This class provides methods to interactively prompt users for
    monorepo-level configuration such as name, location, and
    environment settings.

    Attributes:
        console: Rich console for styled output.
    """

    def __init__(self, console: Console | None = None) -> None:
        """Initialize the prompter.

        Args:
            console: Optional Rich console for output. If not provided,
                a new console will be created.
        """
        self.console = console or Console()

    def prompt_name(self, default: str = "my-monorepo") -> str:
        """Prompt for the monorepo name.

        Args:
            default: Default name to suggest.

        Returns:
            The validated monorepo name.

        Raises:
            KeyboardInterrupt: If the user cancels the prompt.
        """
        result = questionary.text(
            "What is the name of your monorepo?",
            default=default,
            validate=validate_monorepo_name,
            instruction="(lowercase, letters/numbers/hyphens/underscores)",
        ).ask()

        if result is None:
            raise KeyboardInterrupt("User cancelled the prompt")

        return result

    def prompt_location(self, default: str | None = None) -> Path:
        """Prompt for the monorepo location.

        Args:
            default: Default path to suggest. If None, uses current directory.

        Returns:
            The validated path where the monorepo will be created.

        Raises:
            KeyboardInterrupt: If the user cancels the prompt.
        """
        default_path = default or str(Path.cwd())

        result = questionary.path(
            "Where should the monorepo be created?",
            default=default_path,
            only_directories=True,
            validate=validate_path_not_exists,
        ).ask()

        if result is None:
            raise KeyboardInterrupt("User cancelled the prompt")

        return Path(result).expanduser().resolve()

    def prompt_environment_options(
        self,
        default_use_mise: bool = True,
        default_use_spack: bool = False,
    ) -> EnvironmentConfig:
        """Prompt for environment configuration options.

        Note: Python version is not prompted because a pure monorepo should not
        depend on any specific language version. When Python is used for
        instrumentation (e.g., pre-commit hooks), it must be compatible with
        any Python >= 3.12.

        Args:
            default_use_mise: Default value for mise usage.
            default_use_spack: Default value for Spack usage.

        Returns:
            EnvironmentConfig with the user's choices.

        Raises:
            KeyboardInterrupt: If the user cancels any prompt.
        """
        # Python version is fixed to "3.12" as minimum - no prompt needed
        # The monorepo instrumentation must be compatible with Python >= 3.12
        python_version = "3.12"

        # Prompt for mise usage
        use_mise = questionary.confirm(
            "Use mise for tool version management?",
            default=default_use_mise,
        ).ask()

        if use_mise is None:
            raise KeyboardInterrupt("User cancelled the prompt")

        # Prompt for Spack usage
        use_spack = questionary.confirm(
            "Use Spack for environment management?",
            default=default_use_spack,
        ).ask()

        if use_spack is None:
            raise KeyboardInterrupt("User cancelled the prompt")

        return EnvironmentConfig(
            python_version=python_version,
            use_mise=use_mise,
            use_spack=use_spack,
        )

    def prompt_full_config(
        self,
        default_name: str = "my-monorepo",
        default_location: str | None = None,
        cookiecutters_root: Path | None = None,
    ) -> tuple[str, Path, EnvironmentConfig]:
        """Prompt for complete monorepo configuration.

        This is a convenience method that prompts for all monorepo-level
        configuration in sequence.

        Args:
            default_name: Default monorepo name.
            default_location: Default location path.
            cookiecutters_root: Root of the Cookiecutters repository. If provided,
                the default location will be the parent directory of this path.

        Returns:
            Tuple of (name, path, environment_config).

        Raises:
            KeyboardInterrupt: If the user cancels any prompt.
        """
        self.console.print()
        self.console.print("[bold blue]Monorepo Configuration[/bold blue]")
        self.console.print()

        name = self.prompt_name(default=default_name)

        # Use the name as the directory name within the location
        # Priority: explicit default_location > parent of cookiecutters_root > cwd
        if default_location:
            suggested_path = str(Path(default_location) / name)
        elif cookiecutters_root:
            # Default to parent of Cookiecutters repository
            suggested_path = str(cookiecutters_root.parent / name)
        else:
            suggested_path = str(Path.cwd() / name)

        location = self.prompt_location(default=suggested_path)

        self.console.print()
        self.console.print("[bold blue]Environment Configuration[/bold blue]")
        self.console.print()

        environment = self.prompt_environment_options()

        return name, location, environment

    def confirm_configuration(
        self,
        name: str,
        path: Path,
        environment: EnvironmentConfig,
    ) -> bool:
        """Display configuration summary and ask for confirmation.

        Args:
            name: Monorepo name.
            path: Monorepo path.
            environment: Environment configuration.

        Returns:
            True if the user confirms, False otherwise.

        Raises:
            KeyboardInterrupt: If the user cancels the prompt.
        """
        self.console.print()
        self.console.print("[bold]Configuration Summary:[/bold]")
        self.console.print(f"  Name: [green]{name}[/green]")
        self.console.print(f"  Path: [green]{path}[/green]")
        self.console.print(f"  Python: [green]{environment.python_version}[/green]")
        self.console.print(f"  Use mise: [green]{environment.use_mise}[/green]")
        self.console.print(f"  Use Spack: [green]{environment.use_spack}[/green]")
        self.console.print()

        result = questionary.confirm(
            "Create monorepo with this configuration?",
            default=True,
        ).ask()

        if result is None:
            raise KeyboardInterrupt("User cancelled the prompt")

        return result
