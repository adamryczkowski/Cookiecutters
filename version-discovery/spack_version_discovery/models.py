"""Pydantic models for version discovery."""

from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator


class VersionSource(str, Enum):
    """Source of a discovered version."""

    SYSTEM_PATH = "system_path"
    SPACK_INSTALLED = "spack_installed"
    SPACK_BUILDCACHE = "spack_buildcache"
    SPACK_REPOSITORY = "spack_repository"
    # Mise sources
    MISE = "mise"  # Installed via mise
    MISE_REMOTE = "mise_remote"  # Available for download via mise
    # Mamba/Conda sources
    MAMBA = "mamba"  # Installed in mamba/conda environments
    MAMBA_REMOTE = "mamba_remote"  # Available in conda-forge/channels
    # Pyenv sources
    PYENV = "pyenv"  # Installed via pyenv
    PYENV_REMOTE = "pyenv_remote"  # Available for download via pyenv
    # Vcpkg sources (C/C++ build tools)
    VCPKG = "vcpkg"  # Installed via vcpkg
    VCPKG_REMOTE = "vcpkg_remote"  # Available for download via vcpkg
    # Homebrew sources
    BREW = "brew"  # Installed via Homebrew
    BREW_REMOTE = "brew_remote"  # Available for download via Homebrew


class VersionInfo(BaseModel):
    """Information about a discovered version."""

    version: str = Field(..., description="Version string (e.g., '3.10.5')")
    source: VersionSource = Field(..., description="Source of this version")
    path: Path | None = Field(None, description="Path to the tool if available")
    spack_spec: str | None = Field(None, description="Full Spack spec if applicable")
    variants: dict[str, Any] = Field(
        default_factory=dict, description="Spack variants if applicable"
    )
    is_installed: bool = Field(False, description="Whether this version is already installed")
    priority: int = Field(0, description="Priority for selection (higher = preferred)")

    @field_validator("version")
    @classmethod
    def validate_version(cls, v: str) -> str:
        """Validate version string is not empty."""
        if not v or not v.strip():
            raise ValueError("Version string cannot be empty")
        return v.strip()

    def __lt__(self, other: "VersionInfo") -> bool:
        """Compare versions for sorting (by priority, then version)."""
        if self.priority != other.priority:
            return self.priority < other.priority
        return self.version < other.version

    def __eq__(self, other: object) -> bool:
        """Check equality based on version and source."""
        if not isinstance(other, VersionInfo):
            return NotImplemented
        return self.version == other.version and self.source == other.source

    def __hash__(self) -> int:
        """Hash based on version and source."""
        return hash((self.version, self.source))


class ToolRequirement(BaseModel):
    """Requirement specification for a tool."""

    name: str = Field(..., description="Tool name (e.g., 'python', 'cmake')")
    version_constraint: str = Field(
        "", description="Version constraint (e.g., '>=3.10', '~=3.10.0')"
    )
    required: bool = Field(True, description="Whether this tool is required")
    spack_package: str | None = Field(
        None, description="Spack package name if different from tool name"
    )
    variants: dict[str, Any] = Field(default_factory=dict, description="Required Spack variants")
    prefer_installed: bool = Field(True, description="Prefer already installed versions")
    prefer_buildcache: bool = Field(
        True, description="Prefer buildcache versions over building from source"
    )
    use_system: bool = Field(
        False,
        description=(
            "INTERACTIVE MODE ONLY: Allow system PATH versions to be shown and selected. "
            "This flag is IGNORED in auto_select (non-interactive mode) because system "
            "versions are not reproducible - they vary between machines and can change "
            "unexpectedly. In non-interactive mode, only package-manager versions "
            "(Spack, Mamba, vcpkg, mise, pyenv) are considered, as they provide "
            "reproducible, version-locked installations."
        ),
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate tool name is not empty."""
        if not v or not v.strip():
            raise ValueError("Tool name cannot be empty")
        return v.strip().lower()

    @property
    def effective_spack_package(self) -> str:
        """Get the effective Spack package name."""
        return self.spack_package or self.name


class TemplateMetadata(BaseModel):
    """Metadata about the template."""

    name: str = Field(..., description="Template name")
    version: str = Field("1.0.0", description="Template version")
    description: str = Field("", description="Template description")


class TemplateMetafile(BaseModel):
    """Complete template metafile structure."""

    template: TemplateMetadata = Field(..., description="Template metadata")
    tools: dict[str, ToolRequirement] = Field(default_factory=dict, description="Tool requirements")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TemplateMetafile":
        """Create a TemplateMetafile from a dictionary (e.g., parsed TOML)."""
        template_data = data.get("template", {})
        tools_data = data.get("tools", {})

        # Convert tools dict to ToolRequirement objects
        tools = {}
        for name, tool_config in tools_data.items():
            if isinstance(tool_config, dict):
                # Handle version constraint shorthand
                if "version" in tool_config and "version_constraint" not in tool_config:
                    tool_config["version_constraint"] = tool_config.pop("version")
                tools[name] = ToolRequirement(name=name, **tool_config)
            elif isinstance(tool_config, str):
                # Simple version constraint string
                tools[name] = ToolRequirement(name=name, version_constraint=tool_config)
            else:
                tools[name] = ToolRequirement(name=name)

        return cls(
            template=TemplateMetadata(**template_data),
            tools=tools,
        )


class DiscoveryResult(BaseModel):
    """Result of version discovery for a single tool."""

    requirement: ToolRequirement = Field(..., description="Original requirement")
    versions: list[VersionInfo] = Field(default_factory=list, description="Discovered versions")
    selected: VersionInfo | None = Field(None, description="Selected version (if any)")
    error: str | None = Field(None, description="Error message if discovery failed")

    @property
    def has_versions(self) -> bool:
        """Check if any versions were discovered."""
        return len(self.versions) > 0

    @property
    def is_satisfied(self) -> bool:
        """Check if the requirement is satisfied."""
        return self.selected is not None or not self.requirement.required


class DiscoveryReport(BaseModel):
    """Complete discovery report for all tools."""

    metafile_path: Path | None = Field(None, description="Path to the metafile")
    results: dict[str, DiscoveryResult] = Field(
        default_factory=dict, description="Results by tool name"
    )

    @property
    def all_satisfied(self) -> bool:
        """Check if all requirements are satisfied."""
        return all(result.is_satisfied for result in self.results.values())

    @property
    def unsatisfied_requirements(self) -> list[str]:
        """Get list of unsatisfied required tools."""
        return [name for name, result in self.results.items() if not result.is_satisfied]
