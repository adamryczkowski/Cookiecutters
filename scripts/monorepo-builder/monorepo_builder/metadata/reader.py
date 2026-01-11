"""Reader for .monorepo.yaml metadata files.

This module provides functionality for reading and parsing existing
.monorepo.yaml files from monorepo directories.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from monorepo_builder.config.yaml_processor import YAMLProcessor
from monorepo_builder.core.exceptions import (
    InvalidConfigurationError,
    MonorepoNotFoundError,
)
from monorepo_builder.core.models import EnvironmentToolInfo, TemplateSourceConfig
from monorepo_builder.metadata.schema import (
    MONOREPO_METADATA_FILENAME,
    EnvironmentMetadata,
    MonorepoMetadata,
    ProjectMetadata,
)


class MetadataReader:
    """Reads and parses .monorepo.yaml metadata files.

    This class handles reading existing monorepo metadata files,
    validating their contents, and converting them to Pydantic models.

    Attributes:
        yaml_processor: The YAML processor for reading files.
    """

    def __init__(self, yaml_processor: YAMLProcessor | None = None) -> None:
        """Initialize the metadata reader.

        Args:
            yaml_processor: Optional YAML processor instance.
                           If not provided, a new one will be created.
        """
        self._yaml_processor = yaml_processor or YAMLProcessor()

    def read(self, monorepo_path: Path) -> MonorepoMetadata:
        """Read and parse a .monorepo.yaml file.

        Args:
            monorepo_path: Path to the monorepo directory containing
                          the .monorepo.yaml file.

        Returns:
            MonorepoMetadata instance with the parsed configuration.

        Raises:
            MonorepoNotFoundError: If the .monorepo.yaml file doesn't exist.
            InvalidConfigurationError: If the file is invalid or cannot be parsed.
        """
        metadata_path = self._get_metadata_path(monorepo_path)

        if not metadata_path.exists():
            raise MonorepoNotFoundError(str(monorepo_path))

        try:
            data = self._yaml_processor.read(metadata_path)
            return self._parse_metadata(data)
        except InvalidConfigurationError:
            raise
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to read metadata file: {e}",
                field="path",
                value=str(metadata_path),
            ) from e

    def exists(self, monorepo_path: Path) -> bool:
        """Check if a .monorepo.yaml file exists.

        Args:
            monorepo_path: Path to the monorepo directory.

        Returns:
            True if the metadata file exists, False otherwise.
        """
        metadata_path = self._get_metadata_path(monorepo_path)
        return metadata_path.exists()

    def _get_metadata_path(self, monorepo_path: Path) -> Path:
        """Get the path to the .monorepo.yaml file.

        Args:
            monorepo_path: Path to the monorepo directory.

        Returns:
            Path to the .monorepo.yaml file.
        """
        return monorepo_path / MONOREPO_METADATA_FILENAME

    def _parse_metadata(self, data: dict[str, Any]) -> MonorepoMetadata:
        """Parse raw YAML data into a MonorepoMetadata instance.

        Args:
            data: Raw dictionary from YAML parsing.

        Returns:
            MonorepoMetadata instance.

        Raises:
            InvalidConfigurationError: If the data doesn't match the schema.
        """
        try:
            # Parse projects
            projects_data = data.get("projects", {})
            projects: dict[str, ProjectMetadata] = {}

            for name, project_data in projects_data.items():
                if isinstance(project_data, dict):
                    # Parse project environment info if present
                    env_info_data = project_data.get("environment", {})
                    env_info = EnvironmentToolInfo(
                        tools=env_info_data.get("tools", []),
                        spack_specs=env_info_data.get("spack_specs", []),
                        mise_tools=env_info_data.get("mise_tools", {}),
                        mamba_packages=env_info_data.get("mamba_packages", []),
                    )

                    projects[name] = ProjectMetadata(
                        template=project_data.get("template", ""),
                        path=project_data.get("path", name),
                        dependencies=project_data.get("dependencies", []),
                        environment=env_info,
                    )

            # Parse environment
            env_data = data.get("environment", {})
            environment = EnvironmentMetadata(
                python_version=env_data.get("python_version", "3.12"),
                use_spack=env_data.get("use_spack", False),
                use_mise=env_data.get("use_mise", True),
            )

            # Parse template_source if present
            template_source: TemplateSourceConfig | None = None
            template_source_data = data.get("template_source")
            if template_source_data is not None and isinstance(
                template_source_data, dict
            ):
                template_source = TemplateSourceConfig(
                    type=template_source_data.get("type", "local"),
                    path=template_source_data.get("path"),
                    url=template_source_data.get("url"),
                    checkout=template_source_data.get("checkout"),
                )

            # Parse created_at if present
            created_at = data.get("created_at")
            if isinstance(created_at, str):
                created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            elif not isinstance(created_at, datetime):
                created_at = datetime.now()

            return MonorepoMetadata(
                version=data.get("version", "1.0"),
                name=data.get("name", ""),
                created_with=data.get("created_with", "cookiecutters-monorepo-builder"),
                created_at=created_at,
                template_source=template_source,
                projects=projects,
                environment=environment,
            )

        except ValidationError as e:
            raise InvalidConfigurationError(
                f"Invalid metadata schema: {e}",
                field="schema",
            ) from e
        except Exception as e:
            raise InvalidConfigurationError(
                f"Failed to parse metadata: {e}",
            ) from e

    def get_project_names(self, monorepo_path: Path) -> list[str]:
        """Get the names of all projects in a monorepo.

        Args:
            monorepo_path: Path to the monorepo directory.

        Returns:
            List of project names.

        Raises:
            MonorepoNotFoundError: If the .monorepo.yaml file doesn't exist.
            InvalidConfigurationError: If the file is invalid.
        """
        metadata = self.read(monorepo_path)
        return list(metadata.projects.keys())

    def get_project(self, monorepo_path: Path, name: str) -> ProjectMetadata | None:
        """Get metadata for a specific project.

        Args:
            monorepo_path: Path to the monorepo directory.
            name: Name of the project to retrieve.

        Returns:
            ProjectMetadata if found, None otherwise.

        Raises:
            MonorepoNotFoundError: If the .monorepo.yaml file doesn't exist.
            InvalidConfigurationError: If the file is invalid.
        """
        metadata = self.read(monorepo_path)
        return metadata.projects.get(name)
