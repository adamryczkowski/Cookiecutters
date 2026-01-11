# Version Selector Extension Plan

This document outlines the plan to extend the version selector tool to support additional version providers beyond Spack and system PATH.

## Current State

The version selector currently supports:
1. **System PATH** - Discovers tools available in the system PATH
2. **Spack Installed** - Discovers packages installed via Spack
3. **Spack Buildcache** - Discovers packages available in Spack buildcache
4. **Spack Repository** - Discovers packages available in Spack repository (can be installed)

### Known Issues

1. **Duplicate versions from same provider**: The selector shows multiple entries for the same version from the same provider (e.g., multiple `3.14.2 (spack_installed)` entries). This needs to be fixed by deduplicating versions based on version string + source combination.

## Core Interface: VersionSourceBase

All version sources implement the `VersionSourceBase` abstract base class. This is the starting point for implementing new providers. Using pyright (or mypy) with this interface ensures that all derived classes properly implement the required methods.

### Interface Definition

**Location**: [`version-discovery/spack_version_discovery/sources/base.py`](../version-discovery/spack_version_discovery/sources/base.py)

```python
from abc import ABC, abstractmethod
from spack_version_discovery.models import ToolRequirement, VersionInfo, VersionSource


class VersionSourceBase(ABC):
    """Abstract base class for version sources."""

    @property
    @abstractmethod
    def source_type(self) -> VersionSource:
        """Return the source type identifier.

        Must return a unique VersionSource enum value that identifies
        this source in the UI and for deduplication purposes.
        """
        ...

    @property
    @abstractmethod
    def is_binary_available(self) -> bool:
        """Return whether this source provides pre-built binaries.

        Used by selection strategies to distinguish between:
        - Binary sources (fast to install): System PATH, mise, pyenv, mamba,
          Spack installed, Spack buildcache
        - Source-build sources (slow): Spack repository

        Returns:
            True if versions from this source are pre-built binaries,
            False if they require compilation from source.
        """
        ...

    @abstractmethod
    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        """Discover available versions for a tool requirement.

        Args:
            requirement: The tool requirement to discover versions for.
                         Contains name, version_constraint, and preferences.

        Returns:
            List of discovered VersionInfo objects. Each must have:
            - version: The version string (e.g., "3.12.3")
            - source: The VersionSource enum value (from source_type)
            - path: Optional path to the executable if known
            - is_installed: True if already installed, False if installable
        """
        ...

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if this source is available on the system.

        Returns:
            True if the source can be used (e.g., mise is installed),
            False otherwise. Sources returning False are skipped during
            version discovery.
        """
        ...

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(source_type={self.source_type})"
```

### Related Types

**Location**: [`version-discovery/spack_version_discovery/models.py`](../version-discovery/spack_version_discovery/models.py)

```python
class VersionSource(str, Enum):
    """Source of a discovered version."""
    SYSTEM_PATH = "system_path"
    SPACK_INSTALLED = "spack_installed"
    SPACK_BUILDCACHE = "spack_buildcache"
    SPACK_REPOSITORY = "spack_repository"
    # New values to add:
    MISE = "mise"
    MAMBA = "mamba"
    PYENV = "pyenv"


class VersionInfo(BaseModel):
    """Information about a discovered version."""
    version: str                    # Version string (e.g., "3.10.5")
    source: VersionSource           # Source of this version
    path: Path | None = None        # Path to the tool if available
    is_installed: bool = False      # Whether already installed
    priority: int = 0               # Priority for selection


class ToolRequirement(BaseModel):
    """Requirement specification for a tool."""
    name: str                       # Tool name (e.g., "python", "cmake")
    version_constraint: str = ""    # Version constraint (e.g., ">=3.10")
    required: bool = True           # Whether this tool is required
```

### Type Checking with pyright

When implementing a new source, pyright will enforce the interface contract:

```python
# Example: pyright catches missing abstract method
class IncompleteSource(VersionSourceBase):
    @property
    def source_type(self) -> VersionSource:
        return VersionSource.MISE

    # pyright error: Cannot instantiate abstract class "IncompleteSource"
    # with abstract methods "discover", "is_available", "priority"
```

