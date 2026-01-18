"""Non-interactive command implementations for monorepo-builder."""

from __future__ import annotations

import shutil
from pathlib import Path

from rich.console import Console

from monorepo_builder.core.exceptions import InvalidConfigurationError
from monorepo_builder.core.models import EnvironmentConfig, MonorepoConfig
from monorepo_builder.metadata.writer import MetadataWriter
from monorepo_builder.output.root_files import RootFileGenerator
from monorepo_builder.templates.discovery import TemplateDiscovery


class NonInteractiveCommands:
    """Implementation of non-interactive CLI commands."""

    def __init__(
        self,
        console: Console | None = None,
        metadata_writer: MetadataWriter | None = None,
        root_file_generator: RootFileGenerator | None = None,
    ) -> None:
        self._console = console or Console()
        self._metadata_writer = metadata_writer or MetadataWriter()
        self._root_file_generator = root_file_generator or RootFileGenerator()

    def init_monorepo(
        self,
        directory: Path,
        name: str | None,
        python_version: str,
        use_spack: bool,
        use_mise: bool,
        templates_dir: Path | None,
        force: bool,
    ) -> Path:
        """Initialize an empty monorepo structure.

        Args:
            directory: Path where the monorepo will be created (must not exist unless force=True).
            name: Monorepo name (defaults to directory name).
            python_version: Python version to use.
            use_spack: Whether to enable Spack for environment management.
            use_mise: Whether to enable mise for environment management.
            templates_dir: Path to templates directory (for template_source in metadata).
            force: If True, overwrite existing directory.

        Returns:
            Path to the created monorepo.

        Raises:
            InvalidConfigurationError: If the directory exists and force is False,
                or if the configuration is invalid.
        """
        directory = directory.resolve()

        # Validate directory doesn't exist (unless force)
        if directory.exists():
            if force:
                shutil.rmtree(directory)
            else:
                raise InvalidConfigurationError(
                    f"Directory already exists: {directory}. Use --force to overwrite.",
                    field="directory",
                    value=str(directory),
                )

        # Determine monorepo name
        monorepo_name = name if name else directory.name
        # Normalize name to be valid (lowercase, replace spaces with hyphens)
        monorepo_name = monorepo_name.lower().replace(" ", "-")

        # Validate name format
        if not monorepo_name or not monorepo_name[0].isalpha():
            raise InvalidConfigurationError(
                f"Monorepo name '{monorepo_name}' must start with a letter",
                field="name",
                value=monorepo_name,
            )

        # Create the directory
        directory.mkdir(parents=True, exist_ok=True)

        # Create environment config
        environment = EnvironmentConfig(
            python_version=python_version,
            use_spack=use_spack,
            use_mise=use_mise,
        )

        # Create monorepo config (empty, no subprojects)
        config = MonorepoConfig(
            name=monorepo_name,
            path=directory,
            subprojects=[],
            environment=environment,
        )

        # Resolve templates directory for template_source
        resolved_templates_dir: Path | None = None
        if templates_dir is not None:
            resolved_templates_dir = templates_dir.resolve()
        else:
            # Try to auto-detect templates directory
            try:
                discovery = TemplateDiscovery()
                resolved_templates_dir = discovery.templates_dir
            except FileNotFoundError:
                pass

        # Generate root files (justfile, .pre-commit-config.yaml, etc.)
        self._root_file_generator.generate_all(config, directory)

        # Update .monorepo.yaml with template_source if we have a templates directory
        if resolved_templates_dir is not None:
            self._update_metadata_with_template_source(directory, resolved_templates_dir)

        return directory

    def _update_metadata_with_template_source(
        self,
        monorepo_path: Path,
        templates_dir: Path,
    ) -> None:
        """Update .monorepo.yaml with template_source information."""
        from monorepo_builder.config.yaml_processor import YAMLProcessor
        from monorepo_builder.metadata.schema import MONOREPO_METADATA_FILENAME

        yaml_processor = YAMLProcessor()
        metadata_path = monorepo_path / MONOREPO_METADATA_FILENAME

        if metadata_path.exists():
            data = yaml_processor.read(metadata_path)

            # Add template_source section
            from ruamel.yaml.comments import CommentedMap

            template_source = CommentedMap()
            template_source["type"] = "local"
            template_source["path"] = str(templates_dir)
            data["template_source"] = template_source

            yaml_processor.write(metadata_path, data)
