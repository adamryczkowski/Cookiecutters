# Version Discovery Subproject — Requirements

Status: DRAFT  (v2 — adds Dependency Registry, Docker PM, Script Generation) Date:   2026-04-07 Parent: REQUIREMENTS-v1.md (Project Template Framework)

This document specifies the version-discovery engine — a library and CLI responsible for detecting installed package managers, querying their catalogs, enforcing the single-PM constraint, and exposing a public API that frontends (TUI, headless CLI, programmatic callers) consume.

The engine has NO user interface of its own. The TUI is a separate subproject that imports the engine as a dependency (see REQUIREMENTS-v1.md §7 for the TUI specification).

## 1. Scope

Version-discovery is a library with a thin CLI wrapper, distributed as a single binary or installable package. It:

- Reads a template metadata file (TOML) describing dependencies.
- Reads a template variables file (JSON) to learn which variables to inject.
- Detects which PMs are installed on the host.
- Queries each installed PM for available versions of each dependency.
- Maintains a SessionState that tracks user choices, enforces single-PM pinning, and recomputes viability after every mutation.
- Emits the final selection as shell key=value pairs or JSON.
- Generates shell scripts that install PMs, install dependencies in the chosen PM, and activate the PM environment (see §20).

The engine is structured as two subpackages with a clear separation of concerns:

1. **Dependency Registry** (§5) — a self-contained database of every supported dependency: canonical names, PM name mappings, version probe commands, parse patterns, version normalizers, and compatibility grain.  The registry knows nothing about PM backends, sessions, or selection algorithms.  It is usable standalone (e.g. by the Docker prober, by shell-script generators, by test harnesses).

2. **Engine** (§7–§9) — the stateful orchestrator that uses the registry and the PM backends to discover versions, compute viability, enforce pinning, and emit output.

## 2. Supported Package Managers

Each PM is represented by a backend that implements a common interface.

| PM | Pinnable | Installed-detection |
| -------- | :--------: | --------------------------- |
| System | No | Always available |
| Spack | Yes | ~/.local/share/spack |
| Mamba | Yes | micromamba/mamba/conda |
| Brew | No | brew command |
| Nix | Yes | nix command |
| Docker | Yes | docker/podman command |

"System" means tools found on $PATH provided by the OS. It is passive — the tool never runs sudo.

"Docker" is fundamentally different from other PMs: instead of installing individual packages, it provides a complete environment image.  See §19 for the full Docker PM specification.  Summary:

- Template developers supply one or more Dockerfiles (one per target distro), each defining a self-contained environment.
- An external probe tool instantiates each Dockerfile, runs the version-detection commands from the Dependency Registry (§5), and writes a probe manifest (JSON) that the Docker backend consumes.
- By default Docker is an all-or-nothing PM: if a Docker profile is missing any deps, it is not viable.
- Augmented mode: when a profile is missing some deps, a second Dockerfile layer can be stacked on top to install a nested PM (e.g. Spack) that fills the gaps.  Inside the container, version-discovery runs again in nested mode, treating the base-image packages as "system" and selecting a PM for the rest.

## 3. Data Model

### 3.1 Dependency (from template metadata)

```text
name:               str       # canonical tool name, e.g. "python", "cmake"
version_constraint: str       # semver-ish constraint, e.g. ">=3.12,<3.14"
required:           bool      # if false, may be skipped entirely
variants:           dict      # PM-specific build options ("spack" -> Spack variants)
```

### 3.2 VersionInfo (discovered from a PM)

```text
version:      str             # version string, e.g. "3.12.5"
source:       SourceID        # which PM provided this
is_installed: bool            # already present locally (no download/build)
path:         Path | None     # filesystem path to the tool binary/prefix
priority:     int             # sorting weight (higher = preferred)
```

### 3.3 DependencySelection (a choice for one dependency)

```text
dependency:         Dependency
mode:               "auto" | "system" | PM-name
selected_version:   VersionInfo | None
fallback_behavior:  "install" | "error"   # only when mode="system"
```

### 3.4 SessionState (the aggregate of all choices)

