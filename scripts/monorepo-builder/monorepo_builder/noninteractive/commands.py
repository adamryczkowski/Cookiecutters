"""Non-interactive command implementations for monorepo-builder."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from rich.console import Console

from monorepo_builder.core.builder import MonorepoBuilder
from monorepo_builder.core.exceptions import (
    InvalidConfigurationError,
    MonorepoNotFoundError,
)
from monorepo_builder.core.models import EnvironmentConfig, MonorepoConfig, SubprojectConfig
from monorepo_builder.graph.dependency import DependencyGraph
from monorepo_builder.graph.topological import TopologicalSorter
from monorepo_builder.metadata.reader import MetadataReader
from monorepo_builder.metadata.writer import MetadataWriter
from monorepo_builder.noninteractive.config_models import MonorepoFileConfig, SubprojectFileConfig
from monorepo_builder.noninteractive.config_parser import ConfigParseError, ConfigParser
from monorepo_builder.output.root_files import RootFileGenerator
from monorepo_builder.templates.discovery import TemplateDiscovery
from monorepo_builder.templates.source_detector import TemplateSourceDetector
from monorepo_builder.templates.source_resolver import TemplateSourceResolver


@dataclass
class BuildMonorepoResult:
    """Result of a build_monorepo operation."""

    success: bool
    monorepo_path: Path | None = None
    subprojects_created: list[str] = field(default_factory=list)
    subprojects_failed: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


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

    def build_monorepo(
        self,
        config: MonorepoFileConfig,
        output_dir: Path | None,
        templates_dir: Path | None,
        force: bool,
        dry_run: bool,
    ) -> BuildMonorepoResult:
        """Build a complete monorepo from a configuration file.

        Args:
            config: Parsed monorepo configuration.
            output_dir: Override output directory from config.
            templates_dir: Override templates directory from config.
            force: If True, overwrite existing directory.
            dry_run: If True, show what would be created without creating.

        Returns:
            BuildMonorepoResult with success status and details.
        """
        result = BuildMonorepoResult(success=False)

        # Determine output directory
        effective_output_dir = output_dir or config.output_directory
        effective_output_dir = effective_output_dir.resolve()
        result.monorepo_path = effective_output_dir

        # Determine templates directory
        effective_templates_dir = templates_dir or config.templates_directory
        if effective_templates_dir is not None:
            effective_templates_dir = effective_templates_dir.resolve()

        # Validate configuration
        parser = ConfigParser()
        validation_errors = parser.validate_monorepo_config(config)
        if validation_errors:
            result.errors.extend(validation_errors)
            return result

        # Build dependency graph and get build order
        build_order = self._get_build_order(config)

        if dry_run:
            return self._dry_run_build(config, effective_output_dir, build_order)

        # Step 1: Initialize the monorepo
        try:
            self._console.print(f"[bold]Initializing monorepo at {effective_output_dir}...[/bold]")
            self.init_monorepo(
                directory=effective_output_dir,
                name=config.name,
                python_version=config.environment.python_version,
                use_spack=config.environment.use_spack,
                use_mise=config.environment.use_mise,
                templates_dir=effective_templates_dir,
                force=force,
            )
            self._console.print("[green]✓ Monorepo initialized[/green]")
        except InvalidConfigurationError as e:
            result.errors.append(f"Failed to initialize monorepo: {e.message}")
            return result

        # Step 2: Add subprojects in dependency order
        self._console.print()
        self._console.print(f"[bold]Adding {len(build_order)} subprojects...[/bold]")

        for subproject_name in build_order:
            subproject_config = config.get_subproject(subproject_name)
            if subproject_config is None:
                result.errors.append(f"Subproject '{subproject_name}' not found in config")
                result.subprojects_failed.append(subproject_name)
                continue

            self._console.print(f"  [dim]Adding {subproject_name}...[/dim]")

            try:
                self._add_subproject_from_config(
                    monorepo_dir=effective_output_dir,
                    subproject_config=subproject_config,
                    templates_dir=effective_templates_dir,
                )
                result.subprojects_created.append(subproject_name)
                self._console.print(f"  [green]✓ {subproject_name}[/green]")
            except (InvalidConfigurationError, ConfigParseError) as e:
                error_msg = str(e) if isinstance(e, ConfigParseError) else e.message
                result.errors.append(f"Failed to add '{subproject_name}': {error_msg}")
                result.subprojects_failed.append(subproject_name)
                self._console.print(f"  [red]✗ {subproject_name}: {error_msg}[/red]")

        # Determine overall success
        result.success = len(result.subprojects_failed) == 0

        return result

    def _get_build_order(self, config: MonorepoFileConfig) -> list[str]:
        """Get the build order for subprojects based on dependencies."""
        graph = DependencyGraph()
        for subproject in config.subprojects:
            graph.add_project(subproject.name, list(subproject.dependencies))

        sorter = TopologicalSorter(graph)
        return sorter.sort()

    def _dry_run_build(
        self,
        config: MonorepoFileConfig,
        output_dir: Path,
        build_order: list[str],
    ) -> BuildMonorepoResult:
        """Show what would be created without actually creating anything."""
        result = BuildMonorepoResult(success=True, monorepo_path=output_dir)

        self._console.print("[bold yellow]DRY RUN - No files will be created[/bold yellow]")
        self._console.print()
        self._console.print(f"[bold]Monorepo:[/bold] {config.name}")
        self._console.print(f"[bold]Output directory:[/bold] {output_dir}")
        self._console.print()
        self._console.print("[bold]Environment:[/bold]")
        self._console.print(f"  Python version: {config.environment.python_version}")
        self._console.print(f"  Use Spack: {config.environment.use_spack}")
        self._console.print(f"  Use mise: {config.environment.use_mise}")
        self._console.print()
        self._console.print(f"[bold]Subprojects ({len(build_order)}):[/bold]")
        self._console.print("[dim]Build order (dependencies first):[/dim]")

        for i, name in enumerate(build_order, 1):
            subproject = config.get_subproject(name)
            if subproject:
                deps = ", ".join(subproject.dependencies) if subproject.dependencies else "none"
                self._console.print(f"  {i}. [cyan]{name}[/cyan]")
                self._console.print(f"     Template: {subproject.template}")
                self._console.print(f"     Path: {subproject.effective_path}")
                self._console.print(f"     Dependencies: {deps}")
                if subproject.post_generation.run_update_prek:
                    self._console.print("     Post-gen: run update-prek")
                if subproject.post_generation.run_validate:
                    self._console.print("     Post-gen: run validate")
                result.subprojects_created.append(name)

        self._console.print()
        self._console.print("[bold]Root files that would be created:[/bold]")
        self._console.print("  • justfile")
        self._console.print("  • .pre-commit-config.yaml")
        self._console.print("  • .gitignore")
        self._console.print("  • .editorconfig")
        self._console.print("  • .monorepo.yaml")
        self._console.print("  • scripts/common.just")
        self._console.print("  • README.md")

        return result

    def _add_subproject_from_config(
        self,
        monorepo_dir: Path,
        subproject_config: SubprojectFileConfig,
        templates_dir: Path | None,
    ) -> Path:
        """Add a subproject using a SubprojectFileConfig."""
        # Extract tool versions and sources
        tool_versions: dict[str, str] = {}
        tool_sources: dict[str, str] = {}
        for tool_name in subproject_config.tools:
            version = subproject_config.get_tool_version(tool_name)
            if version:
                tool_versions[tool_name] = version
            source = subproject_config.get_tool_source(tool_name)
            if source:
                tool_sources[tool_name] = source

        # Convert cookiecutter dict to string values
        args = {k: str(v) for k, v in subproject_config.cookiecutter.items()}

        return self.add_project(
            monorepo_dir=monorepo_dir,
            template=subproject_config.template,
            name=subproject_config.name,
            path=subproject_config.path,
            args=args,
            tool_versions=tool_versions,
            tool_sources=tool_sources,
            run_update_prek=subproject_config.post_generation.run_update_prek,
            run_validate=subproject_config.post_generation.run_validate,
            no_hooks=False,
            dependencies=list(subproject_config.dependencies),
            templates_dir=templates_dir,
            config_file=None,
        )
