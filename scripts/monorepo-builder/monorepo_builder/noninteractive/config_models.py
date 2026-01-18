"""Pydantic models for non-interactive TOML configuration files.

These models represent the structure of TOML configuration files used
for non-interactive monorepo creation. They are distinct from the core
models which represent the internal configuration state.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ToolConfig(BaseModel):
    """Configuration for a single tool version specification.

    Can be created from either a simple version string or a dict with
    version and optional source fields.
    """

    model_config = ConfigDict(frozen=True)

    version: str = Field(
        ...,
        description="Version string for the tool (e.g., '3.12', '14', '18.1')",
    )
    source: str | None = Field(
        default=None,
        description="Preferred source (e.g., 'system_path', 'spack_installed', 'mise')",
    )


class PostGenerationConfig(BaseModel):
    """Post-generation action configuration."""

    model_config = ConfigDict(frozen=True)

    run_update_prek: bool = Field(
        default=False,
        description="Run 'just update-prek' after generation",
    )
    run_validate: bool = Field(
        default=False,
        description="Run 'just validate' after generation",
    )


class SubprojectFileConfig(BaseModel):
    """Configuration for a single subproject from a TOML file.

    This model represents the structure of a subproject configuration
    as it appears in a TOML file, before conversion to internal models.
    """

    model_config = ConfigDict(frozen=True)

    template: str = Field(
        ...,
        description="Name of the cookiecutter template to use",
        min_length=1,
    )
    name: str = Field(
        ...,
        description="Subproject name",
        min_length=1,
    )
    path: str | None = Field(
        default=None,
        description="Subproject path within the monorepo (defaults to name)",
    )
    dependencies: list[str] = Field(
        default_factory=list,
        description="Names of other subprojects this one depends on",
    )
    cookiecutter: dict[str, Any] = Field(
        default_factory=dict,
        description="Non-private cookiecutter arguments",
    )
    tools: dict[str, ToolConfig | str] = Field(
        default_factory=dict,
        description="Tool version specifications",
    )
    post_generation: PostGenerationConfig = Field(
        default_factory=PostGenerationConfig,
        description="Post-generation action configuration",
    )

    @field_validator("tools", mode="before")
    @classmethod
    def normalize_tools(cls, v: dict[str, Any]) -> dict[str, ToolConfig | str]:
        """Convert tool specifications to ToolConfig objects.

        Handles both simple version strings and dict specifications.
        """
        if not isinstance(v, dict):
            return v

        result: dict[str, ToolConfig | str] = {}
        for tool_name, tool_spec in v.items():
            if isinstance(tool_spec, str):
                result[tool_name] = tool_spec
            elif isinstance(tool_spec, dict):
                result[tool_name] = ToolConfig(**tool_spec)
            else:
                result[tool_name] = tool_spec
        return result

    @property
    def effective_path(self) -> str:
        """Get the effective path, defaulting to name if not specified."""
        return self.path if self.path is not None else self.name

    def get_tool_version(self, tool_name: str) -> str | None:
        """Get the version string for a tool."""
        tool = self.tools.get(tool_name)
        if tool is None:
            return None
        if isinstance(tool, str):
            return tool
        return tool.version

    def get_tool_source(self, tool_name: str) -> str | None:
        """Get the source preference for a tool."""
        tool = self.tools.get(tool_name)
        if tool is None or isinstance(tool, str):
            return None
        return tool.source


class EnvironmentFileConfig(BaseModel):
    """Environment configuration from a TOML file."""

    model_config = ConfigDict(frozen=True)

    python_version: str = Field(
        default="3.12",
        description="Python version to use (e.g., '3.12')",
    )
    use_spack: bool = Field(
        default=False,
        description="Whether to use Spack for environment management",
    )
    use_mise: bool = Field(
        default=True,
        description="Whether to use mise for tool version management",
    )


class MonorepoFileConfig(BaseModel):
    """Complete monorepo configuration from a TOML file.

    This model represents the structure of a monorepo.toml configuration
    file used with the 'build' command.
    """

    model_config = ConfigDict(frozen=True)

    name: str = Field(
        ...,
        description="Monorepo name",
        min_length=1,
    )
    output_directory: Path = Field(
        ...,
        description="Path where the monorepo will be created",
    )
    templates_directory: Path | None = Field(
        default=None,
        description="Path to templates directory (auto-detected if not specified)",
    )
    environment: EnvironmentFileConfig = Field(
        default_factory=EnvironmentFileConfig,
        description="Environment configuration",
    )
    subprojects: list[SubprojectFileConfig] = Field(
        default_factory=list,
        description="List of subproject configurations",
    )

    @field_validator("output_directory", mode="before")
    @classmethod
    def expand_output_directory(cls, v: str | Path) -> Path:
        """Expand ~ in output directory path."""
        if isinstance(v, str):
            return Path(v).expanduser()
        return v.expanduser()

    @field_validator("templates_directory", mode="before")
    @classmethod
    def expand_templates_directory(cls, v: str | Path | None) -> Path | None:
        """Expand ~ in templates directory path."""
        if v is None:
            return None
        if isinstance(v, str):
            return Path(v).expanduser()
        return v.expanduser()

    @model_validator(mode="after")
    def validate_unique_subproject_names(self) -> MonorepoFileConfig:
        """Ensure all subproject names are unique."""
        names = [sp.name for sp in self.subprojects]
        duplicates = [name for name in names if names.count(name) > 1]
        if duplicates:
            msg = f"Duplicate subproject names: {set(duplicates)}"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_unique_subproject_paths(self) -> MonorepoFileConfig:
        """Ensure all subproject paths are unique."""
        paths = [sp.effective_path for sp in self.subprojects]
        duplicates = [path for path in paths if paths.count(path) > 1]
        if duplicates:
            msg = f"Duplicate subproject paths: {set(duplicates)}"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_dependencies_exist(self) -> MonorepoFileConfig:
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

    def get_subproject(self, name: str) -> SubprojectFileConfig | None:
        """Get a subproject by name."""
        for sp in self.subprojects:
            if sp.name == name:
                return sp
        return None