This ensures all new sources are complete before they can be used.

### Existing Implementations

The following sources already implement `VersionSourceBase`:

| Source Class | File | source_type | is_binary_available |
|-------------|------|-------------|---------------------|
| `SystemPathSource` | `system_path.py` | `SYSTEM_PATH` | `True` |
| `SpackInstalledSource` | `spack_installed.py` | `SPACK_INSTALLED` | `True` |
| `SpackBuildcacheSource` | `spack_buildcache.py` | `SPACK_BUILDCACHE` | `True` |
| `SpackRepositorySource` | `spack_repository.py` | `SPACK_REPOSITORY` | `False` |

## Proposed Extensions

### New Version Providers

#### 1. mise-en-place (mise)

**Description**: mise is a polyglot tool version manager that can manage Python, Node.js, Ruby, and many other tools.

**Version Discovery Commands**:
- `mise ls --json` - List installed versions with JSON output
- `mise ls-remote <tool>` - List available versions for installation

**JSON Output Format** (from `mise ls --json`):
```json
{
  "node": [
    {
      "version": "20.0.0",
      "install_path": "/Users/jdx/.mise/installs/node/20.0.0",
      "source": {
        "type": "mise.toml",
        "path": "/Users/jdx/mise.toml"
      }
    }
  ],
  "python": [ ... ]
}
```

**Detection**: Check if `mise` command is available in PATH or at `~/.local/bin/mise`.

**Installation** (if absent):
- **Ubuntu/Debian (apt)**:
  ```bash
  sudo apt update -y && sudo apt install -y curl
  sudo install -dm 755 /etc/apt/keyrings
  curl -fSs https://mise.jdx.dev/gpg-key.pub | sudo tee /etc/apt/keyrings/mise-archive-keyring.pub
  echo "deb [signed-by=/etc/apt/keyrings/mise-archive-keyring.pub arch=amd64] https://mise.jdx.dev/deb stable main" | sudo tee /etc/apt/sources.list.d/mise.list
  sudo apt update -y
  sudo apt install -y mise
  ```
- **Quick install (any Linux)**:
  ```bash
  curl https://mise.run | sh
  ```
- **Shell-specific with activation**:
  ```bash
  curl https://mise.run/bash | sh  # For bash
  curl https://mise.run/zsh | sh   # For zsh
  ```

**Sources**:
- https://mise.jdx.dev/getting-started.html
- https://mise.jdx.dev/installing-mise.html
- https://mise.jdx.dev/cli/ls.html
- https://mise.jdx.dev/cli/ls-remote.html

#### 2. mamba/conda (via Miniforge)

**Description**: mamba is a fast, drop-in replacement for conda. It manages Python environments and packages.

**Version Discovery Commands**:
- `mamba list` - List installed packages in current environment
- `mamba list -n <env>` - List packages in a specific environment
- `mamba search <package>` - Search for available package versions
- `conda env list` - List all conda/mamba environments

**Detection**: Check if `mamba` or `conda` command is available in PATH, or check common locations:
- `~/miniforge3/bin/mamba`
- `~/mambaforge/bin/mamba`
- `~/miniconda3/bin/conda`
- `~/anaconda3/bin/conda`

**Installation** (if absent):
- **Miniforge (recommended)**:
  ```bash
  # Download installer
  wget https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh
  # Run installer
  bash Miniforge3-Linux-x86_64.sh -b -p ~/miniforge3
  # Initialize
  ~/miniforge3/bin/conda init
  ```

**Environment Location**: `~/miniforge3/envs/<env_name>/bin/python`

**Sources**:
- https://mamba.readthedocs.io/en/latest/installation/mamba-installation.html
- https://github.com/conda-forge/miniforge
- https://mamba.readthedocs.io/en/latest/user_guide/mamba.html

#### 3. pyenv

**Description**: pyenv is a Python version manager that lets you easily switch between multiple versions of Python.

