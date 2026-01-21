"""Pydantic models for monorepo-builder configuration."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from monorepo_builder.environment.detector import EnvironmentTool

if TYPE_CHECKING:
    from monorepo_builder.environment.detector import EnvironmentRequirements


class TemplateInfo(BaseModel):
    """Information about a cookiecutter template.

    This model represents metadata about an available template,
    including its name, description, and compatibility information.
    """

    model_config = ConfigDict(frozen=True)

    name: str = Field(
        ...,
        description="Template name (directory name under templates/)",
        min_length=1,
    )
    path: Path = Field(
        ...,
        description="Path to the template directory",
    )
    description: str = Field(
        default="",
        description="Human-readable description of the template",
    )
    compatible_with: list[str] = Field(
        default_factory=list,
        description="List of template names this template is compatible with in a monorepo",
    )
    excluded_from_monorepo: bool = Field(
        default=False,
        description="Whether this template should be excluded from monorepo creation",
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate template name format."""
        if not re.match(r"^[a-z][a-z0-9-]*[a-z0-9]$", v) and len(v) > 1:
            if not re.match(r"^[a-z]$", v):
                msg = (
                    f"Template name '{v}' must be lowercase, start with a letter, "
                    "and contain only letters, numbers, and hyphens"
                )
                raise ValueError(msg)
        return v


class TemplateSourceConfig(BaseModel):
    """Configuration for template source location.

    This model tracks where the Cookiecutter templates came from,
    enabling the add-subproject functionality to find templates
    for adding new subprojects to an existing monorepo.

    Attributes:
        type: Type of template source ("local", "git", or "github").
        path: Local path to templates directory (for local sources).
        url: Git URL for remote templates (for git/github sources).
        checkout: Branch, tag, or commit to checkout (for git/github sources).
    """

    model_config = ConfigDict(frozen=True)

    type: Literal["local", "git", "github"] = Field(
        ...,
        description="Type of template source",
    )
    path: str | None = Field(
        default=None,
        description="Local path to templates directory",
    )
    url: str | None = Field(
        default=None,
        description="Git URL for remote templates",
    )
    checkout: str | None = Field(
        default=None,
        description="Branch, tag, or commit to checkout",
    )


class EnvironmentConfig(BaseModel):
    """Environment configuration for a monorepo.

    Specifies the Python version and environment management tools
    to use across the monorepo.
    """

    model_config = ConfigDict(frozen=True)

    python_version: str = Field(
        default="3.12",
        description="Python version to use (e.g., '3.12')",
        pattern=r"^\d+\.\d+$",
    )
    use_spack: bool = Field(
        default=False,
        description="Whether to use Spack for environment management",
    )
    use_mise: bool = Field(
        default=True,
        description="Whether to use mise for tool version management",
    )