```text
pinned_pm:          PM-name | None
selections:         dict[dep-name → DependencySelection]
feature_values:     dict[feature-name → value]
viable_pms:         list[PM-name]          # recomputed after every change
conflicts:          list[dep-name]         # deps unsatisfiable by pinned PM
```

## 4. Backend Interface

Every PM backend must implement:

```text
class PMBackend(ABC):

```
name: str                     # e.g. "spack", "brew", "system"
is_version_pinnable: bool     # False for System and Brew

def detect() → bool
    """Return True if this PM is installed on the host."""

def query(dep: str, constraint: str) → list[VersionInfo]
    """Return all versions of `dep` satisfying `constraint`.
    For installed PMs only — never called if detect() is False."""

def is_locally_available(dep: str, version: str) → bool
    """Return True if this specific version is cached/built locally."""

def install_path(dep: str, version: str) → Path | None
    """Return the filesystem prefix for an installed version,
    or None if not installed."""

def package_name(dep: str) → str | None
    """Return PM-specific package name for canonical dep name,
    or None if this PM cannot provide the dep at all."""

def install(dep: str, version: str) → Path
    """Install the dep at the requested version. Return prefix path.
    May raise if install fails."""
```
```

### 4.1 Source pairs

Each PM logically has two tiers:
- Installed tier — versions already present locally (fast, no network).
- Remote tier — versions available for download/build (requires network).

The backend interface covers both tiers via the query() method (which returns all available versions) and is_locally_available() (which distinguishes which are already present).

## 5. Dependency Registry

The Dependency Registry is the single source of truth for every dependency that version-discovery supports.  It replaces the scattered name-mapping dicts, version-command tables, and compatibility-grain constants that currently live inside individual backends.

The registry is a self-contained subpackage inside version-discovery. It knows nothing about PM backends, sessions, or selection algorithms. It is importable and usable standalone — by backends, by the Docker prober (§19), by shell-script generators (§20), and by test harnesses.

### 5.1 Dependency Descriptor

Each entry in the registry is a DependencyDescriptor:

```
canonical_name:       str
    The human-facing identifier e.g. "python", "gcc", "cmake".

kind:                 "executable" | "library"
    Executables are probed via CLI invocation.
    Libraries are probed via pkg-config, ldconfig, or config scripts.

pm_names:             dict[PM-name → PM-specific-package-name | None]
    How each PM refers to this dependency.  None means the PM cannot
    provide this dep at all.

    Example for "python":
        {
            "spack":  "python",
            "brew":   "python@3",
            "mamba":  "python",
            "nix":    "python3",
            "mise":   "python",
            "pyenv":  "python",
            "vcpkg":  None,          # vcpkg does not carry Python
        }

executable_names:     list[str]
    Possible binary names on $PATH, ordered by preference.
    Example for "python": ["python3", "python"]
    Example for "gcc":    ["gcc"]
    Example for "llvm":   ["llvm-config", "clang"]

versioned_suffixes:   dict[str, str] | None
    For tools that have versioned variants on $PATH.
    Maps a base executable name to a regex matching the suffix.
    Example for "gcc":     {"gcc": r"-\d+"}       → gcc-14
    Example for "python":  {"python3": r"\.\d+"}  → python3.12
    None means no versioned variants exist.

version_probe:        VersionProbe
    How to read the version of this dependency once it is installed.
    See §5.2.

version_normalizer:   callable | None
    An optional function (version_str, pm_name) → canonical_version_str.
    Used when a PM reports versions in a non-standard format.
    Example: protobuf 3.29.3 → 29.3 (Google's scheme change at v21).
    Example: OpenJDK "temurin-21.0.9+10.0.LTS" → "21.0.9_10".
    None means version strings are already canonical.

compatibility_grain:  "major" | "major.minor"
    Defines when two versions are considered compatible.
    "major":       15.x ≈ 15.y  (gcc, llvm, node, openjdk, protoc)
    "major.minor": 3.12.x ≈ 3.12.y  (python, cmake, ruby, go, rust)

aliases:              list[str]
    Alternative canonical names that resolve to this descriptor.
    Example for "python": ["python3"]
    Example for "rust":   ["rustc", "cargo"]
    Example for "java":   ["openjdk", "jdk"]

capability_checks:    list[CapabilityCheck] | None
    Additional checks beyond version detection.
    Example for "ruby": check that ruby.h development headers exist.
    None means version detection is sufficient.
```

