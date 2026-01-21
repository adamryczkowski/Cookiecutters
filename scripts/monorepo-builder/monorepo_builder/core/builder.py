"""Main orchestrator for monorepo creation.

This module provides the MonorepoBuilder class that coordinates
all operations for creating and managing monorepos.
"""

from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TaskID, TextColumn

from monorepo_builder.core.exceptions import (
    CircularDependencyError,
    GenerationError,
    InvalidConfigurationError,
    MonorepoNotFoundError,
    SubprojectExistsError,
)
from monorepo_builder.core.models import (
    EnvironmentToolInfo,
    MonorepoConfig,
    SubprojectConfig,
)
from monorepo_builder.environment.detector import EnvironmentDetector
from monorepo_builder.environment.remover import EnvironmentRemover
from monorepo_builder.graph.dependency import DependencyGraph
from monorepo_builder.graph.topological import TopologicalSorter
from monorepo_builder.metadata.reader import MetadataReader
from monorepo_builder.metadata.schema import MONOREPO_METADATA_FILENAME, ProjectMetadata
from monorepo_builder.metadata.writer import MetadataWriter
from monorepo_builder.output.root_files import GeneratedFiles, RootFileGenerator
from monorepo_builder.templates.adapters import AdapterRegistry
from monorepo_builder.templates.discovery import TemplateDiscovery
from monorepo_builder.templates.generator import GenerationResult, TemplateGenerator

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class BuildState(Enum):
    """States in the monorepo build process."""

    INITIALIZED = auto()
    VALIDATING = auto()
    CREATING_DIRECTORY = auto()
    GENERATING_SUBPROJECTS = auto()
    ADAPTING_SUBPROJECTS = auto()
    GENERATING_ROOT_FILES = auto()
    FINALIZING = auto()
    COMPLETED = auto()
    FAILED = auto()


@dataclass
class BuildProgress:
    """Tracks progress of the build process.

    Attributes:
        state: Current build state.
        current_step: Current step number.
        total_steps: Total number of steps.
        current_subproject: Name of the subproject being processed.
        message: Current status message.
        errors: List of error messages encountered.
    """

    state: BuildState = BuildState.INITIALIZED
    current_step: int = 0
    total_steps: int = 0
    current_subproject: str | None = None
    message: str = ""
    errors: list[str] = field(default_factory=list)

    def update(
        self,
        state: BuildState | None = None,
        step: int | None = None,
        subproject: str | None = None,
        message: str | None = None,
    ) -> None:
        """Update progress state.

        Args:
            state: New build state.
            step: New step number.
            subproject: Current subproject name.
            message: Status message.
        """
        if state is not None:
            self.state = state
        if step is not None:
            self.current_step = step
        if subproject is not None:
            self.current_subproject = subproject
        if message is not None:
            self.message = message

    def add_error(self, error: str) -> None:
        """Add an error message.

        Args:
            error: Error message to add.
        """
        self.errors.append(error)


@dataclass
class BuildResult:
    """Result of a monorepo build operation.

    Attributes:
        success: Whether the build succeeded.
        monorepo_path: Path to the created monorepo.
        generated_files: Paths to generated root files.
        subproject_results: Results for each subproject generation.
        errors: List of error messages.
    """

    success: bool
    monorepo_path: Path | None = None
    generated_files: GeneratedFiles | None = None
    subproject_results: dict[str, GenerationResult] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