class SubprojectConfig(BaseModel):
    """Configuration for a single subproject in a monorepo.

    This model represents the configuration for one subproject,
    including its template, path, and dependencies on other subprojects.
    """

    model_config = ConfigDict(frozen=True)

    name: str = Field(
        ...,
        description="Subproject name (used as module name in justfile)",
        min_length=1,
    )
    template: str = Field(
        ...,
        description="Name of the cookiecutter template to use",
        min_length=1,
    )
    path: Path = Field(
        ...,
        description="Relative path within the monorepo for this subproject",
    )
    dependencies: list[str] = Field(
        default_factory=list,
        description="Names of other subprojects this one depends on",
    )
    template_context: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional context variables to pass to cookiecutter",
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate subproject name format."""
        if not re.match(r"^[a-z][a-z0-9_-]*$", v):
            msg = (
                f"Subproject name '{v}' must be lowercase, start with a letter, "
                "and contain only letters, numbers, underscores, and hyphens"
            )
            raise ValueError(msg)
        return v

    @field_validator("path", mode="before")
    @classmethod
    def validate_path(cls, v: str | Path) -> Path:
        """Convert string to Path and validate."""
        path = Path(v) if isinstance(v, str) else v
        if path.is_absolute():
            msg = f"Subproject path '{path}' must be relative, not absolute"
            raise ValueError(msg)
        return path


class MonorepoConfig(BaseModel):
    """Complete configuration for a monorepo.

    This model represents the full configuration needed to create
    a monorepo, including all subprojects and environment settings.
    """

    model_config = ConfigDict(frozen=True)

    name: str = Field(
        ...,
        description="Monorepo name",
        min_length=1,
    )
    path: Path = Field(
        ...,
        description="Path where the monorepo will be created",
    )
    subprojects: list[SubprojectConfig] = Field(
        default_factory=list,
        description="List of subproject configurations",
    )
    environment: EnvironmentConfig = Field(
        default_factory=EnvironmentConfig,
        description="Environment configuration",
    )
    template_source: TemplateSourceConfig | None = Field(
        default=None,
        description="Template source configuration for add-subproject functionality",
    )
    create_docs_dir: bool = Field(
        default=True,
        description="Whether to create a root docs/ directory with standard subdirectories",
    )
    create_github_dir: bool = Field(
        default=True,
        description="Whether to create a .github/ directory with workflow templates",
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate monorepo name format."""
        if not re.match(r"^[a-z][a-z0-9_-]*$", v):
            msg = (
                f"Monorepo name '{v}' must be lowercase, start with a letter, "
                "and contain only letters, numbers, underscores, and hyphens"
            )
            raise ValueError(msg)
        return v

    @model_validator(mode="after")
    def validate_unique_subproject_names(self) -> MonorepoConfig:
        """Ensure all subproject names are unique."""
        names = [sp.name for sp in self.subprojects]
        duplicates = [name for name in names if names.count(name) > 1]
        if duplicates:
            msg = f"Duplicate subproject names: {set(duplicates)}"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_unique_subproject_paths(self) -> MonorepoConfig:
        """Ensure all subproject paths are unique."""
        paths = [str(sp.path) for sp in self.subprojects]
        duplicates = [path for path in paths if paths.count(path) > 1]
        if duplicates:
            msg = f"Duplicate subproject paths: {set(duplicates)}"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_dependencies_exist(self) -> MonorepoConfig:
        """Ensure all dependencies reference existing subprojects."""
        names = {sp.name for sp in self.subprojects}
        for sp in self.subprojects:
            for dep in sp.dependencies:
                if dep not in names:
                    msg = (
                        f"Subproject '{sp.name}' depends on '{dep}', "
                        f"but no subproject with that name exists"
                    )
                    raise ValueError(msg)
        return self

    def get_subproject(self, name: str) -> SubprojectConfig | None:
        """Get a subproject by name.

        Args:
            name: Name of the subproject to find.

        Returns:
            The SubprojectConfig if found, None otherwise.
        """
        for sp in self.subprojects:
            if sp.name == name:
                return sp
        return None


class EnvironmentToolInfo(BaseModel):
    """Environment tool information for a subproject.

    This model tracks which environment management tools a subproject uses
    and what specific packages/tools it contributes to the monorepo environment.

    Attributes:
        tools: List of environment tools used (spack, mise, mamba)
        spack_specs: Spack package specs contributed by this project
        mise_tools: mise tools and versions contributed by this project
        mamba_packages: mamba/conda packages contributed by this project
    """

    model_config = ConfigDict(frozen=True)

    tools: list[str] = Field(
        default_factory=list,
        description="List of environment tools used (spack, mise, mamba)",
    )
    spack_specs: list[str] = Field(
        default_factory=list,
        description="Spack package specs contributed by this project",
    )
    mise_tools: dict[str, str] = Field(
        default_factory=dict,
        description="mise tools and versions contributed by this project",
    )
    mamba_packages: list[str] = Field(
        default_factory=list,
        description="mamba/conda packages contributed by this project",
    )

    @classmethod
    def from_requirements(cls, requirements: "EnvironmentRequirements") -> EnvironmentToolInfo:
        """Create EnvironmentToolInfo from detected requirements.

        Args:
            requirements: The detected environment requirements.

        Returns:
            EnvironmentToolInfo instance.
        """
        # Import here to avoid circular import at module level
        from monorepo_builder.environment.detector import EnvironmentRequirements

        if not isinstance(requirements, EnvironmentRequirements):
            msg = f"Expected EnvironmentRequirements, got {type(requirements)}"
            raise TypeError(msg)

        return cls(
            tools=[tool.value for tool in requirements.tools if tool != EnvironmentTool.NONE],
            spack_specs=list(requirements.spack_specs),
            mise_tools=requirements.mise_tools_dict,
            mamba_packages=list(requirements.mamba_packages),
        )

    @property
    def has_spack(self) -> bool:
        """Check if Spack is used."""
        return EnvironmentTool.SPACK.value in self.tools

    @property
    def has_mise(self) -> bool:
        """Check if mise is used."""
        return EnvironmentTool.MISE.value in self.tools

    @property
    def has_mamba(self) -> bool:
        """Check if mamba/conda is used."""
        return EnvironmentTool.MAMBA.value in self.tools

    @property
    def is_empty(self) -> bool:
        """Check if no environment tools are configured."""
        return not self.tools