**Version Discovery Commands**:
- `pyenv versions` - List installed Python versions
- `pyenv install -l` or `pyenv install --list` - List all available versions
- `pyenv which python` - Show path to current Python
- `pyenv prefix <version>` - Show installation prefix for a version

**Detection**: Check if `pyenv` command is available in PATH, or check:
- `$PYENV_ROOT/bin/pyenv` (where `PYENV_ROOT` defaults to `~/.pyenv`)
- `~/.pyenv/bin/pyenv`

**Installation** (if absent):
- **Automatic installer**:
  ```bash
  curl -fsSL https://pyenv.run | bash
  ```
- **Shell configuration** (add to `~/.bashrc`):
  ```bash
  export PYENV_ROOT="$HOME/.pyenv"
  [[ -d $PYENV_ROOT/bin ]] && export PATH="$PYENV_ROOT/bin:$PATH"
  eval "$(pyenv init - bash)"
  ```

**Version Location**: `~/.pyenv/versions/<version>/bin/python`

**Sources**:
- https://github.com/pyenv/pyenv#usage
- https://realpython.com/intro-to-pyenv/
- https://github.com/pyenv/pyenv-installer

## Implementation Plan

### Phase 1: Fix Duplicate Versions Bug

**Location**: `version-discovery/spack_version_discovery/service.py`

**Problem**: The `discover_versions()` method collects versions from all sources but doesn't deduplicate them properly. The `VersionInfo.__eq__` and `__hash__` methods compare by `(version, source)`, but multiple entries with the same version and source can still appear.

**Solution**:
1. After collecting all versions from sources, deduplicate by `(version, source)` tuple
2. When duplicates exist, prefer the one with a valid path
3. Update the selector to handle this in `VersionSelector.select()`

```python
# In service.py, after collecting all_versions:
seen = {}
for v in all_versions:
    key = (v.version, v.source)
    if key not in seen or (v.path and not seen[key].path):
        seen[key] = v
all_versions = list(seen.values())
```

### Phase 2: Add New Version Source Classes

Create new source classes following the existing pattern in `version-discovery/spack_version_discovery/sources/`:

#### 2.1 MiseSource (`mise.py`)

```python
class MiseSource(VersionSourceBase):
    """Discover versions from mise-en-place."""

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.MISE

    @property
    def is_binary_available(self) -> bool:
        return True  # mise downloads pre-built binaries

    async def is_available(self) -> bool:
        # Check if mise is installed
        return shutil.which("mise") is not None

    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        # Run: mise ls --json
        # Parse JSON output
        # Return VersionInfo list
```

#### 2.2 MambaSource (`mamba.py`)

```python
class MambaSource(VersionSourceBase):
    """Discover versions from mamba/conda environments."""

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.MAMBA

    @property
    def is_binary_available(self) -> bool:
        return True  # mamba/conda uses pre-built packages

    async def is_available(self) -> bool:
        # Check if mamba or conda is installed
        return shutil.which("mamba") is not None or shutil.which("conda") is not None

    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        # Run: mamba list or conda list
        # Parse output
        # Return VersionInfo list
```

#### 2.3 PyenvSource (`pyenv.py`)

```python
class PyenvSource(VersionSourceBase):
    """Discover Python versions from pyenv."""

    @property
    def source_type(self) -> VersionSource:
        return VersionSource.PYENV

    @property
    def is_binary_available(self) -> bool:
        return True  # pyenv downloads pre-built Python binaries

    async def is_available(self) -> bool:
        # Check if pyenv is installed
        pyenv_root = os.environ.get("PYENV_ROOT", os.path.expanduser("~/.pyenv"))
        return os.path.exists(os.path.join(pyenv_root, "bin", "pyenv"))

    async def discover(self, requirement: ToolRequirement) -> list[VersionInfo]:
        # Only for Python
        if requirement.name not in ("python", "python3"):
            return []
        # Run: pyenv versions
        # Parse output
        # Return VersionInfo list
```

### Phase 3: Update VersionSource Enum