class MonorepoBuilder:
    """Orchestrates the monorepo creation process.

    This class coordinates all operations for creating a monorepo:
    - Template discovery and validation
    - Subproject generation from templates
    - Template adaptation for monorepo context
    - Root file generation (justfile, pre-commit, etc.)
    - Metadata file creation

    Attributes:
        console: Rich console for output.
        discovery: Template discovery instance.
        generator: Template generator instance.
        adapter_registry: Registry for template adapters.
        root_file_generator: Generator for root-level files.
        metadata_reader: Reader for existing monorepo metadata.
    """

    def __init__(
        self,
        console: Console | None = None,
        templates_dir: Path | None = None,
        discovery: TemplateDiscovery | None = None,
        generator: TemplateGenerator | None = None,
        adapter_registry: AdapterRegistry | None = None,
        root_file_generator: RootFileGenerator | None = None,
        metadata_reader: MetadataReader | None = None,
        metadata_writer: MetadataWriter | None = None,
        environment_detector: EnvironmentDetector | None = None,
        environment_remover: EnvironmentRemover | None = None,
    ) -> None:
        """Initialize the monorepo builder.

        Args:
            console: Optional Rich console for output.
            templates_dir: Optional path to templates directory.
            discovery: Optional template discovery instance.
            generator: Optional template generator instance.
            adapter_registry: Optional adapter registry instance.
            root_file_generator: Optional root file generator instance.
            metadata_reader: Optional metadata reader instance.
            metadata_writer: Optional metadata writer instance.
            environment_detector: Optional environment detector instance.
            environment_remover: Optional environment remover instance.
        """
        self.console = console or Console()
        self._templates_dir = templates_dir

        # Initialize components
        self.discovery = discovery or TemplateDiscovery(templates_dir)
        self.generator = generator or TemplateGenerator(self.discovery)
        self.adapter_registry = adapter_registry or AdapterRegistry()
        self.root_file_generator = root_file_generator or RootFileGenerator()
        self.metadata_reader = metadata_reader or MetadataReader()
        self.metadata_writer = metadata_writer or MetadataWriter()
        self.environment_detector = environment_detector or EnvironmentDetector()
        self.environment_remover = environment_remover or EnvironmentRemover()

        # Progress tracking
        self._progress = BuildProgress()
        self._progress_callback: Callable[[BuildProgress], None] | None = None

    def set_progress_callback(self, callback: Callable[[BuildProgress], None]) -> None:
        """Set a callback for progress updates.

        Args:
            callback: Function to call with progress updates.
        """
        self._progress_callback = callback

    def _report_progress(
        self,
        state: BuildState | None = None,
        step: int | None = None,
        subproject: str | None = None,
        message: str | None = None,
    ) -> None:
        """Report progress update.

        Args:
            state: New build state.
            step: New step number.
            subproject: Current subproject name.
            message: Status message.
        """
        self._progress.update(state, step, subproject, message)
        if self._progress_callback:
            self._progress_callback(self._progress)

    def create_monorepo(
        self,
        config: MonorepoConfig,
        *,
        overwrite: bool = False,
        accept_hooks: bool = True,
        show_progress: bool = True,
    ) -> BuildResult:
        """Create a new monorepo from scratch.

        This method orchestrates the complete monorepo creation process:
        1. Validate configuration
        2. Create the monorepo directory
        3. Generate subprojects in dependency order
        4. Adapt subprojects for monorepo context
        5. Generate root-level files
        6. Create metadata file

        Args:
            config: Complete monorepo configuration.
            overwrite: If True, overwrite existing directories.
            accept_hooks: If True, run template hooks.
            show_progress: If True, show progress spinner.

        Returns:
            BuildResult with success status and details.

        Raises:
            InvalidConfigurationError: If configuration is invalid.
            GenerationError: If template generation fails.
        """
        result = BuildResult(success=False)
        self._progress = BuildProgress(total_steps=len(config.subprojects) + 3)

        try:
            if show_progress:
                with Progress(
                    SpinnerColumn(),
                    TextColumn("[progress.description]{task.description}"),
                    console=self.console,
                ) as progress:
                    task = progress.add_task("Creating monorepo...", total=None)
                    result = self._do_create_monorepo(
                        config, overwrite, accept_hooks, progress, task
                    )
            else:
                result = self._do_create_monorepo(config, overwrite, accept_hooks, None, None)

        except Exception as e:
            self._progress.state = BuildState.FAILED
            self._progress.add_error(str(e))
            result.errors.append(str(e))
            logger.exception("Monorepo creation failed")

            # Attempt cleanup on failure
            if config.path.exists() and not overwrite:
                self._cleanup_on_failure(config.path, result)

            raise

        return result

    def _do_create_monorepo(
        self,
        config: MonorepoConfig,
        overwrite: bool,
        accept_hooks: bool,
        progress: Progress | None,
        task: TaskID | None,
    ) -> BuildResult:
        """Internal method to create monorepo.

        Args:
            config: Monorepo configuration.
            overwrite: Whether to overwrite existing directories.
            accept_hooks: Whether to run template hooks.
            progress: Optional progress instance.
            task: Optional task ID for progress.

        Returns:
            BuildResult with creation details.
        """
        result = BuildResult(success=False)

        # Step 1: Validate configuration
        self._update_progress(progress, task, "Validating configuration...")
        self._report_progress(BuildState.VALIDATING, 1, message="Validating...")
        self._validate_config(config)

        # Step 2: Create monorepo directory
        self._update_progress(progress, task, "Creating directory structure...")
        self._report_progress(BuildState.CREATING_DIRECTORY, 2, message="Creating directories...")
        self._create_monorepo_directory(config.path, overwrite)

        # Step 3: Build dependency graph and get build order
        graph = self._build_dependency_graph(config)
        sorter = TopologicalSorter(graph)
        build_order = sorter.sort()

        # Step 4: Generate subprojects in dependency order
        self._update_progress(progress, task, "Generating subprojects...")
        self._report_progress(
            BuildState.GENERATING_SUBPROJECTS, 3, message="Generating subprojects..."
        )

        for i, subproject_name in enumerate(build_order):
            subproject = config.get_subproject(subproject_name)
            if subproject is None:
                continue

            self._update_progress(progress, task, f"Generating {subproject_name}...")
            self._report_progress(
                subproject=subproject_name,
                message=f"Generating {subproject_name}...",
            )

            gen_result = self._generate_subproject(subproject, config.path, overwrite, accept_hooks)
            result.subproject_results[subproject_name] = gen_result

            if not gen_result.success:
                error_msg = f"Failed to generate {subproject_name}: {gen_result.error}"
                result.errors.append(error_msg)
                self._progress.add_error(error_msg)
                raise GenerationError(
                    message=gen_result.error or "Unknown error",
                    template_name=subproject.template,
                )

        # Step 5: Adapt subprojects for monorepo context
        self._update_progress(progress, task, "Adapting subprojects...")
        self._report_progress(BuildState.ADAPTING_SUBPROJECTS, message="Adapting subprojects...")

        # Build dependency paths mapping for all subprojects
        dependency_paths = {sp.name: sp.path for sp in config.subprojects}

        for subproject_name in build_order:
            subproject = config.get_subproject(subproject_name)
            if subproject is None:
                continue

            gen_result = result.subproject_results.get(subproject_name)
            if gen_result and gen_result.output_path:
                self._adapt_subproject(
                    subproject, gen_result.output_path, config.path, dependency_paths
                )

        # Step 6: Generate root-level files
        self._update_progress(progress, task, "Generating root files...")
        self._report_progress(BuildState.GENERATING_ROOT_FILES, message="Generating root files...")

        generated_files = self.root_file_generator.generate_all(config, config.path)
        result.generated_files = generated_files

        # Step 7: Finalize
        self._update_progress(progress, task, "Finalizing...")
        self._report_progress(BuildState.FINALIZING, message="Finalizing...")

        result.success = True
        result.monorepo_path = config.path
        self._report_progress(BuildState.COMPLETED, message="Completed!")

        return result

    def add_subproject(
        self,
        monorepo_path: Path,
        subproject: SubprojectConfig,
        *,
        overwrite: bool = False,
        accept_hooks: bool = True,
    ) -> BuildResult:
        """Add a new subproject to an existing monorepo.

        This method:
        1. Reads existing monorepo metadata
        2. Validates the new subproject doesn't conflict
        3. Generates the subproject from template
        4. Adapts it for monorepo context
        5. Detects environment tools from the generated subproject
        6. Updates root files and metadata with environment tracking

        Args:
            monorepo_path: Path to the existing monorepo.
            subproject: Configuration for the new subproject.
            overwrite: If True, overwrite existing subproject.
            accept_hooks: If True, run template hooks.

        Returns:
            BuildResult with success status and details.

        Raises:
            MonorepoNotFoundError: If monorepo doesn't exist.
            SubprojectExistsError: If subproject already exists.
            GenerationError: If template generation fails.
        """
        result = BuildResult(success=False)

        # Verify monorepo exists
        metadata_path = monorepo_path / MONOREPO_METADATA_FILENAME
        if not metadata_path.exists():
            raise MonorepoNotFoundError(str(monorepo_path))

        # Read existing metadata
        metadata = self.metadata_reader.read(monorepo_path)

        # Check if subproject already exists
        subproject_path = monorepo_path / subproject.path
        if subproject.name in metadata.projects and not overwrite:
            existing = metadata.projects[subproject.name]
            raise SubprojectExistsError(subproject.name, existing.path)

        if subproject_path.exists() and not overwrite:
            raise SubprojectExistsError(subproject.name, str(subproject.path))

        # Generate the subproject
        gen_result = self._generate_subproject(subproject, monorepo_path, overwrite, accept_hooks)
        result.subproject_results[subproject.name] = gen_result

        if not gen_result.success:
            result.errors.append(gen_result.error or "Generation failed")
            return result

        # Adapt for monorepo context
        if gen_result.output_path:
            self._adapt_subproject(subproject, gen_result.output_path, monorepo_path)

        # Detect environment tools from the generated subproject
        env_info = EnvironmentToolInfo()
        if gen_result.output_path and gen_result.output_path.exists():
            env_requirements = self.environment_detector.detect(gen_result.output_path)
            env_info = EnvironmentToolInfo.from_requirements(env_requirements)
            logger.info(
                "Detected environment tools for '%s': %s",
                subproject.name,
                env_info.tools,
            )

        # Create project metadata with environment info
        project_metadata = ProjectMetadata(
            template=subproject.template,
            path=str(subproject.path),
            dependencies=subproject.dependencies,
            environment=env_info,
        )

        # Update .monorepo.yaml with the new project including environment info
        self.metadata_writer.add_project(monorepo_path, subproject.name, project_metadata)

        # Build updated config for root file updates
        existing_subprojects = [
            SubprojectConfig(
                name=name,
                template=proj.template,
                path=Path(proj.path),
                dependencies=proj.dependencies,
            )
            for name, proj in metadata.projects.items()
        ]
        existing_subprojects.append(subproject)

        updated_config = MonorepoConfig(
            name=metadata.name,
            path=monorepo_path,
            subprojects=existing_subprojects,
        )

        # Update root files (justfile, README)
        self.root_file_generator.add_subproject_to_root(
            updated_config, subproject.name, monorepo_path
        )

        result.success = True
        result.monorepo_path = monorepo_path
        return result

    def remove_subproject(
        self,
        monorepo_path: Path,
        project_name: str,
        *,
        delete_directory: bool = False,
    ) -> BuildResult:
        """Remove a subproject from an existing monorepo.

        This method:
        1. Reads existing monorepo metadata
        2. Validates the project exists
        3. Removes environment contributions (cleans up orphaned config files)
        4. Updates .monorepo.yaml to remove the project entry
        5. Optionally deletes the subproject directory

        Args:
            monorepo_path: Path to the existing monorepo.
            project_name: Name of the project to remove.
            delete_directory: If True, delete the subproject directory.

        Returns:
            BuildResult with success status and details.

        Raises:
            MonorepoNotFoundError: If monorepo doesn't exist.
            InvalidConfigurationError: If project doesn't exist.
        """
        result = BuildResult(success=False)

        # Verify monorepo exists
        metadata_path = monorepo_path / MONOREPO_METADATA_FILENAME
        if not metadata_path.exists():
            raise MonorepoNotFoundError(str(monorepo_path))

        # Read existing metadata
        metadata = self.metadata_reader.read(monorepo_path)

        # Check if project exists
        if project_name not in metadata.projects:
            raise InvalidConfigurationError(
                f"Project '{project_name}' not found in monorepo",
                field="project_name",
                value=project_name,
            )

        project = metadata.projects[project_name]
        project_path = monorepo_path / project.path

        # Remove environment contributions (clean up orphaned config files)
        env_result = self.environment_remover.remove_project_environment(
            monorepo_root=monorepo_path,
            project_name=project_name,
            metadata=metadata,
        )

        if env_result.has_errors:
            for error in env_result.errors:
                result.errors.append(error)
                logger.warning("Environment removal error: %s", error)

        # Log what was cleaned up
        if env_result.any_files_deleted:
            logger.info(
                "Cleaned up orphaned environment files for '%s': %s",
                project_name,
                env_result.removed_tools,
            )

        # Remove from .monorepo.yaml
        removed = self.metadata_writer.remove_project(monorepo_path, project_name)
        if not removed:
            result.errors.append(f"Failed to remove '{project_name}' from metadata")
            return result

        logger.info("Removed project '%s' from .monorepo.yaml", project_name)

        # Optionally delete the subproject directory
        if delete_directory and project_path.exists():
            try:
                shutil.rmtree(project_path)
                logger.info("Deleted subproject directory: %s", project_path)
            except OSError as e:
                error_msg = f"Failed to delete directory '{project_path}': {e}"
                result.errors.append(error_msg)
                logger.error(error_msg)

        result.success = True
        result.monorepo_path = monorepo_path
        return result

    def _validate_config(self, config: MonorepoConfig) -> None:
        """Validate the monorepo configuration.

        Args:
            config: Configuration to validate.

        Raises:
            InvalidConfigurationError: If configuration is invalid.
        """
        # Check that all templates exist
        available_templates = {t.name for t in self.discovery.discover_templates()}

        for subproject in config.subprojects:
            if subproject.template not in available_templates:
                raise InvalidConfigurationError(
                    f"Template '{subproject.template}' not found",
                    field="template",
                    value=subproject.template,
                )

        # Validate dependency graph
        try:
            graph = self._build_dependency_graph(config)
            if graph.has_cycle():
                raise InvalidConfigurationError(
                    "Circular dependencies detected in subproject configuration",
                    field="dependencies",
                )
        except CircularDependencyError as e:
            raise InvalidConfigurationError(
                f"Circular dependencies detected: {e.message}",
                field="dependencies",
            ) from e

    def _create_monorepo_directory(self, path: Path, overwrite: bool) -> None:
        """Create the monorepo directory.

        Args:
            path: Path to create.
            overwrite: If True, remove existing directory first.

        Raises:
            InvalidConfigurationError: If directory exists and overwrite is False.
        """
        if path.exists():
            if overwrite:
                shutil.rmtree(path)
            else:
                raise InvalidConfigurationError(
                    f"Directory already exists: {path}",
                    field="path",
                    value=str(path),
                )

        path.mkdir(parents=True, exist_ok=True)

    def _build_dependency_graph(self, config: MonorepoConfig) -> DependencyGraph:
        """Build a dependency graph from configuration.

        Args:
            config: Monorepo configuration.

        Returns:
            DependencyGraph representing subproject dependencies.
        """
        graph = DependencyGraph()

        for subproject in config.subprojects:
            graph.add_project(subproject.name, subproject.dependencies)

        return graph

    def _generate_subproject(
        self,
        subproject: SubprojectConfig,
        monorepo_path: Path,
        overwrite: bool,
        accept_hooks: bool,
    ) -> GenerationResult:
        """Generate a single subproject.

        Args:
            subproject: Subproject configuration.
            monorepo_path: Path to the monorepo root.
            overwrite: If True, overwrite existing directory.
            accept_hooks: If True, run template hooks.

        Returns:
            GenerationResult from template generation.
        """
        logger.info(
            "Generating subproject '%s' from template '%s'",
            subproject.name,
            subproject.template,
        )

        return self.generator.generate_subproject(
            config=subproject,
            monorepo_path=monorepo_path,
            overwrite=overwrite,
            accept_hooks=accept_hooks,
        )

    def _adapt_subproject(
        self,
        subproject: SubprojectConfig,
        subproject_path: Path,
        monorepo_path: Path,
        dependency_paths: dict[str, Path] | None = None,
    ) -> None:
        """Adapt a generated subproject for monorepo context.

        Args:
            subproject: Subproject configuration.
            subproject_path: Path to the generated subproject.
            monorepo_path: Path to the monorepo root.
            dependency_paths: Mapping of dependency names to their paths
                relative to monorepo root.
        """
        logger.info("Adapting subproject '%s' for monorepo context", subproject.name)

        self.adapter_registry.adapt_subproject(
            subproject_path=subproject_path,
            config=subproject,
            monorepo_path=monorepo_path,
            dependency_paths=dependency_paths,
        )

    def _cleanup_on_failure(self, path: Path, result: BuildResult) -> None:
        """Attempt to clean up after a failed build.

        Args:
            path: Path to clean up.
            result: Build result to update with cleanup info.
        """
        try:
            if path.exists():
                # Only remove if we created it (check if it's empty or only has our files)
                contents = list(path.iterdir())
                if len(contents) <= 1:  # Only .monorepo.yaml or empty
                    shutil.rmtree(path)
                    logger.info("Cleaned up failed build at %s", path)
        except Exception as e:
            logger.warning("Failed to clean up after error: %s", e)
            result.errors.append(f"Cleanup failed: {e}")

    def _update_progress(
        self,
        progress: Progress | None,
        task: TaskID | None,
        description: str,
    ) -> None:
        """Update progress display.

        Args:
            progress: Progress instance.
            task: Task ID.
            description: New description.
        """
        if progress is not None and task is not None:
            progress.update(task, description=description)

    def is_monorepo(self, path: Path) -> bool:
        """Check if a path is a monorepo.

        Args:
            path: Path to check.

        Returns:
            True if the path contains a .monorepo.yaml file.
        """
        return (path / MONOREPO_METADATA_FILENAME).exists()

    def get_build_order(self, config: MonorepoConfig) -> list[str]:
        """Get the build order for subprojects.

        Args:
            config: Monorepo configuration.

        Returns:
            List of subproject names in dependency order.
        """
        graph = self._build_dependency_graph(config)
        sorter = TopologicalSorter(graph)
        return sorter.sort()
