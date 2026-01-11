"""Writer for .monorepo.yaml metadata files.

This module provides functionality for writing and updating
.monorepo.yaml files in monorepo directories.
"""

from __future__ import annotations

from pathlib import Path

from ruamel.yaml.comments import CommentedMap

from monorepo_builder.config.yaml_processor import YAMLProcessor
from monorepo_builder.core.exceptions import InvalidConfigurationError
from monorepo_builder.core.models import MonorepoConfig
from monorepo_builder.metadata.schema import (
    MONOREPO_METADATA_FILENAME,
    MonorepoMetadata,
    ProjectMetadata,
)


class MetadataWriter:
    """Writes and updates .monorepo.yaml metadata files.

    This class handles creating new monorepo metadata files and
    updating existing ones while preserving comments and formatting.

    Attributes:
        yaml_processor: The YAML processor for writing files.
    """

    def __init__(self, yaml_processor: YAMLProcessor | None = None) -> None:
        """Initialize the metadata writer.

        Args:
            yaml_processor: Optional YAML processor instance.
                           If not provided, a new one will be created.
        """
        self._yaml_processor = yaml_processor or YAMLProcessor()

    def write(self, monorepo_path: Path, metadata: MonorepoMetadata) -> Path:
        """Write a .monorepo.yaml file.

        Args:
            monorepo_path: Path to the monorepo directory.
            metadata: MonorepoMetadata instance to write.

        Returns:
            Path to the written .monorepo.yaml file.

        Raises:
            InvalidConfigurationError: If the file cannot be written.
        """
        metadata_path = self._get_metadata_path(monorepo_path)
        data = self._metadata_to_yaml(metadata)
        self._yaml_processor.write(metadata_path, data)
        return metadata_path

    def write_from_config(self, config: MonorepoConfig) -> Path:
        """Write a .monorepo.yaml file from a MonorepoConfig.

        This is a convenience method that converts a MonorepoConfig
        to MonorepoMetadata and writes it.

        Args:
            config: MonorepoConfig to convert and write.

        Returns:
            Path to the written .monorepo.yaml file.

        Raises:
            InvalidConfigurationError: If the file cannot be written.
        """
        metadata = MonorepoMetadata.from_config(config)
        return self.write(config.path, metadata)

    def add_project(
        self,
        monorepo_path: Path,
        name: str,
        project: ProjectMetadata,
    ) -> None:
        """Add a project to an existing .monorepo.yaml file.

        This method reads the existing metadata, adds the new project,
        and writes the updated metadata back, preserving comments.

        Args:
            monorepo_path: Path to the monorepo directory.
            name: Name of the project to add.
            project: ProjectMetadata for the new project.

        Raises:
            InvalidConfigurationError: If the file cannot be updated.
        """
        metadata_path = self._get_metadata_path(monorepo_path)

        if not metadata_path.exists():
            raise InvalidConfigurationError(
                f"Metadata file not found: {metadata_path}",
                field="path",
                value=str(metadata_path),
            )

        # Read existing data preserving comments
        data = self._yaml_processor.read(metadata_path)

        # Ensure projects section exists
        if "projects" not in data:
            data["projects"] = CommentedMap()

        # Add the new project
        data["projects"][name] = self._project_to_yaml(project)

        # Write back
        self._yaml_processor.write(metadata_path, data)

    def remove_project(self, monorepo_path: Path, name: str) -> bool:
        """Remove a project from an existing .monorepo.yaml file.

        Args:
            monorepo_path: Path to the monorepo directory.
            name: Name of the project to remove.

        Returns:
            True if the project was removed, False if it didn't exist.

        Raises:
            InvalidConfigurationError: If the file cannot be updated.
        """
        metadata_path = self._get_metadata_path(monorepo_path)

        if not metadata_path.exists():
            raise InvalidConfigurationError(
                f"Metadata file not found: {metadata_path}",
                field="path",
                value=str(metadata_path),
            )

        # Read existing data preserving comments
        data = self._yaml_processor.read(metadata_path)

        # Check if project exists
        projects = data.get("projects", {})
        if name not in projects:
            return False

        # Remove the project
        del data["projects"][name]

        # Write back
        self._yaml_processor.write(metadata_path, data)
        return True

    def update_project(
        self,
        monorepo_path: Path,
        name: str,
        project: ProjectMetadata,
    ) -> None:
        """Update an existing project in a .monorepo.yaml file.

        Args:
            monorepo_path: Path to the monorepo directory.
            name: Name of the project to update.
            project: New ProjectMetadata for the project.

        Raises:
            InvalidConfigurationError: If the project doesn't exist
                                      or the file cannot be updated.
        """
        metadata_path = self._get_metadata_path(monorepo_path)

        if not metadata_path.exists():
            raise InvalidConfigurationError(
                f"Metadata file not found: {metadata_path}",
                field="path",
                value=str(metadata_path),
            )

        # Read existing data preserving comments
        data = self._yaml_processor.read(metadata_path)

        # Check if project exists
        projects = data.get("projects", {})
        if name not in projects:
            raise InvalidConfigurationError(
                f"Project '{name}' not found in metadata",
                field="project",
                value=name,
            )

        # Update the project
        data["projects"][name] = self._project_to_yaml(project)

        # Write back
        self._yaml_processor.write(metadata_path, data)

    def _get_metadata_path(self, monorepo_path: Path) -> Path:
        """Get the path to the .monorepo.yaml file.

        Args:
            monorepo_path: Path to the monorepo directory.

        Returns:
            Path to the .monorepo.yaml file.
        """
        return monorepo_path / MONOREPO_METADATA_FILENAME

    def _metadata_to_yaml(self, metadata: MonorepoMetadata) -> CommentedMap:
        """Convert MonorepoMetadata to a CommentedMap for YAML output.

        Args:
            metadata: MonorepoMetadata instance to convert.

        Returns:
            CommentedMap with the metadata in YAML-friendly format.
        """
        data = CommentedMap()

        # Add header comment
        data.yaml_set_start_comment(
            "Monorepo configuration\nGenerated by cookiecutters-monorepo-builder"
        )

        # Add version
        data["version"] = metadata.version

        # Add name
        data["name"] = metadata.name

        # Add created_with
        data["created_with"] = metadata.created_with

        # Add created_at as ISO format string
        data["created_at"] = metadata.created_at.isoformat()

        # Add template_source section if present
        if metadata.template_source is not None:
            template_source = CommentedMap()
            template_source["type"] = metadata.template_source.type
            if metadata.template_source.path is not None:
                template_source["path"] = metadata.template_source.path
            if metadata.template_source.url is not None:
                template_source["url"] = metadata.template_source.url
            if metadata.template_source.checkout is not None:
                template_source["checkout"] = metadata.template_source.checkout
            data["template_source"] = template_source

        # Add projects section
        projects = CommentedMap()
        for name, project in metadata.projects.items():
            projects[name] = self._project_to_yaml(project)
        data["projects"] = projects

        # Add environment section
        environment = CommentedMap()
        environment["python_version"] = metadata.environment.python_version
        environment["use_spack"] = metadata.environment.use_spack
        environment["use_mise"] = metadata.environment.use_mise
        data["environment"] = environment

        return data

    def _project_to_yaml(self, project: ProjectMetadata) -> CommentedMap:
        """Convert ProjectMetadata to a CommentedMap.

        Args:
            project: ProjectMetadata instance to convert.

        Returns:
            CommentedMap with the project data.
        """
        data = CommentedMap()
        data["template"] = project.template
        data["path"] = project.path
        if project.dependencies:
            data["dependencies"] = list(project.dependencies)

        # Add environment info if present
        if not project.environment.is_empty:
            env_data = CommentedMap()
            if project.environment.tools:
                env_data["tools"] = list(project.environment.tools)
            if project.environment.spack_specs:
                env_data["spack_specs"] = list(project.environment.spack_specs)
            if project.environment.mise_tools:
                env_data["mise_tools"] = dict(project.environment.mise_tools)
            if project.environment.mamba_packages:
                env_data["mamba_packages"] = list(project.environment.mamba_packages)
            data["environment"] = env_data

        return data