**Location**: `version-discovery/spack_version_discovery/models.py`

```python
class VersionSource(str, Enum):
    """Source of a discovered version."""

    SYSTEM_PATH = "system_path"
    SPACK_INSTALLED = "spack_installed"
    SPACK_BUILDCACHE = "spack_buildcache"
    SPACK_REPOSITORY = "spack_repository"
    MISE = "mise"
    MAMBA = "mamba"
    PYENV = "pyenv"
```

### Phase 4: Update Service to Include New Sources

**Location**: `version-discovery/spack_version_discovery/service.py`

```python
def _default_sources(self) -> list[VersionSourceBase]:
    """Create the default list of version sources."""
    return [
        SystemPathSource(),
        MiseSource(),        # New
        PyenvSource(),       # New
        MambaSource(),       # New
        SpackInstalledSource(),
        SpackBuildcacheSource(),
        SpackRepositorySource(),
    ]
```

### Phase 5: Implement Dual Selection Strategies

**Location**: `version-discovery/spack_version_discovery/selector.py`

Implement two distinct selection strategies optimized for different use cases:

#### 5.1 User Selection Strategy (Fast Delivery)

Optimized for interactive use where the user wants the fastest path to a working tool:

1. **System PATH first** - Already installed and immediately available (expected default)
2. **Already installed versions** - From any provider (Spack, mise, mamba, pyenv), sorted by version descending
3. **Binary downloads available** - Versions that can be downloaded as pre-built binaries, sorted by version descending
4. **Source builds** - Versions requiring compilation, sorted by version descending

```python
def select_for_user(versions: list[VersionInfo]) -> list[VersionInfo]:
    """Sort versions for user selection (optimized for fast delivery)."""
    system_versions = [v for v in versions if v.source == VersionSource.SYSTEM_PATH]
    installed = [v for v in versions if v.is_installed and v.source != VersionSource.SYSTEM_PATH]
    binary_available = [v for v in versions if not v.is_installed and v.is_binary_available]
    source_builds = [v for v in versions if not v.is_installed and not v.is_binary_available]

    # Sort each group by version descending
    for group in [system_versions, installed, binary_available, source_builds]:
        group.sort(key=lambda v: version.parse(v.version), reverse=True)

    return system_versions + installed + binary_available + source_builds
```

#### 5.2 Test Selection Strategy (Repeatability & Stability)

Optimized for CI/CD and automated testing where reproducibility matters:

1. **Ignore system versions** - System versions vary between machines
2. **Highest compatible installed version** - From Spack, mise, mamba, pyenv (any provider)
3. **Highest binary download** - If no installed version matches constraints
4. **Highest source build** - Last resort

```python
def select_for_test(versions: list[VersionInfo]) -> VersionInfo | None:
    """Select version for testing (optimized for repeatability)."""
    # Exclude system PATH versions for reproducibility
    non_system = [v for v in versions if v.source != VersionSource.SYSTEM_PATH]

    # Try installed versions first (highest version)
    installed = [v for v in non_system if v.is_installed]
    if installed:
        return max(installed, key=lambda v: version.parse(v.version))

    # Try binary downloads (highest version)
    binary_available = [v for v in non_system if v.is_binary_available]
    if binary_available:
        return max(binary_available, key=lambda v: version.parse(v.version))

    # Fall back to source builds (highest version)
    source_builds = [v for v in non_system if not v.is_binary_available]
    if source_builds:
        return max(source_builds, key=lambda v: version.parse(v.version))

    return None
```

### Phase 6: Add Installation Guidance

When a provider is not available but the user wants to use it, provide installation instructions:

```python
class ProviderInstaller:
    """Provides installation instructions for version providers."""

    @staticmethod
    def get_install_instructions(provider: str) -> str:
        instructions = {
            "mise": "curl https://mise.run | sh",
            "mamba": "wget https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh && bash Miniforge3-Linux-x86_64.sh",
            "pyenv": "curl -fsSL https://pyenv.run | bash",
        }
        return instructions.get(provider, "")
```

