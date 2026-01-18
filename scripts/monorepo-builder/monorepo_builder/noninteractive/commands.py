"""Non-interactive command implementations for monorepo-builder."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from rich.console import Console

from monorepo_builder.core.builder import MonorepoBuilder
from monorepo_builder.core.exceptions import (
    InvalidConfigurationError,
    MonorepoNotFoundError,
)
from monorepo_builder.core.models import EnvironmentConfig, MonorepoConfig, SubprojectConfig
from monorepo_builder.metadata.reader import MetadataReader
from monorepo_builder.metadata.writer import MetadataWriter
from monorepo_builder.noninteractive.config_models import SubprojectFileConfig
from monorepo_builder.noninteractive.config_parser import ConfigParser
from monorepo_builder.output.root_files import RootFileGenerator
from monorepo_builder.templates.discovery import TemplateDiscovery
from monorepo_builder.templates.source_detector import TemplateSourceDetector
from monorepo_builder.templates.source_resolver import TemplateSourceResolver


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

    def add_project(
        self,
        monorepo_dir: Path,
        template: str | None,
        name: str | None,
        path: str | None,
        args: dict[str, str],
        tool_versions: dict[str, str],
        tool_sources: dict[str, str],
        run_update_prek: bool,
        run_validate: bool,
        no_hooks: bool,
        dependencies: list[str],
        templates_dir: Path | None,
        config_file: Path | None,
    ) -> Path:
        """Add a subproject to an existing monorepo non-interactively.

        Args:
            monorepo_dir: Path to the existing monorepo.
            template: Template name (required unless config_file is provided).
            name: Subproject name (required unless config_file is provided).
            path: Subproject path within the monorepo (defaults to name).
            args: Cookiecutter template arguments.
            tool_versions: Tool version specifications.
            tool_sources: Tool source preferences.
            run_update_prek: Whether to run 'just update-prek' after generation.
            run_validate: Whether to run 'just validate' after generation.
            no_hooks: Whether to skip cookiecutter hooks.
            dependencies: Names of other subprojects this one depends on.
            templates_dir: Path to templates directory.
            config_file: Path to TOML configuration file for this subproject.

        Returns:
            Path to the created subproject.

        Raises:
            MonorepoNotFoundError: If the monorepo doesn't exist.
            InvalidConfigurationError: If the configuration is invalid.
        """
        monorepo_dir = monorepo_dir.resolve()

        # Verify monorepo exists
        from monorepo_builder.metadata.schema import MONOREPO_METADATA_FILENAME

        metadata_path = monorepo_dir / MONOREPO_METADATA_FILENAME
        if not metadata_path.exists():
            raise MonorepoNotFoundError(str(monorepo_dir))

        # Load configuration from file if provided
        subproject_config: SubprojectFileConfig | None = None
        if config_file is not None:
            parser = ConfigParser()
            subproject_config = parser.parse_subproject_config(config_file)

        # Determine effective values (CLI args override config file)
        effective_template = template or (subproject_config.template if subproject_config else None)
        effective_name = name or (subproject_config.name if subproject_config else None)
        effective_path = path or (subproject_config.effective_path if subproject_config else None)
        effective_dependencies = dependencies or (
            list(subproject_config.dependencies) if subproject_config else []
        )

        # Validate required fields
        if not effective_template:
            raise InvalidConfigurationError(
                "Template is required. Provide --template or use --config.",
                field="template",
            )
        if not effective_name:
            raise InvalidConfigurationError(
                "Subproject name is required. Provide --name or use --config.",
                field="name",
            )

        # Default path to name if not specified
        if not effective_path:
            effective_path = effective_name

        # Merge cookiecutter arguments
        effective_args: dict[str, str] = {}
        if subproject_config:
            effective_args.update({k: str(v) for k, v in subproject_config.cookiecutter.items()})
        effective_args.update(args)

        # Merge tool versions
        effective_tool_versions: dict[str, str] = {}
        if subproject_config:
            for tool_name in subproject_config.tools:
                version = subproject_config.get_tool_version(tool_name)
                if version:
                    effective_tool_versions[tool_name] = version
        effective_tool_versions.update(tool_versions)

        # Merge tool sources
        effective_tool_sources: dict[str, str] = {}
        if subproject_config:
            for tool_name in subproject_config.tools:
                source = subproject_config.get_tool_source(tool_name)
                if source:
                    effective_tool_sources[tool_name] = source
        effective_tool_sources.update(tool_sources)

        # Determine post-generation actions
        effective_run_update_prek = run_update_prek or (
            subproject_config.post_generation.run_update_prek if subproject_config else False
        )
        effective_run_validate = run_validate or (
            subproject_config.post_generation.run_validate if subproject_config else False
        )

        # Resolve templates directory
        resolved_templates_dir = self._resolve_templates_dir(monorepo_dir, templates_dir)

        # Read existing metadata to validate dependencies
        metadata_reader = MetadataReader()
        metadata = metadata_reader.read(monorepo_dir)
        existing_projects = set(metadata.projects.keys())

        # Validate dependencies exist
        for dep in effective_dependencies:
            if dep not in existing_projects:
                raise InvalidConfigurationError(
                    f"Dependency '{dep}' does not exist in the monorepo. "
                    f"Existing projects: {', '.join(sorted(existing_projects)) or 'none'}",
                    field="dependencies",
                    value=dep,
                )

        # Build template context with tool versions
        template_context = dict(effective_args)
        for tool_name, version in effective_tool_versions.items():
            # Add version as private variable (e.g., _python_version)
            template_context[f"_{tool_name}_version"] = version

        # Create SubprojectConfig
        subproject = SubprojectConfig(
            name=effective_name,
            template=effective_template,
            path=Path(effective_path),
            dependencies=effective_dependencies,
            template_context=template_context,
        )

        # Create builder and add subproject
        discovery = TemplateDiscovery(resolved_templates_dir)
        builder = MonorepoBuilder(
            console=self._console,
            templates_dir=resolved_templates_dir,
            discovery=discovery,
        )

        result = builder.add_subproject(
            monorepo_path=monorepo_dir,
            subproject=subproject,
            accept_hooks=not no_hooks,
        )

        if not result.success:
            errors_str = "; ".join(result.errors)
            raise InvalidConfigurationError(
                f"Failed to add subproject: {errors_str}",
                field="subproject",
                value=effective_name,
            )

        subproject_path = monorepo_dir / effective_path

        # Run post-generation actions
        if effective_run_update_prek:
            self._run_just_action(subproject_path, "update-prek")

        if effective_run_validate:
            self._run_just_action(subproject_path, "validate")

        return subproject_path

    def _resolve_templates_dir(
        self,
        monorepo_dir: Path,
        templates_dir: Path | None,
    ) -> Path:
        """Resolve the templates directory from explicit path or monorepo metadata."""
        if templates_dir is not None:
            resolved = templates_dir.resolve()
            if not resolved.exists():
                raise InvalidConfigurationError(
                    f"Templates directory does not exist: {resolved}",
                    field="templates_dir",
                    value=str(resolved),
                )
            return resolved

        # Try to detect from monorepo metadata
        try:
            metadata_reader = MetadataReader()
            metadata = metadata_reader.read(monorepo_dir)

            source_detector = TemplateSourceDetector()
            source_config = source_detector.detect(metadata)

            source_resolver = TemplateSourceResolver()
            return source_resolver.resolve(source_config)
        except Exception:
            # Fall back to auto-detection
            try:
                discovery = TemplateDiscovery()
                return discovery.templates_dir
            except FileNotFoundError as e:
                raise InvalidConfigurationError(
                    "Could not find templates directory. "
                    "Provide --templates-dir or ensure template_source is set in .monorepo.yaml.",
                    field="templates_dir",
                ) from e

    def _run_just_action(self, working_dir: Path, action: str) -> None:
        """Run a just action in the specified directory."""
        justfile = working_dir / "justfile"
        if not justfile.exists():
            self._console.print(
                f"[yellow]Warning: No justfile found in {working_dir}, "
                f"skipping 'just {action}'[/yellow]"
            )
            return

        try:
            self._console.print(f"[dim]Running 'just {action}' in {working_dir}...[/dim]")
            subprocess.run(
                ["just", action],
                cwd=working_dir,
                check=True,
                capture_output=True,
                text=True,
            )
            self._console.print(f"[green]✓ 'just {action}' completed successfully[/green]")
        except subprocess.CalledProcessError as e:
            self._console.print(
                f"[yellow]Warning: 'just {action}' failed: {e.stderr or e.stdout}[/yellow]"
            )
        except FileNotFoundError:
            self._console.print(
                "[yellow]Warning: 'just' command not found, "
                "skipping post-generation action[/yellow]"
            )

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