### 5.2 VersionProbe

Describes how to extract a version string from an installed dependency.

For executables:

```
probe_args:    list[str]
    Arguments to pass to the executable.
    Example for "python":  ["--version"]
    Example for "go":      ["version"]
    Example for "java":    ["-version"]

probe_pattern: str
    Regex with one capture group that extracts the version string
    from the combined stdout+stderr output.
    Example for "python":  r"Python\s+(\d+\.\d+\.\d+)"
    Example for "gcc":     r"gcc.*\s+(\d+\.\d+\.\d+)"
    Example for "node":    r"v(\d+\.\d+\.\d+)"
    Example for "java":    r"version\s+[\"']?(\d+(?:\.\d+)*(?:_\d+)?)"

probe_stderr:  bool
    If True, version output is expected on stderr (e.g. java -version).
    Default: False (try stdout first, fall back to stderr).
```

For libraries:

```
probe_method:  "pkg-config" | "config-script" | "ldconfig"
    How to detect the library.

pkg_config_name:  str | None
    The pkg-config module name.  Example: "cairo", "libffi",
    "gdk-pixbuf-2.0".

config_script:    str | None
    The name of a *-config script.  Example: "xml2-config".

config_args:      list[str]
    Arguments to the config script.  Example: ["--version"].

probe_pattern:    str
    Regex to extract version from output.

The probe may also detect the library prefix via:
    pkg-config --variable=prefix <module>
or by inspecting the config script's output.

ldconfig-based probing (for libraries that lack pkg-config and config
scripts) uses:
    ldconfig -p | grep <soname>
to detect presence, and extracts the version from the soname suffix
(e.g. libfoo.so.3.2.1 → 3.2.1).  This is a last-resort mechanism;
it gives less version precision and does not provide a prefix.
```

### 5.3 Mapping between probed version and canonical version

The version string extracted by the probe pattern is fed through the dependency's version_normalizer (if any) to produce the canonical version. The normalizer handles PM-specific and tool-specific quirks:

- Protobuf: probed "libprotoc 3.29.3" → normalized "29.3".
- OpenJDK: probed '21.0.3_9' → kept as "21.0.3_9" but underscore is treated as a segment separator for comparison purposes.
- Brew revision suffixes: "3.14.3_1" → stripped to "3.14.3".

### 5.4 Registry API

```
register(descriptor: DependencyDescriptor) → None
    Add or replace an entry.

get(canonical_name: str) → DependencyDescriptor | None
    Look up by canonical name or alias.

get_pm_name(canonical_name: str, pm: str) → str | None
    Shorthand: return the PM-specific package name, or None.

get_probe(canonical_name: str) → VersionProbe | None
    Shorthand: return the probe specification.

iter_all() → Iterator[DependencyDescriptor]
    Iterate all registered descriptors.

get_all() → list[DependencyDescriptor]
    Return all registered descriptors as a list.

to_toml() → str
    Serialize the entire registry to TOML.  Useful for exporting to
    external tools (Docker prober, template authors).

from_toml(path: Path) → None
    Load additional descriptors from a TOML file.  Template authors
    can ship a registry-overlay.toml to declare custom dependencies
    not in the built-in registry.
```

### 5.5 Built-in registry contents

The registry ships with descriptors for at least these dependencies:

Executables:
    python, gcc, g++, clang, clang++, llvm, cmake, ninja, make, git,
    node, ruby, go, rust/rustc/cargo, java/openjdk, protoc, bison, flex,
    pdflatex/texlive, pdf2svg, graphviz/dot, plantuml

Libraries:
    libffi, libxml2, cairo, pango, gdk-pixbuf, fontconfig, libjpeg-turbo

### 5.6 Packaging

