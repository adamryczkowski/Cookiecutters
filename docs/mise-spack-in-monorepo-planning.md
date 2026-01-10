# Mise and Spack Integration in Monorepo Planning

## Overview

This document outlines the plan for integrating environment and dependency management tools (Spack, mise-en-place, mamba, etc.) into the monorepo builder. The key challenge is that when a monorepo is declared, it is not known a priori which environment/dependency management tools will be used. The monorepo must be ready to integrate with these tools later, and adding/removing subprojects must dynamically adjust the root-level configuration files.

**Plan Date:** January 8, 2025

**Research Sources (verified January 10, 2026):**
- mise-en-place configuration: https://mise.jdx.dev/configuration.html (last updated: Jan 8, 2026)
- Spack environments: https://spack.readthedocs.io/en/latest/environments.html (Spack 1.2.0.dev0, last updated: Jan 8, 2026)

---

## Table of Contents

1. [Problem Statement](#1-problem-statement)
2. [Detecting Environment/Dependency Management Tools](#2-detecting-environmentdependency-management-tools)
3. [Inferring Tool Selection from Configuration Files](#3-inferring-tool-selection-from-configuration-files)
4. [Modifying Monorepo for Introduced Tools](#4-modifying-monorepo-for-introduced-tools)
5. [Removing Tool Instrumentation](#5-removing-tool-instrumentation)
6. [Implementation Design](#6-implementation-design)
7. [Configuration File Formats](#7-configuration-file-formats)
8. [Integration with Existing Architecture](#8-integration-with-existing-architecture)
9. [Native Monorepo Support in Tools](#9-native-monorepo-support-in-tools)
10. [Mamba as an Alternative to Spack and mise](#10-mamba-as-an-alternative-to-spack-and-mise)
11. [Implementation Milestones](#11-implementation-milestones)

---

## 1. Problem Statement

### Current Situation

The monorepo builder creates a monorepo shell without knowing which environment/dependency management tools will be needed. Each subproject template may require different tools:

| Template | Environment Tools | Dependency Tools |
|----------|-------------------|------------------|
| `simple-python-1` | Spack (Python) | Poetry |
| `simple-cpp23` | Spack (GCC, LLVM, CMake) | CMake |
| `nanobind-cpp23-poetry` | Spack (C++ toolchain) | Poetry + CMake |
| `slidev-presentation` | mise (Node.js, pnpm) | pnpm |
| `flutter-cpp-ffi` | mise (Flutter, Java) + Spack (C++) | Flutter + CMake |
| `asciidoc-framework` | Spack (Ruby) | Bundler |
| `bash` | None | None |
| `mcp-server-python` | Spack (Python) | Poetry |

### Challenges

1. **Dynamic Tool Discovery**: When adding a subproject, we must detect what tools it requires
2. **Configuration Aggregation**: Root-level config files must aggregate requirements from all subprojects
3. **Graceful Removal**: When the last subproject requiring a tool is removed, the tool's configuration should be cleaned up
4. **Conflict Resolution**: Different subprojects may require different versions of the same tool

---

## 2. Detecting Environment/Dependency Management Tools

### 2.1 Detection Strategy

When a subproject is added to the monorepo, the builder must detect which environment/dependency management tools are required. This is done through a multi-layered approach:

#### Layer 1: Template Metadata (Primary Source)

Extend `template-meta.toml` to declare environment tool requirements:

```toml
# template-meta.toml - Extended for environment tools

[template]
is_monorepo_template = false
dependency_format = "poetry"

[environment]
# List of environment management tools this template uses
# Values: "spack" | "mise" | "mamba" | "none"
tools = ["spack"]

# Specific tool configurations (optional, for documentation)
[environment.spack]
# Categories of packages this template needs from Spack
categories = ["python"]

[environment.mise]
# Categories of tools this template needs from mise
categories = []
```

#### Layer 2: Configuration File Detection (Secondary Source)

Scan the generated subproject for configuration files:

| File | Tool | Detection Logic |
|------|------|-----------------|
| `spack.yaml` | Spack | File exists |
| `mise.toml` | mise | File exists |
| `environment.yml` | mamba/conda | File exists |
| `pyproject.toml` | Poetry | File exists with `[tool.poetry]` section |
| `CMakeLists.txt` | CMake | File exists |
| `package.json` | npm/pnpm | File exists |
| `Gemfile` | Bundler | File exists |

#### Layer 3: Content Analysis (Tertiary Source)

Parse configuration files to extract specific requirements:

```python
# Example: Extracting Spack specs from spack.yaml
def extract_spack_specs(spack_yaml_path: Path) -> list[str]:
    """Extract Spack package specs from a spack.yaml file."""
    with open(spack_yaml_path) as f:
        data = yaml.safe_load(f)

    specs = data.get("spack", {}).get("specs", [])
    return specs
```

### 2.2 Detection Algorithm

```python
# monorepo_builder/environment/detector.py

from pathlib import Path
from dataclasses import dataclass
from enum import Enum

class EnvironmentTool(Enum):
    SPACK = "spack"
    MISE = "mise"
    MAMBA = "mamba"
    NONE = "none"

@dataclass
class EnvironmentRequirements:
    """Requirements detected from a subproject."""
    tools: set[EnvironmentTool]
    spack_specs: list[str]
    mise_tools: dict[str, str]  # tool -> version
    mamba_packages: list[str]
    python_version: str | None
    node_version: str | None

class EnvironmentDetector:
    """Detects environment tool requirements from a subproject."""

    def detect(self, subproject_path: Path) -> EnvironmentRequirements:
        """Detect all environment requirements from a subproject."""
        tools = set()
        spack_specs = []
        mise_tools = {}
        mamba_packages = []
        python_version = None
        node_version = None

        # Check for Spack
        spack_yaml = subproject_path / "spack.yaml"
        if spack_yaml.exists():
            tools.add(EnvironmentTool.SPACK)
            spack_specs = self._parse_spack_yaml(spack_yaml)
            python_version = self._extract_python_version(spack_specs)

        # Check for mise
        mise_toml = subproject_path / "mise.toml"
        if mise_toml.exists():
            tools.add(EnvironmentTool.MISE)
            mise_tools = self._parse_mise_toml(mise_toml)
            node_version = mise_tools.get("node")

        # Check for mamba/conda
        env_yml = subproject_path / "environment.yml"
        if env_yml.exists():
            tools.add(EnvironmentTool.MAMBA)
            mamba_packages = self._parse_environment_yml(env_yml)

        if not tools:
            tools.add(EnvironmentTool.NONE)

        return EnvironmentRequirements(
            tools=tools,
            spack_specs=spack_specs,
            mise_tools=mise_tools,
            mamba_packages=mamba_packages,
            python_version=python_version,
            node_version=node_version,
        )

    def _parse_spack_yaml(self, path: Path) -> list[str]:
        """Parse spack.yaml and extract specs."""
        import yaml
        with open(path) as f:
            data = yaml.safe_load(f)
        return data.get("spack", {}).get("specs", [])

    def _parse_mise_toml(self, path: Path) -> dict[str, str]:
        """Parse mise.toml and extract tools."""
        import tomllib
        with open(path, "rb") as f:
            data = tomllib.load(f)
        return data.get("tools", {})

    def _parse_environment_yml(self, path: Path) -> list[str]:
        """Parse environment.yml and extract dependencies."""
        import yaml
        with open(path) as f:
            data = yaml.safe_load(f)
        return data.get("dependencies", [])

    def _extract_python_version(self, specs: list[str]) -> str | None:
        """Extract Python version from Spack specs."""
        for spec in specs:
            if spec.startswith("python@"):
                # Extract version: "python@3.12" -> "3.12"
                return spec.split("@")[1].split(":")[0]
        return None
```

---

## 3. Inferring Tool Selection from Configuration Files

### 3.1 Root-Level Configuration File Detection

When operating on an existing monorepo, the builder must infer which tools are in use by examining root-level configuration files:

| Configuration File | Tool | Inference |
|-------------------|------|-----------|
| `spack.yaml` | Spack | Spack is used for environment management |
| `mise.toml` | mise | mise is used for tool version management |
| `environment.yml` | mamba | mamba/conda is used for environment management |
| `pyproject.toml` (root) | Poetry | Poetry workspace may be in use |
| `.mise.toml` | mise | mise with hidden config file |

### 3.2 Inference Algorithm

```python
# monorepo_builder/environment/inference.py

from pathlib import Path
from dataclasses import dataclass

@dataclass
class MonorepoEnvironmentState:
    """Current state of environment tools in a monorepo."""
    has_spack: bool
    has_mise: bool
    has_mamba: bool
    spack_yaml_path: Path | None
    mise_toml_path: Path | None
    environment_yml_path: Path | None

    # Aggregated requirements from all subprojects
    all_spack_specs: list[str]
    all_mise_tools: dict[str, str]
    all_mamba_packages: list[str]

class MonorepoEnvironmentInference:
    """Infers environment tool state from monorepo root."""

    def infer(self, monorepo_root: Path) -> MonorepoEnvironmentState:
        """Infer environment state from existing configuration files."""
        spack_yaml = monorepo_root / "spack.yaml"
        mise_toml = monorepo_root / "mise.toml"
        mise_hidden = monorepo_root / ".mise.toml"
        env_yml = monorepo_root / "environment.yml"

        # Determine which mise config to use
        mise_path = mise_toml if mise_toml.exists() else (
            mise_hidden if mise_hidden.exists() else None
        )

        return MonorepoEnvironmentState(
            has_spack=spack_yaml.exists(),
            has_mise=mise_path is not None,
            has_mamba=env_yml.exists(),
            spack_yaml_path=spack_yaml if spack_yaml.exists() else None,
            mise_toml_path=mise_path,
            environment_yml_path=env_yml if env_yml.exists() else None,
            all_spack_specs=self._collect_spack_specs(spack_yaml) if spack_yaml.exists() else [],
            all_mise_tools=self._collect_mise_tools(mise_path) if mise_path else {},
            all_mamba_packages=self._collect_mamba_packages(env_yml) if env_yml.exists() else [],
        )

    def _collect_spack_specs(self, path: Path) -> list[str]:
        """Collect all Spack specs from root spack.yaml."""
        import yaml
        with open(path) as f:
            data = yaml.safe_load(f)
        return data.get("spack", {}).get("specs", [])

    def _collect_mise_tools(self, path: Path) -> dict[str, str]:
        """Collect all mise tools from root mise.toml."""
        import tomllib
        with open(path, "rb") as f:
            data = tomllib.load(f)
        return data.get("tools", {})

    def _collect_mamba_packages(self, path: Path) -> list[str]:
        """Collect all mamba packages from root environment.yml."""
        import yaml
        with open(path) as f:
            data = yaml.safe_load(f)
        return data.get("dependencies", [])
```

---

## 4. Modifying Monorepo for Introduced Tools

### 4.1 Strategy: Lazy Initialization

Environment tool configuration files are created **only when the first subproject requiring that tool is added**. This follows the principle of minimal configuration.

### 4.2 Spack Configuration Aggregation

When a subproject with Spack requirements is added:

1. **If `spack.yaml` doesn't exist at root**: Create it with the subproject's specs
2. **If `spack.yaml` exists**: Merge the subproject's specs into the root file

#### Root `spack.yaml` Structure

```yaml
---
# Aggregated Spack environment for monorepo
# This file is auto-generated by monorepo-builder.
# Individual subproject requirements are merged here.
#
# Source subprojects:
#   - lib-core (Python 3.12)
#   - lib-cpp (GCC 15, LLVM 21, CMake 3.31)
#   - app-main (Python 3.12)

spack:
  specs:
    # Python (from: lib-core, app-main)
    - python@3.12

    # C++ Toolchain (from: lib-cpp)
    - "gcc@15"
    - "llvm@21"
    - "cmake@=3.31.6"
    - "ninja@=1.12.1"

    # Static analysis (from: lib-cpp)
    - cppcheck
    - valgrind

  view:
    default:
      root: .spack-env/view
      link: roots

  concretizer:
    unify: when_possible
    reuse: true

  packages:
    ncurses:
      require: '@=6.5'
```

#### Spack Aggregation Algorithm

```python
# monorepo_builder/environment/spack_aggregator.py

from pathlib import Path
from ruamel.yaml import YAML

class SpackAggregator:
    """Aggregates Spack specs from multiple subprojects."""

    def __init__(self):
        self.yaml = YAML()
        self.yaml.preserve_quotes = True

    def add_subproject_specs(
        self,
        monorepo_root: Path,
        subproject_name: str,
        specs: list[str],
    ) -> None:
        """Add specs from a subproject to the root spack.yaml."""
        spack_yaml = monorepo_root / "spack.yaml"

        if spack_yaml.exists():
            # Load existing config
            with open(spack_yaml) as f:
                data = self.yaml.load(f)
        else:
            # Create new config
            data = self._create_base_config()

        # Track which subproject contributed each spec
        self._add_specs_with_tracking(data, subproject_name, specs)

        # Write back
        with open(spack_yaml, "w") as f:
            self.yaml.dump(data, f)

    def remove_subproject_specs(
        self,
        monorepo_root: Path,
        subproject_name: str,
    ) -> bool:
        """Remove specs contributed by a subproject.

        Returns True if spack.yaml should be deleted (no more specs).
        """
        spack_yaml = monorepo_root / "spack.yaml"
        if not spack_yaml.exists():
            return False

        with open(spack_yaml) as f:
            data = self.yaml.load(f)

        # Remove specs and tracking for this subproject
        remaining_specs = self._remove_subproject_tracking(data, subproject_name)

        if not remaining_specs:
            # No more specs - delete the file
            return True

        # Write back
        with open(spack_yaml, "w") as f:
            self.yaml.dump(data, f)

        return False

    def _create_base_config(self) -> dict:
        """Create base spack.yaml structure."""
        return {
            "spack": {
                "specs": [],
                "view": {
                    "default": {
                        "root": ".spack-env/view",
                        "link": "roots",
                    }
                },
                "concretizer": {
                    "unify": "when_possible",
                    "reuse": True,
                },
                "packages": {
                    "ncurses": {
                        "require": "@=6.5",
                    }
                },
            }
        }

    def _add_specs_with_tracking(
        self,
        data: dict,
        subproject_name: str,
        specs: list[str],
    ) -> None:
        """Add specs with source tracking in comments."""
        # Implementation uses ruamel.yaml's comment preservation
        # to track which subproject contributed each spec
        pass

    def _remove_subproject_tracking(
        self,
        data: dict,
        subproject_name: str,
    ) -> list[str]:
        """Remove specs from a subproject and return remaining specs."""
        # Implementation removes specs that were only contributed by
        # the removed subproject
        pass
```

### 4.3 mise Configuration Aggregation

Similar approach for mise:

```python
# monorepo_builder/environment/mise_aggregator.py

from pathlib import Path
import tomllib
import tomli_w

class MiseAggregator:
    """Aggregates mise tools from multiple subprojects."""

    def add_subproject_tools(
        self,
        monorepo_root: Path,
        subproject_name: str,
        tools: dict[str, str],
    ) -> None:
        """Add tools from a subproject to the root mise.toml."""
        mise_toml = monorepo_root / "mise.toml"

        if mise_toml.exists():
            with open(mise_toml, "rb") as f:
                data = tomllib.load(f)
        else:
            data = self._create_base_config()

        # Merge tools, handling version conflicts
        self._merge_tools(data, subproject_name, tools)

        with open(mise_toml, "wb") as f:
            tomli_w.dump(data, f)

    def _create_base_config(self) -> dict:
        """Create base mise.toml structure."""
        return {
            "settings": {
                "experimental": True,
            },
            "tools": {},
        }

    def _merge_tools(
        self,
        data: dict,
        subproject_name: str,
        tools: dict[str, str],
    ) -> None:
        """Merge tools, preferring higher versions on conflict."""
        existing_tools = data.get("tools", {})

        for tool, version in tools.items():
            if tool in existing_tools:
                # Version conflict resolution: prefer higher version
                existing_version = existing_tools[tool]
                if self._compare_versions(version, existing_version) > 0:
                    existing_tools[tool] = version
            else:
                existing_tools[tool] = version

        data["tools"] = existing_tools

    def _compare_versions(self, v1: str, v2: str) -> int:
        """Compare version strings. Returns >0 if v1 > v2."""
        # Handle "latest" specially
        if v1 == "latest":
            return 1 if v2 != "latest" else 0
        if v2 == "latest":
            return -1

        # Simple version comparison
        # In production, use packaging.version.parse
        return 0
```

### 4.4 Tracking Subproject Contributions

To properly handle removal, we need to track which subproject contributed which specs/tools. This is stored in `.monorepo.yaml`:

```yaml
# .monorepo.yaml - Extended with environment tracking

version: "1.0"
name: my-monorepo
created_with: cookiecutters-monorepo-builder
created_at: "2025-01-08T12:00:00Z"

projects:
  lib-core:
    template: simple-python-1
    path: lib-core
    dependencies: []
    environment:
      tools: ["spack"]
      spack_specs:
        - "python@3.12"

  lib-cpp:
    template: simple-cpp23
    path: lib-cpp
    dependencies: []
    environment:
      tools: ["spack"]
      spack_specs:
        - "gcc@15"
        - "llvm@21"
        - "cmake@=3.31.6"
        - "ninja@=1.12.1"
        - "cppcheck"
        - "valgrind"

  app-frontend:
    template: slidev-presentation
    path: app-frontend
    dependencies: []
    environment:
      tools: ["mise"]
      mise_tools:
        node: "22"
        pnpm: "latest"
```

---

## 5. Removing Tool Instrumentation

### 5.1 Removal Strategy

When a subproject is removed from the monorepo:

1. **Identify contributed specs/tools**: Look up the subproject's contributions in `.monorepo.yaml`
2. **Check for shared dependencies**: Determine if other subprojects also require these specs/tools
3. **Remove orphaned specs/tools**: Remove specs/tools that are no longer needed by any subproject
4. **Clean up empty config files**: If a config file has no remaining specs/tools, delete it

### 5.2 Removal Algorithm

```python
# monorepo_builder/environment/remover.py

from pathlib import Path
from dataclasses import dataclass

@dataclass
class RemovalResult:
    """Result of removing a subproject's environment contributions."""
    removed_spack_specs: list[str]
    removed_mise_tools: list[str]
    removed_mamba_packages: list[str]
    deleted_spack_yaml: bool
    deleted_mise_toml: bool
    deleted_environment_yml: bool

class EnvironmentRemover:
    """Removes environment contributions when a subproject is deleted."""

    def __init__(
        self,
        spack_aggregator: "SpackAggregator",
        mise_aggregator: "MiseAggregator",
    ):
        self.spack_aggregator = spack_aggregator
        self.mise_aggregator = mise_aggregator

    def remove_subproject(
        self,
        monorepo_root: Path,
        subproject_name: str,
        metadata: "MonorepoMetadata",
    ) -> RemovalResult:
        """Remove all environment contributions from a subproject."""
        project_meta = metadata.projects.get(subproject_name)
        if not project_meta:
            return RemovalResult([], [], [], False, False, False)

        env_info = project_meta.environment

        # Collect specs/tools contributed by this subproject
        contributed_spack = env_info.spack_specs
        contributed_mise = env_info.mise_tools
        contributed_mamba = env_info.mamba_packages

        # Find specs/tools still needed by other subprojects
        other_spack = self._collect_other_spack_specs(metadata, subproject_name)
        other_mise = self._collect_other_mise_tools(metadata, subproject_name)
        other_mamba = self._collect_other_mamba_packages(metadata, subproject_name)

        # Determine what can be removed (orphaned)
        orphaned_spack = [s for s in contributed_spack if s not in other_spack]
        orphaned_mise = [t for t in contributed_mise if t not in other_mise]
        orphaned_mamba = [p for p in contributed_mamba if p not in other_mamba]

        # Remove from root config files
        deleted_spack = False
        deleted_mise = False
        deleted_mamba = False

        if orphaned_spack:
            deleted_spack = self.spack_aggregator.remove_subproject_specs(
                monorepo_root, subproject_name
            )

        if orphaned_mise:
            deleted_mise = self.mise_aggregator.remove_subproject_tools(
                monorepo_root, subproject_name
            )

        # Similar for mamba...

        return RemovalResult(
            removed_spack_specs=orphaned_spack,
            removed_mise_tools=orphaned_mise,
            removed_mamba_packages=orphaned_mamba,
            deleted_spack_yaml=deleted_spack,
            deleted_mise_toml=deleted_mise,
            deleted_environment_yml=deleted_mamba,
        )

    def _collect_other_spack_specs(
        self,
        metadata: "MonorepoMetadata",
        exclude_project: str,
    ) -> set[str]:
        """Collect Spack specs from all projects except the excluded one."""
        specs = set()
        for name, project in metadata.projects.items():
            if name != exclude_project:
                specs.update(project.environment.spack_specs)
        return specs

    def _collect_other_mise_tools(
        self,
        metadata: "MonorepoMetadata",
        exclude_project: str,
    ) -> set[str]:
        """Collect mise tools from all projects except the excluded one."""
        tools = set()
        for name, project in metadata.projects.items():
            if name != exclude_project:
                tools.update(project.environment.mise_tools.keys())
        return tools

    def _collect_other_mamba_packages(
        self,
        metadata: "MonorepoMetadata",
        exclude_project: str,
    ) -> set[str]:
        """Collect mamba packages from all projects except the excluded one."""
        packages = set()
        for name, project in metadata.projects.items():
            if name != exclude_project:
                packages.update(project.environment.mamba_packages)
        return packages
```

---

## 6. Implementation Design

### 6.1 New Module Structure

Add a new `environment` module to the monorepo-builder:

```
scripts/monorepo-builder/
├── monorepo_builder/
│   ├── environment/              # NEW: Environment tool management
│   │   ├── __init__.py
│   │   ├── detector.py           # Detect tool requirements from subprojects
│   │   ├── inference.py          # Infer tool state from monorepo root
│   │   ├── aggregator_base.py    # Base class for aggregators
│   │   ├── spack_aggregator.py   # Spack-specific aggregation
│   │   ├── mise_aggregator.py    # mise-specific aggregation
│   │   ├── mamba_aggregator.py   # mamba-specific aggregation
│   │   ├── remover.py            # Remove tool contributions
│   │   └── version_resolver.py   # Resolve version conflicts
│   │
│   ├── core/
│   │   └── models.py             # MODIFY: Add environment tracking to models
│   │
│   └── ...
```

### 6.2 Model Extensions

Extend the existing Pydantic models:

```python
# monorepo_builder/core/models.py - Extensions

class EnvironmentToolInfo(BaseModel):
    """Environment tool information for a subproject."""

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


class ProjectMetadata(BaseModel):
    """Metadata for a single project in .monorepo.yaml."""

    # ... existing fields ...

    environment: EnvironmentToolInfo = Field(
        default_factory=EnvironmentToolInfo,
        description="Environment tool information for this project",
    )
```

### 6.3 Integration Points

#### On `add-project`

1. Generate subproject from template
2. **NEW**: Detect environment requirements from generated subproject
3. **NEW**: Aggregate requirements into root config files
4. **NEW**: Update `.monorepo.yaml` with environment tracking
5. Adapt subproject for monorepo context
6. Update root justfile with module declaration

#### On `remove-project` (new action)

1. Read subproject's environment contributions from `.monorepo.yaml`
2. **NEW**: Remove orphaned specs/tools from root config files
3. **NEW**: Delete empty config files
4. Remove subproject from `.monorepo.yaml`
5. Remove module declaration from root justfile
6. Optionally delete subproject directory

### 6.4 Justfile Integration

Add environment-related recipes to the root justfile:

```just
# Root justfile - Environment management recipes

# Setup Spack environment (if spack.yaml exists)
[private]
_setup-spack:
    #!/usr/bin/env bash
    set -euo pipefail
    if [[ -f spack.yaml ]]; then
        echo "==> Setting up Spack environment"
        spack env activate -d .
        spack install
    fi

# Setup mise environment (if mise.toml exists)
[private]
_setup-mise:
    #!/usr/bin/env bash
    set -euo pipefail
    if [[ -f mise.toml ]]; then
        echo "==> Setting up mise environment"
        mise install
    fi

# Setup all environments
setup-env: _setup-spack _setup-mise
    echo "==> Environment setup complete"
```

---

## 7. Configuration File Formats

### 7.1 Spack (`spack.yaml`)

Based on existing templates, the Spack configuration follows this structure:

```yaml
---
spack:
  # Root specs - packages to install
  specs:
    - python@3.12
    - "gcc@15"
    - "llvm@21"
    - "cmake@=3.31.6"

  # View configuration for PATH integration
  view:
    default:
      root: .spack-env/view
      link: roots

  # Concretizer settings
  concretizer:
    unify: when_possible
    reuse: true

  # Package-specific requirements
  packages:
    ncurses:
      require: '@=6.5'
```

**Key considerations for aggregation:**
- Specs can use `@` (version range) or `@=` (exact version)
- Version conflicts must be resolved (prefer higher version or exact match)
- Some specs may have quotes (e.g., `"gcc@15"`) for YAML compatibility

### 7.2 mise (`mise.toml`)

Based on existing templates:

```toml
# mise-en-place configuration
# https://mise.jdx.dev/

[env]
# Environment variables
FLUTTER_ROOT = "{{xdg_data_home}}/mise/installs/flutter/3.27.3"

[tools]
# Tool versions
node = "22"
pnpm = "latest"
flutter = "3.27.3"
java = "temurin-21"
pre-commit = "latest"
just = "latest"

[settings]
experimental = true
```

**Key considerations for aggregation:**
- Tools section maps tool names to versions
- "latest" is a valid version specifier
- Environment variables may need path adjustments for monorepo context

### 7.3 pyproject.toml (Poetry)

For Python dependency management:

```toml
[tool.poetry.dependencies]
python = "^3.12"
# Path dependencies for inter-project references
lib-core = { path = "../lib-core", develop = true }
```

**Key considerations:**
- Path dependencies use relative paths
- `develop = true` enables editable installs

### 7.4 environment.yml (mamba/conda)

```yaml
name: my-project
channels:
  - conda-forge
dependencies:
  - python=3.12
  - numpy
  - pandas
```

---

## 8. Integration with Existing Architecture

### 8.1 Compatibility with Existing Design

This plan integrates with the existing monorepo-builder architecture:

| Existing Component | Integration Point |
|-------------------|-------------------|
| `TemplateDiscovery` | Extended to read environment metadata from `template-meta.toml` |
| `TemplateGenerator` | No changes needed |
| `AdapterRegistry` | Extended to include environment adapters |
| `MonorepoMetadata` | Extended with `EnvironmentToolInfo` per project |
| `RootFileGenerator` | Extended to generate/update environment config files |
| `JustfileProcessor` | Extended to add environment setup recipes |

### 8.2 Backward Compatibility

- Existing monorepos without environment tracking will work (empty environment info)
- Templates without `[environment]` in `template-meta.toml` will use detection-based approach
- Root config files created manually will be preserved and merged with

### 8.3 Testing Strategy

1. **Unit tests** for each aggregator (Spack, mise, mamba)
2. **Integration tests** for add/remove workflows
3. **End-to-end tests** with real templates:
   - Add Python project (Spack for Python)
   - Add C++ project (Spack for toolchain)
   - Add Node.js project (mise for Node)
   - Remove projects and verify cleanup

### 8.4 Future Extensions

This design supports future additions:

- **Nix**: Add `NixAggregator` for `flake.nix` management
- **Docker**: Add `DockerAggregator` for `docker-compose.yml`
- **asdf**: Add `AsdfAggregator` for `.tool-versions`

---

## 9. Native Monorepo Support in Tools

Based on research of the official documentation (January 2026), both mise and Spack have native monorepo support features that should be leveraged.

### 9.1 mise Monorepo Support

mise has experimental monorepo support via the `experimental_monorepo_root` setting:

```toml
# Root mise.toml
experimental_monorepo_root = true

[settings]
experimental = true

[tools]
node = "22"
```

**Key features (from https://mise.jdx.dev/configuration.html):**
- Tasks in subdirectories are available with namespaced paths (e.g., `//projects/frontend:build`)
- Subdirectory tasks inherit tools from parent configs
- Tasks are only loaded when needed
- All descendant config files are **implicitly trusted** when the root is trusted
- Eliminates the need to individually trust each subdirectory's configuration

**Configuration hierarchy:**
- mise uses hierarchical configuration merging
- Tools are additive with overrides (closer to current directory wins)
- Tasks are completely replaced per task
- Settings are additive with overrides

**Implication for monorepo builder:**
- Consider using `experimental_monorepo_root = true` in root `mise.toml`
- Subprojects can have their own `mise.toml` that inherits from root
- This reduces the need for complex aggregation logic

### 9.2 Spack Included Concrete Environments

Spack has native support for combining environments via `include_concrete`:

```yaml
# Root spack.yaml
spack:
  specs: []
  concretizer:
    unify: true
  include_concrete:
    - /absolute/path/to/subproject1/spack.yaml
    - $spack/../subproject2/spack.yaml
```

**Key features (from https://spack.readthedocs.io/en/latest/environments.html):**
- Gathers information from existing environment's `spack.lock` files
- Creates a combined environment from multiple sources
- Supports absolute paths and Spack config variables
- Re-concretization updates the combined environment

**Implication for monorepo builder:**
- Consider using `include_concrete` to reference subproject environments
- This allows subprojects to maintain their own `spack.yaml` files
- Root `spack.yaml` becomes a thin aggregator
- Changes to subproject environments require re-concretization at root

### 9.3 Alternative Architecture: Hierarchical vs Aggregated

Based on the native monorepo support, we have two architectural options:

#### Option A: Aggregated (Current Plan)
- Root config files contain all specs/tools from all subprojects
- Subproject config files are parsed and merged into root
- Requires tracking which subproject contributed what

**Pros:**
- Single source of truth at root
- Works with tools that don't have native monorepo support

**Cons:**
- Complex aggregation and removal logic
- Potential for merge conflicts

#### Option B: Hierarchical (Leveraging Native Support)
- Root config files reference subproject configs
- Subprojects maintain their own complete config files
- Tools handle the merging natively

**Pros:**
- Simpler implementation
- Subprojects are more self-contained
- Native tool support handles edge cases

**Cons:**
- Requires tools with native monorepo support
- May not work for all tools (mamba doesn't have this)

#### Recommendation: Hybrid Approach

Use **hierarchical** for tools with native support (mise, Spack) and **aggregated** for tools without (mamba, conda):

```python
class EnvironmentStrategy(Enum):
    HIERARCHICAL = "hierarchical"  # Use native monorepo support
    AGGREGATED = "aggregated"      # Merge into root config

TOOL_STRATEGIES = {
    EnvironmentTool.MISE: EnvironmentStrategy.HIERARCHICAL,
    EnvironmentTool.SPACK: EnvironmentStrategy.HIERARCHICAL,
    EnvironmentTool.MAMBA: EnvironmentStrategy.AGGREGATED,
}
```

---

## 10. Mamba as an Alternative to Spack and mise

Based on research (January 2026), this section evaluates whether mamba/conda can serve as a viable alternative to Spack and mise.

### 10.1 Mamba Overview

**Source:** https://mamba.readthedocs.io/en/latest/

Mamba is a fast, robust, cross-platform package manager that is fully compatible with conda packages. Key characteristics:

- **Drop-in replacement for conda**: Uses the same `environment.yml` format
- **Fast solver**: Uses libsolv for dependency resolution (much faster than conda)
- **Cross-platform**: Windows, macOS, Linux (ARM64 and PPC64LE included)
- **Native dependencies**: Manages native (C/C++) dependencies, not just Python packages

### 10.2 Package Availability Comparison

**Source:** https://anaconda.org/conda-forge

| Package | Spack | mamba/conda-forge | mise |
|---------|-------|-------------------|------|
| Python 3.12 | ✅ | ✅ | ✅ |
| GCC 15 | ✅ | ✅ (15.2.0) | ❌ |
| LLVM 21 | ✅ | ✅ (21.1.8) | ❌ |
| CMake 3.31 | ✅ | ✅ | ❌ |
| Node.js 22 | ❌ | ✅ | ✅ |
| pnpm | ❌ | ✅ | ✅ |
| Flutter | ❌ | ❌ | ✅ |
| Java (Temurin) | ✅ | ✅ | ✅ |
| Ruby | ✅ | ✅ | ✅ |

### 10.3 Feature Comparison

| Feature | Spack | mamba/conda | mise |
|---------|-------|-------------|------|
| **Primary use case** | HPC, scientific computing | Data science, Python | Dev tool versions |
| **Package source** | Builds from source | Pre-built binaries | Pre-built binaries |
| **Installation speed** | Slow (compiles) | Fast | Fast |
| **Compiler toolchains** | Excellent | Good | None |
| **Multiple versions** | Yes (views) | Yes (envs) | Yes |
| **Monorepo support** | `include_concrete` | ❌ None | `experimental_monorepo_root` |
| **Config file** | `spack.yaml` | `environment.yml` | `mise.toml` |
| **Lock file** | `spack.lock` | `conda-lock.yml` | `mise.lock` |
| **Reproducibility** | Excellent | Good | Good |
| **Customization** | Full control | Limited | Limited |

### 10.4 Can Mamba Replace Spack?

**Partially, but not completely.**

**Mamba CAN replace Spack for:**
- Python environments with native dependencies (numpy, scipy, etc.)
- Standard C++ toolchains (GCC, LLVM, CMake)
- Data science workflows
- Projects that don't need custom compiler flags or patches

**Mamba CANNOT replace Spack for:**
- HPC environments requiring specific compiler optimizations
- Custom package patches or build configurations
- Projects requiring multiple compiler toolchains simultaneously
- Environments needing packages not in conda-forge
- **Monorepo aggregation** (no native support for combining environments)

### 10.5 Can Mamba Replace mise?

**Partially, but not completely.**

**Mamba CAN replace mise for:**
- Python version management
- Node.js version management
- Ruby version management

**Mamba CANNOT replace mise for:**
- Flutter SDK management (not in conda-forge)
- Fast, lightweight tool version switching
- **Monorepo support** (no `experimental_monorepo_root` equivalent)
- Shell integration for automatic environment activation

### 10.6 Recommendation for Monorepo Builder

Based on the research, the recommended approach is:

| Use Case | Recommended Tool | Rationale |
|----------|-----------------|-----------|
| C++ toolchains (GCC, LLVM, CMake) | **Spack** | Best control, HPC-grade, monorepo support |
| Python environments | **Spack** or **mamba** | Both work; Spack for consistency with C++ |
| Node.js/pnpm | **mise** | Fast, simple, monorepo support |
| Flutter/Java | **mise** | Only option with Flutter support |
| Data science (numpy, pandas) | **mamba** | Fastest for pre-built binaries |

**Hybrid Strategy:**
```yaml
# For a monorepo with mixed projects:
# - Use Spack for C++ and Python toolchains
# - Use mise for Node.js, Flutter, and dev tools
# - Use mamba only if specific data science packages are needed
```

### 10.7 Mamba Integration (If Needed)

If mamba support is added to the monorepo builder, use the aggregated approach (not hierarchical) since mamba lacks native monorepo support:

```yaml
# Root environment.yml (aggregated from subprojects)
name: monorepo-env
channels:
  - conda-forge
dependencies:
  # From: lib-core
  - python=3.12
  - numpy
  # From: lib-data
  - pandas
  - scipy
```

---

## 11. Implementation Milestones

This section outlines the phased implementation plan with concrete milestones.

### Phase 1: Foundation (Weeks 1-2)

#### Milestone 1.1: Environment Detection Module

- [ ] Create `monorepo_builder/environment/` module structure
- [ ] Implement `EnvironmentTool` enum and `EnvironmentRequirements` dataclass
- [ ] Implement `EnvironmentDetector` class with parsers for:
  - [ ] `spack.yaml` parsing
  - [ ] `mise.toml` parsing
  - [ ] `environment.yml` parsing
- [ ] Add unit tests for all parsers
- [ ] **Deliverable:** Detection module that can identify environment tools from any subproject

#### Milestone 1.2: Template Metadata Extension

- [ ] Extend `template-meta.toml` schema with `[environment]` section
- [ ] Update `TemplateDiscovery` to read environment metadata
- [ ] Add environment metadata to existing templates:
  - [ ] `simple-python-1` (Spack: Python)
  - [ ] `simple-cpp23` (Spack: GCC, LLVM, CMake)
  - [ ] `slidev-presentation` (mise: Node.js, pnpm)
  - [ ] Other templates as needed
- [ ] **Deliverable:** All templates declare their environment requirements

### Phase 2: Aggregation - SKIPPED

**Decision (January 2025):** This phase is intentionally skipped.

**Rationale:**

Both mise and Spack have native monorepo support that makes custom aggregation unnecessary:

1. **mise**: Uses `experimental_monorepo_root = true` which allows subprojects to maintain
   their own `mise.toml` files. Tools are inherited from parent configs with overrides.
   All descendant config files are implicitly trusted when the root is trusted.

2. **Spack**: Uses `include_concrete` to reference subproject `spack.yaml` files.
   The root environment gathers information from existing environment's `spack.lock` files.

3. **Conflict resolution is delegated to the developer**: Different subprojects can use
   different versions of software. Whether that's an error depends on the use case.
   The monorepo will happily use conflicting versions as long as they are in different
   subprojects with their own environment configurations.

**Approach:** Use hierarchical mode where:
- Subprojects maintain their own complete config files (`spack.yaml`, `mise.toml`)
- Root config files reference subproject configs (if needed)
- Native tool support handles inheritance and merging
- No custom aggregation or version conflict resolution is implemented

**Benefits:**
- Simpler implementation
- Subprojects are more self-contained
- Native tool support handles edge cases
- Developer has full control over environment configuration per subproject

### Phase 3: Integration (Weeks 5-6)

#### Milestone 3.1: Monorepo Metadata Extension

- [ ] Extend `ProjectMetadata` model with `EnvironmentToolInfo`
- [ ] Update `.monorepo.yaml` schema to track environment contributions
- [ ] Implement serialization/deserialization of environment tracking
- [ ] **Deliverable:** Environment contributions are persisted in monorepo metadata

#### Milestone 3.2: Add-Project Integration

- [ ] Integrate environment detection into `add-project` workflow
- [ ] Implement lazy initialization of root config files
- [ ] Update root config files when subproject is added
- [ ] Update `.monorepo.yaml` with environment tracking
- [ ] Add integration tests for add-project with environment tools
- [ ] **Deliverable:** Adding a subproject automatically updates environment configs

#### Milestone 3.3: Monorepo Environment Inference

- [ ] Implement `MonorepoEnvironmentInference` class
- [ ] Detect existing environment tools from root config files
- [ ] Support operating on existing monorepos without tracking
- [ ] **Deliverable:** Builder can work with existing monorepos

### Phase 4: Removal and Cleanup (Weeks 7-8)

#### Milestone 4.1: Environment Remover

- [ ] Implement `EnvironmentRemover` class
- [ ] Implement orphan detection (specs/tools no longer needed)
- [ ] Implement spec/tool removal from root configs
- [ ] Implement empty config file deletion
- [ ] Add unit tests for removal logic
- [ ] **Deliverable:** Removing a subproject cleans up orphaned environment entries

#### Milestone 4.2: Remove-Project Action

- [ ] Implement `remove-project` CLI action
- [ ] Integrate environment removal into workflow
- [ ] Update `.monorepo.yaml` to remove project entry
- [ ] Add integration tests for remove-project
- [ ] **Deliverable:** Complete remove-project workflow with environment cleanup

### Phase 5: Justfile and Documentation (Weeks 9-10)

#### Milestone 5.1: Justfile Integration

- [x] Add environment setup recipes to root justfile template
- [x] Implement `setup-env` recipe that handles Spack and mise
- [x] Add conditional recipes based on which tools are present
- [x] **Deliverable:** `just setup-env` works for any monorepo configuration

#### Milestone 5.2: Documentation and Testing

- [x] Write user documentation for environment management
- [x] Add end-to-end tests with real templates:
  - [x] Python + C++ monorepo (Spack only)
  - [x] Node.js + Python monorepo (mise + Spack)
  - [x] Full-stack monorepo (mise + Spack + mamba)
- [x] Update existing documentation
- [x] **Deliverable:** Complete documentation and test coverage

### Milestone Summary

| Phase | Milestone | Duration | Dependencies | Status |
|-------|-----------|----------|--------------|--------|
| 1 | Foundation | 2 weeks | None | ✅ Complete |
| 2 | Aggregation | SKIPPED | Phase 1 | ⏭️ Skipped (use native tool support) |
| 3 | Integration | 2 weeks | Phase 1 | Pending |
| 4 | Removal | 2 weeks | Phase 3 | Pending |
| 5 | Justfile & Docs | 2 weeks | Phase 4 | ✅ Complete |
| **Total** | | **8 weeks** | | |

### Success Criteria

1. **Detection**: Builder correctly identifies environment tools from any template
2. **Hierarchical Config**: Subprojects maintain their own config files (`spack.yaml`, `mise.toml`)
3. **Tracking**: `.monorepo.yaml` accurately tracks which environment tools each subproject uses
4. **Native Tool Support**: Leverage mise's `experimental_monorepo_root` and Spack's `include_concrete`
5. **Developer Control**: Conflict resolution is delegated to the developer, not automated
6. **Backward Compatibility**: Existing monorepos continue to work
7. **Test Coverage**: >90% coverage for environment module

---

## Summary

This plan addresses the key requirements using a **hierarchical approach** that leverages native tool support:

1. **Detection**: Multi-layered approach using template metadata, file detection, and content analysis
2. **Inference**: Examine root-level config files to determine current tool state
3. **Hierarchical Configuration**: Subprojects maintain their own config files; native tools handle inheritance
4. **Developer Control**: Version conflicts are delegated to the developer, not automated

**Key decision (January 2025):** Phase 2 (Aggregation) is intentionally skipped because:
- Both mise and Spack have native monorepo support
- Subprojects can use different versions of software without conflict
- Conflict resolution depends on the use case and should be a developer decision

**Native tool features leveraged:**
- **mise**: `experimental_monorepo_root = true` enables hierarchical config inheritance
- **Spack**: `include_concrete` allows referencing subproject environments

The implementation follows the existing monorepo-builder architecture and maintains backward compatibility with existing templates and monorepos.

**Mamba assessment:** Mamba/conda can partially replace Spack for standard C++ toolchains and Python environments, but lacks native monorepo support and cannot replace mise for Flutter/dev tools. The recommended approach is to use Spack + mise as the primary tools, with mamba as an optional addition for data science workflows.