## Testing Strategy

1. **Unit Tests**: Test each new source class in isolation with mocked subprocess calls
2. **Integration Tests**: Test with actual tool installations (in CI with appropriate setup)
3. **Deduplication Tests**: Verify that duplicate versions are properly removed

## Version Selection Strategies

The selector supports two distinct strategies, each optimized for different use cases:

### User Selection Strategy (Interactive Use)

**Goal**: Fast delivery - minimize time to get a working tool.

**Priority order**:

1. **System PATH versions** (immediate availability)
   - Already installed on the system
   - No download or installation required
   - Expected default behavior for most users

2. **Already installed versions** (any provider, sorted by version ↓)
   - Spack installed
   - mise installed
   - mamba/conda environments
   - pyenv versions
   - No download required, just activation/linking

3. **Binary downloads available** (sorted by version ↓)
   - Spack buildcache
   - mise remote versions
   - mamba/conda packages
   - pyenv remote versions
   - Fast download, no compilation

4. **Source builds** (sorted by version ↓)
   - Spack repository (requires compilation)
   - Slowest option, used only when no binary available

### Test Selection Strategy (CI/CD & Automation)

**Goal**: Repeatability and stability - same version across different machines.

**Priority order**:

1. **Ignore system PATH versions**
   - System versions vary between machines
   - Not reproducible across environments

2. **Highest compatible installed version** (any provider)
   - Prefer already-installed for speed
   - Select highest version matching constraints
   - Provider-agnostic (Spack, mise, mamba, pyenv all equal)

3. **Highest binary download available**
   - If no installed version matches
   - Fast to install, reproducible

4. **Highest source build available**
   - Last resort
   - Reproducible but slow

### Strategy Selection

```python
class SelectionMode(Enum):
    USER = "user"      # Interactive use, fast delivery
    TEST = "test"      # CI/CD, repeatability

def auto_select(
    versions: list[VersionInfo],
    mode: SelectionMode = SelectionMode.USER
) -> VersionInfo | None:
    """Select the best version based on the selection mode."""
    if mode == SelectionMode.USER:
        sorted_versions = select_for_user(versions)
        return sorted_versions[0] if sorted_versions else None
    else:
        return select_for_test(versions)
```

## Files to Modify

1. `version-discovery/spack_version_discovery/models.py` - Add new VersionSource enum values
2. `version-discovery/spack_version_discovery/service.py` - Add deduplication, include new sources
3. `version-discovery/spack_version_discovery/selector.py` - Update priority logic
4. `version-discovery/spack_version_discovery/sources/__init__.py` - Export new sources
5. New files:
   - `version-discovery/spack_version_discovery/sources/mise.py`
   - `version-discovery/spack_version_discovery/sources/mamba.py`
   - `version-discovery/spack_version_discovery/sources/pyenv.py`

## Estimated Effort

- Phase 1 (Deduplication fix): 1-2 hours
- Phase 2 (New source classes): 4-6 hours
- Phase 3-4 (Integration): 1-2 hours
- Phase 5 (Selector updates): 2-3 hours
- Phase 6 (Installation guidance): 1-2 hours
- Testing: 3-4 hours
- **Total**: 12-19 hours

## References

### mise-en-place
- Official documentation: https://mise.jdx.dev/
- Installation guide: https://mise.jdx.dev/installing-mise.html
- CLI reference (ls): https://mise.jdx.dev/cli/ls.html
- CLI reference (ls-remote): https://mise.jdx.dev/cli/ls-remote.html

### mamba/Miniforge
- Mamba documentation: https://mamba.readthedocs.io/en/latest/
- Mamba installation: https://mamba.readthedocs.io/en/latest/installation/mamba-installation.html
- Miniforge GitHub: https://github.com/conda-forge/miniforge

### pyenv
- pyenv GitHub: https://github.com/pyenv/pyenv
- pyenv-installer: https://github.com/pyenv/pyenv-installer
- Real Python tutorial: https://realpython.com/intro-to-pyenv/