The registry is a subpackage within version-discovery (not a separate project).  It shares the same pyproject.toml, CI pipeline, and release cadence.  The separation is at the Python package level:

```
version_discovery/
    registry/           ← the registry subpackage
        __init__.py     ← public API: register, get, get_pm_name, ...
        descriptor.py   ← DependencyDescriptor dataclass
        builtins.py     ← built-in descriptor definitions
        probe.py        ← VersionProbe dataclass + probe runner
        toml_io.py      ← TOML serialization / deserialization
    backends/           ← PM backends (consume the registry)
    engine.py           ← Engine (consumes backends + registry)
    ...
```

Rationale for subpackage rather than separate project: the registry is tightly coupled with version-discovery (same repo, same domain, same release cadence) but has a distinct concern (static metadata vs. runtime orchestration).  A separate pyproject.toml would add distribution overhead without meaningful benefit.

## 6. Version Constraint Language

Constraints use pip/semver-style operators:

```text
>=3.12          greater than or equal
<3.14           less than
>=3.12,<3.14    compound (AND)
==3.12.5        exact match
~=3.12.0        compatible release (same major.minor, patch >= target)
^3.12           caret (same major, any minor/patch >= target)
```

Constraints are evaluated against normalized version tuples.

## 7. Selection Algorithm (Core Logic)

### 7.1 Viability computation

```text
Given: set of dependencies D, set of installed PMs P

For each PM p in P:
    viable_deps[p] = { d ∈ D : p.query(d, d.constraint) is non-empty }

viable_pms = { p ∈ P : viable_deps[p] ∪ system_deps == D }

where system_deps = { d ∈ D : system.query(d, d.constraint) is non-empty }

A PM is viable if it can provide all deps that the system cannot.
```

### 7.2 PM pinning

```text
When the caller pins dep X to PM q:
    pinned_pm = q
    For every dep d ≠ X:
        if d.mode == "auto" and q cannot provide d:
            mark d as conflict
        if d.mode is some other PM r ≠ q:
            mark d as conflict

Conflicts must be resolved by switching those deps to "system" or
un-pinning the PM.
```

### 7.3 Auto-select (headless mode)

```text
1. Exclude system-PATH versions (not reproducible across machines).
2. If a PM is pre-favored by the template metadata, try it first.
3. Among viable PMs, prefer the one that has the most deps already
   installed locally.
4. For each dep, select the highest stable version from the chosen PM.
5. Fall back to remote/downloadable versions, then build-from-source.
6. Fail with clear error if no single PM can satisfy all deps.
```

## 8. Public Engine API

The engine exposes this API for any frontend (TUI, CLI, test harness, programmatic caller) to use. The engine is a stateful object: it holds a SessionState and recomputes viability after every mutation.

### 8.1 Initialization

```text
Engine(template_dir: Path, backends: list[PMBackend] | None = None)
    Load template metadata + variables file.
    Detect installed PMs.
    Initialize SessionState with "detect" preset (system-available deps
    set to "system", rest to "auto").
```

### 8.2 Read-only queries

```text
get_feature_toggles()
    → list of {name, label, default, gates_tools}

get_dependencies(enabled_features: set[str] | None = None)
    → list of Dependency (filtered by enabled features)

get_viable_pms()
    → list of PM-name

get_dep_status(dep: str)
    → {mode, selected_version, available_pms: list[PM-name]}

get_versions_for_dep(dep: str, pm: str | None = None)
    → list of VersionInfo
    If pm is None, returns versions from all installed PMs.
    If pm is given, returns versions from that PM only.
    Results are sorted by priority (installed first, then by version
    descending).

get_system_version(dep: str)
    → VersionInfo | None

get_conflicts()
    → list of dep-names unsatisfied under current pinning

get_session_state()
    → SessionState (read-only snapshot)
```

### 8.3 Mutations (each triggers viability recomputation)