class ProjectMetadata(BaseModel):
    """Metadata for a single project in .monorepo.yaml.

    This model represents the stored metadata for a subproject,
    including its template, dependencies, and environment tool information.
    """

    model_config = ConfigDict(frozen=True)

    template: str = Field(
        ...,
        description="Name of the template used to generate this project",
    )
    path: str = Field(
        ...,
        description="Relative path to the project directory",
    )
    dependencies: list[str] = Field(
        default_factory=list,
        description="Names of projects this one depends on",
    )
    environment: EnvironmentToolInfo = Field(
        default_factory=EnvironmentToolInfo,
        description="Environment tool information for this project",
    )


class EnvironmentMetadata(BaseModel):
    """Environment metadata stored in .monorepo.yaml."""

    model_config = ConfigDict(frozen=True)

    python_version: str = Field(
        default="3.12",
        description="Python version used in the monorepo",
    )
    use_spack: bool = Field(
        default=False,
        description="Whether Spack is used for environment management",
    )
    use_mise: bool = Field(
        default=True,
        description="Whether mise is used for tool version management",
    )


class MonorepoMetadata(BaseModel):
    """Schema for .monorepo.yaml file.

    This model represents the complete metadata stored in the
    .monorepo.yaml file at the root of a monorepo.

    Attributes:
        version: Schema version for the .monorepo.yaml file.
        name: Name of the monorepo.
        created_with: Tool that created this monorepo.
        created_at: Timestamp when the monorepo was created.
        template_source: Optional template source configuration for add-subproject.
        projects: Map of project names to their metadata.
        environment: Environment configuration.
    """

    model_config = ConfigDict(frozen=True)

    version: str = Field(
        default="1.0",
        description="Schema version for the .monorepo.yaml file",
    )
    name: str = Field(
        ...,
        description="Name of the monorepo",
    )
    created_with: str = Field(
        default="cookiecutters-monorepo-builder",
        description="Tool that created this monorepo",
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the monorepo was created",
    )
    template_source: TemplateSourceConfig | None = Field(
        default=None,
        description="Template source configuration for add-subproject functionality",
    )
    projects: dict[str, ProjectMetadata] = Field(
        default_factory=dict,
        description="Map of project names to their metadata",
    )
    environment: EnvironmentMetadata = Field(
        default_factory=EnvironmentMetadata,
        description="Environment configuration",
    )

    @classmethod
    def from_config(cls, config: MonorepoConfig) -> MonorepoMetadata:
        """Create metadata from a MonorepoConfig.

        Args:
            config: The monorepo configuration to convert.

        Returns:
            MonorepoMetadata instance.
        """
        projects = {
            sp.name: ProjectMetadata(
                template=sp.template,
                path=str(sp.path),
                dependencies=sp.dependencies,
            )
            for sp in config.subprojects
        }

        environment = EnvironmentMetadata(
            python_version=config.environment.python_version,
            use_spack=config.environment.use_spack,
            use_mise=config.environment.use_mise,
        )

        return cls(
            name=config.name,
            template_source=config.template_source,
            projects=projects,
            environment=environment,
        )