```text
set_feature(name: str, value: str)
    Enable/disable a feature toggle.
    May add or remove dependencies from the active set.

set_dep_mode(dep: str, mode: str)
    Set a dep's mode to "auto", "system", or a PM-name.
    If mode is a PM-name, triggers PM pinning.

set_dep_version(dep: str, version_info: VersionInfo)
    Pin a dep to a specific version from a specific PM.
    Triggers PM pinning if PM differs from current pin.

set_dep_fallback(dep: str, behavior: str)
    Set fallback behavior ("install" or "error") for system-mode deps.

pin_pm(pm_name: str)
    Globally pin a PM. Triggers conflict detection for all deps.

unpin_pm()
    Reset to unpinned state.
    Clear all PM-specific selections (sets all deps to "auto"/"system").

apply_preset(preset: str)
    Apply one of: "detect", "all_system", "all_auto".
    Reset all deps according to the preset.

auto_select()
    Run the headless auto-selection algorithm (§7.3).
    Populate all selections and pin the chosen PM.
    Return the finalized SessionState.
```

### 8.4 Output

```text
format_output(format: str) → str
    Serialize the current SessionState into the requested format.
    Formats: "shell", "json", "full".
    See §9 for format specifications.
```

## 9. Output Formats

### 9.1 Shell format (default)

Space-separated key=value pairs. Consumed by the scaffolding pipeline via command substitution.

```text
_python_version=3.12
_gcc_version=15
_cmake_version=3.28
_pm=spack
_python_source=spack
_gcc_source=spack
_cmake_source=system
_cmake_external_prefix=/usr
_python_external_prefix=/home/user/.local/share/spack/opt/...
```

Keys:

```text
_<dep>_version           selected version string
_<dep>_source            "system" or PM-name
_<dep>_external_prefix   filesystem prefix (for PM-managed deps)
_pm                      the single chosen PM ("system", "spack", etc.)
```

### 9.2 JSON format

Structured output for programmatic consumption.

```json
{
  "pm": "spack",
  "dependencies": {
    "python": {
      "version": "3.12",
      "source": "spack",
      "external_prefix": "/path/to/prefix",
      "is_from_system": false
    },
    "cmake": {
      "version": "3.28",
      "source": "system",
      "external_prefix": null,
      "is_from_system": true
    }
  },
  "features": {
    "enable_docs": "n"
  }
}
```

### 9.3 Full JSON format

Same as JSON but includes the full list of discovered versions per dependency (for debugging/logging).

## 10. Template Metadata Parsing

The engine reads template-meta.toml:

```toml
[template]
name = "..."

[dependencies.python]
version_constraint = ">=3.12,<3.14"
required = true

[dependencies.gcc]
version_constraint = ">=14"
required = true

[features]
order = ["enable_docs"]

[features.enable_docs]
default = "n"
label = "Generate documentation scaffolding"
gates_tools = ["plantuml", "texlive"]
```

And cookiecutter.json (to discover _*_version variables and their defaults).

## 11. Tool-Specific Compatibility Rules

Different tools have different granularity for "compatible version".  This information is stored per-dependency in the registry's compatibility_grain field (see §5.1).  Summary:

| Tool             | Compatibility grain | Example                        |
|------------------|--------------------:|--------------------------------|
| gcc, llvm, clang | major               | 15.x ≈ 15.y                   |
| node, openjdk    | major               | 22.x ≈ 22.y                   |
| python, ruby     | major.minor         | 3.12.x ≈ 3.12.y               |
| cmake, ninja     | major.minor         | 3.28.x ≈ 3.28.y               |
| protoc           | major               | 29.x ≈ 29.y                   |
| (default)        | major.minor         |                                |

These rules are used:
- In auto-select, to find a compatible installed version.
- In version display, to truncate version strings to the significant part.
- When translating a version choice into a PM install command.

All backends obtain these rules from the registry rather than maintaining their own copies.

## 12. Caching

PM queries (especially remote catalogs) can be slow. The engine must cache:

- PM detection results — once per session.
- Version query results — per (dep, PM), invalidated on session restart.
- System-PATH detection — once per session.

Cache lifetime is a single Engine instance (no disk persistence between runs). Backends may implement their own disk caching internally (e.g., Spack's package database).

## 13. Error Handling

- If a PM backend fails to query, log a warning and continue with other backends. Callers can inspect which backends succeeded/failed.
- If no PM can satisfy all deps, the engine reports a detailed breakdown showing which deps each PM can and cannot provide.
- If the pinned PM cannot satisfy a dep, the conflict is recorded in SessionState.conflicts. Callers (e.g., TUI) decide how to present this.
- auto_select() returns an error result with a clear message listing which deps are unsatisfied.

## 15. Technology

- Language: open. Candidates: Python, Rust, Go.
- Must expose a clean in-process API (library, not just CLI) so that frontends (TUI, test harnesses) can import it directly without subprocess calls.
- Distributable as a single binary or pip-installable package.
- No sudo required.
- Must run on Linux (primary) and macOS (secondary).

## 16. Testing Requirements

- Unit tests for every backend (with mocked subprocess calls).
- Unit tests for the version constraint parser.
- Unit tests for the selection algorithm (viability, pinning, conflicts).
- Unit tests for output formatting (shell, JSON).
- Unit tests for SessionState mutation logic (pinning, un-pinning, presets, conflict detection).
- Integration tests that invoke the CLI with a sample template metadata file and verify the output.
- A mock PM backend for testing engine logic without real PMs installed.

Registry-specific tests (§5):
- Unit tests for every built-in DependencyDescriptor: verify pm_names, probe_args, probe_pattern, and version_normalizer produce correct results for sample inputs.
- Unit tests for TOML round-tripping (serialize → deserialize → equal).
- Unit tests for probe runner: mock subprocess, feed known output, verify extracted version matches expectations.
- Unit tests for version_normalizer edge cases (protobuf old/new scheme, OpenJDK vendor prefixes, Brew revision suffixes).

Docker-specific tests (§19):
- Unit tests for probe-manifest parsing.
- Unit tests for Docker profile viability computation.
- Unit tests for augmentation-plan generation.
- Integration test: given a sample Dockerfile and a mock probe manifest, verify the Docker backend returns correct versions.

Script-generation tests (§20):
- Unit tests for each script generator: verify output is valid bash.
- Unit tests for Spack script: verify mirror configuration, --reuse flag, GPG key trust, environment-based install.
- Shellcheck validation of all generated scripts.

## 17. Non-Functional Requirements

- Backend queries should complete within 3 seconds on a typical machine.
- query() calls should be non-blocking where possible, so frontends can show partial results while slower backends are still loading.
- Memory usage should not exceed 100 MB under normal operation.

## 18. Delivery Milestones

M1: Data model, backend interface, System + Spack backends, constraint parser, auto_select(), shell output format. (Minimum viable: can auto-select versions for a C++ template.)
M2: Mamba + Brew backends, JSON output, viability computation, PM pinning logic, full SessionState mutation API. (Engine can serve any template; ready for frontend integration.)
M3: Dependency Registry (§5) — extract all scattered name-maps, version-command tables, compatibility-grain constants into the registry subpackage. Refactor all backends to consume the registry instead of maintaining their own copies. Registry TOML serialization for external tools.
M4: Docker PM (§19) — probe manifest format, Docker backend, profile viability, augmentation support, docker-probe CLI command.
M5: Script generation (§20) — PM install scripts, dependency install scripts (with Spack binary-cache auto-discovery), activation scripts. generate CLI subcommands.
M6: Nix backend. Integration tests across all backends. Polish and release.

## 19. Docker PM

Docker is an all-or-nothing PM: it provides a complete environment image rather than installing individual packages.  Multiple Dockerfiles may target different distros/base images.

### 19.1 Template-supplied Dockerfiles

A template may ship one or more Dockerfiles:

```text
template-dir/
  template-meta.toml
  docker/
    ubuntu-24.04.Dockerfile
    fedora-41.Dockerfile
    alpine-3.21.Dockerfile
```

Declared in template-meta.toml:

```toml
[docker]

[docker.profiles.ubuntu]
  dockerfile = "docker/ubuntu-24.04.Dockerfile"
  base_image = "ubuntu:24.04"
  description = "Ubuntu 24.04 LTS environment"

[docker.profiles.fedora]
  dockerfile = "docker/fedora-41.Dockerfile"
  base_image = "fedora:41"
  description = "Fedora 41 environment"
```

### 19.2 Data model extensions

```text
DockerProfile:
    name:           str           # "ubuntu", "fedora"
    dockerfile:     Path          # path to the Dockerfile
    base_image:     str           # "ubuntu:24.04"
    dependencies:   dict[dep-name → VersionInfo]   # probed deps
    missing:        list[dep-name]                  # deps not found
    augmentation:   AugmentationPlan | None

AugmentationPlan:
    pm:                     str           # PM to install inside Docker
    deps_to_install:        list[dep-name]
    augmentation_dockerfile: Path | None  # generated Dockerfile fragment

SessionState additions:
    docker_profile:  str | None    # selected Docker profile
    docker_augmented: bool         # whether augmentation is needed

DependencySelection additions:
    docker_profile:  str | None    # which profile provides this dep
```

### 19.3 Probe manifest

An external tool (invoked via `version-discovery docker-probe`) does:

1. For each Docker profile: build/pull the image.
2. Instantiate a container.
3. For each dependency declared in the template: run the version probe from the Dependency Registry (§5) inside the container.  This is the key integration point — the registry's probe_args and probe_pattern are used verbatim inside Docker, giving consistent version detection across all environments.
4. Write a probe manifest (docker-versions.json):

```json
{
  "profiles": {
    "ubuntu": {
      "dockerfile": "docker/ubuntu-24.04.Dockerfile",
      "base_image": "ubuntu:24.04",
      "dependencies": {
        "python": {"version": "3.12.3", "path": "/usr/bin/python3"},
        "gcc":    {"version": "14.2.0", "path": "/usr/bin/gcc"},
        "cmake":  {"version": "3.28.3", "path": "/usr/bin/cmake"}
      },
      "missing": ["ninja", "protoc"]
    },
    "fedora": {
      "dockerfile": "docker/fedora-41.Dockerfile",
      "base_image": "fedora:41",
      "dependencies": {
        "python": {"version": "3.13.0", "path": "/usr/bin/python3"},
        "gcc":    {"version": "15.1.0", "path": "/usr/bin/gcc"}
      },
      "missing": ["cmake", "ninja", "protoc"]
    }
  }
}
```

### 19.4 Docker backend

The Docker backend reads the probe manifest.

```
detect()  → True if docker-versions.json exists
query()   → returns VersionInfo entries from the manifest
package_name() → not applicable (Docker provides whole images)
```

Each VersionInfo carries source=DOCKER and metadata about which profile provides it.

### 19.5 All-or-nothing vs. augmented mode

All-or-nothing (default): a profile is viable only if it covers ALL template dependencies. The viability computation (§7.1) treats each Docker profile as a separate "PM instance".

Augmented mode: when a profile has missing deps, the engine can generate an augmentation plan:

1. Select a PM to install inside the container (configurable, default: Spack).
2. Run version-discovery inside the container in nested mode: - Base-image packages are treated as "system" (they ARE the system). - version-discovery selects the nested PM for missing deps.
3. Generate an augmentation Dockerfile that installs the PM + missing deps on top of the base image (as a new layer).
4. Re-probe the augmented image to confirm all deps are now satisfied.

Container stacking makes nested version-discovery straightforward because Dockerfiles are composable: "FROM base AS augmented".

Augmentation is controlled in template-meta.toml:

```toml
[docker.augmentation]
  allowed = true           # enable augmented mode
  preferred_pm = "spack"   # PM to install inside Docker
  max_augmented_deps = 5   # if more deps are missing, profile is not viable
```

### 19.6 Multi-profile selection

When multiple Docker profiles are viable, the engine selects the one that:
1. Has the most deps already present (fewest augmentation installs).
2. Matches the template's preferred base distro (if declared).
3. Has the smallest image size (tie-breaker).

## 20. Script Generation

version-discovery can generate shell scripts for three operations per PM. This is exposed via the `generate` CLI subcommand family (§14) and via the Engine API (§8).

Generated scripts are idempotent (safe to re-run), use bash, pass shellcheck, and write human-readable output to stderr.

### 20.1 PM installation scripts

Generate a script that installs a supported PM on the current system. These scripts are NOT generated for Docker (user must have docker/podman) or System (always present).

| PM    | What the script does                                          |
|-------|---------------------------------------------------------------|
| Spack | Clone Spack, configure mirrors, set up shell integration      |
| Mamba | Install micromamba via official installer                      |
| Brew  | Install Homebrew via official script                          |
| Mise  | Install mise via official installer                           |
| Nix   | Install Nix in single-user mode                               |
| Vcpkg | Clone vcpkg, run bootstrap                                    |

### 20.2 Dependency installation scripts

Generate a script that installs the selected dependencies using the chosen PM. The script uses information from both the SessionState (which deps, which versions) and the Dependency Registry (PM-specific package names).

Spack binary cache — the Spack script deserves special attention:

a) Mirror auto-discovery. The generated script probes a list of known public buildcache mirrors: - https://binaries.spack.io/releases/latest - https://cache.e4s.io Template authors can declare additional mirrors in template-meta.toml:

```toml
[spack]
mirrors = [
    "https://my-company-cache.example.com",
    "s3://my-spack-cache/builds",
]
```

b) The script runs `spack mirror add` for each discovered/declared mirror and `spack buildcache keys --install --trust` to trust their GPG keys.

c) `--reuse` concretization. The script uses `spack -e . concretize --reuse` which tells the concretizer to prefer specs that already exist in configured mirrors/buildcaches, even if a slightly newer version is available. This dramatically increases cache hit rates.

d) Environment-based install. The script uses Spack environments (`spack -e . install`) rather than individual `spack install foo@X` commands. This ensures coherent dependency resolution across all packages.

e) Post-install reporting. The script reports which packages came from the binary cache vs. were built from source, so the user knows the time/resource cost.

For other PMs, the scripts are simpler:

```bash
# Brew
brew install python@3.12 gcc cmake ninja

# Mamba
micromamba create -n project-env python=3.12 cmake ninja -c conda-forge -y

# Mise
mise install python@3.12 node@22
```

### 20.3 Environment activation scripts

Generate a script that activates the PM environment so the project can use the installed dependencies.  These are meant to be sourced, not executed.

```bash
# Spack
eval "$("${SPACK:-spack}" -e . env activate --sh)"

# Mamba
eval "$(micromamba shell activate project-env)"

# Brew (no environment concept — set PATH to prefer Cellar versions)
export PATH="$(brew --prefix)/opt/python@3.12/bin:$PATH"
export PATH="$(brew --prefix)/opt/gcc/bin:$PATH"

# Mise
eval "$(mise activate bash)"

# Docker (exec into the project container)
docker exec -it "${PROJECT_CONTAINER}" /bin/bash
```

### 20.4 Engine API extensions

```text
generate_pm_install_script(pm: str) → str
    Generate a shell script that installs the given PM.

generate_dep_install_script(pm: str | None = None) → str
    Generate a script that installs all selected deps via the given PM.
    If pm is None, uses the session's pinned PM.

generate_activate_script(pm: str | None = None) → str
    Generate a script that activates the PM's environment.

generate_all_scripts() → dict[str, str]
    Generate all scripts.  Returns {filename: content}.
```

## 21. Template Metadata Extensions

template-meta.toml gains these new sections to support Docker and script generation:

```toml
[environment]
tools = ["spack", "brew", "docker"]    # docker is now a valid tool

[docker]
probe_command = "scripts/docker-probe.sh"   # optional custom prober

[docker.profiles.<name>]
  dockerfile = "docker/<name>.Dockerfile"
  base_image = "<image:tag>"
  preferred = false                         # template author's preference
  description = "..."

[docker.augmentation]
  allowed = true
  preferred_pm = "spack"
  max_augmented_deps = 5

[spack]
mirrors = [
    "https://binaries.spack.io/releases/latest",
]

[scripts]
generate_install_pm = true
generate_install_deps = true
generate_activate = true
output_dir = "scripts/generated"
```
