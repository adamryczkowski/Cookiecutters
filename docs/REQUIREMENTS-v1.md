# REQUIREMENTS-v1: Project Template Framework with Unified Package Manager Selection

**Status:** DRAFT
**Date:** 2026-04-07

---

## 1. Purpose

Build a **project template framework** that generates best-in-class project
scaffolds for multiple languages and frameworks. Each generated project must
have outstanding testing, linting, and formatting harness, a reproducible
developer experience, and minimal dependency on system-installed tools.

To achieve reproducibility, the framework includes a **version discovery and
package manager (PM) selection system** with a rich TUI. A hard constraint is
enforced: **each generated project depends on at most one PM** (or zero, if
the host system already provides everything).

---

## 2. High-Level Architecture

The framework consists of four major subsystems:

1. **Template Library** — a collection of Cookiecutter templates for various
   languages and project types.
2. **Scaffolding Pipeline** — the orchestration layer that takes a template,
   runs version discovery, renders the template, and bootstraps the generated
   project.
3. **Version Discovery & PM Selection** — a tool (with TUI and headless modes)
   that detects available PMs, queries their package catalogs, and helps the
   user choose one PM and a set of tool versions.
4. **Shared Infrastructure** — reusable justfile modules, pre-commit hook
   fragments, environment activation scripts, and shared configuration that
   templates compose from.

---

## 3. Template Library

### 3.1 Template categories

The framework must ship templates covering at least:

| Category       | Examples                                                           |
|----------------|--------------------------------------------------------------------|
| Python         | Simple library, multi-package monorepo, MCP server                 |
| C/C++          | Modern C++23 with CMake, GoogleTest, sanitizers, Valgrind          |
| Mixed lang     | Python bindings for C++ (nanobind/pybind11), Streamlit components  |
| Rust           | Cargo project with clippy, rustfmt, nextest                        |
| Shell          | Bash project with shellcheck, shfmt, bats-core                    |
| Documentation  | AsciiDoc with PlantUML and diagrams                                |
| Presentation   | Slidev (presentation-as-code)                                      |
| Mobile         | Flutter with C++ FFI                                               |

### 3.2 What every generated project must include

Regardless of language, every generated project must provide:

- A **`justfile`** with standardized recipes: `setup`, `test`, `validate`,
  `format`, `clean`. Optionally `package` and `test-package` (if `package`
  exists, `test-package` is mandatory).
- **Pre-commit hooks** (via prek or equivalent) for linting and formatting,
  assembled from shared fragments appropriate to the project's languages.
- **A `.project-config` file** (gitignored, machine-specific) recording which
  PM is in use, tool paths, and external prefix locations.
- **Environment activation** — a script or mechanism that ensures the correct
  PM-managed tools are on `PATH` before any build/test/lint operation.

### 3.3 Template metadata

Each template has a **metadata file** (`template-meta.toml`) declaring:

- Template identity (name, description, whether it is a monorepo template).
- Dependency format for inter-project deps (`poetry`, `cmake`, `cargo`, etc.).
- **Dependencies** — the tools the generated project needs, with version
  constraints and required/optional flags.
- **Feature toggles** — optional functionality the user can enable/disable at
  generation time, with `gates_tools` linking features to dependencies.
- **Environment tools** — which PMs the template is designed to work with.

Example:

```toml
[template]
name = "nanobind-cpp23-poetry"
dependency_format = "poetry"

[dependencies.python]
version_constraint = ">=3.12,<3.14"
required = true

[dependencies.gcc]
version_constraint = ">=14"
required = true

[dependencies.cmake]
version_constraint = ">=3.28"
required = true

[features]
order = ["enable_docs"]

[features.enable_docs]
default = "n"
label = "Generate documentation scaffolding"
gates_tools = ["plantuml", "texlive"]
```

### 3.4 Template variables file

Each template has a variables file (`cookiecutter.json`) that defines all
user-facing and private variables. Private variables (prefixed `_`) are not
prompted; they are injected by the scaffolding pipeline. Version variables
(`_<tool>_version`) and PM flags are injected by the version discovery system.

---

## 4. Core Constraint: Single Package Manager

> **A generated project may depend on at most one PM.**
> "System" (no PM) and "Docker" are special pseudo-PMs.

Once the user pins any dependency to a specific PM, **all** other dependencies
that require a PM must use the same one. Dependencies that the host system
already provides can remain as "system" regardless of the chosen PM.

The generated project receives a **single PM identifier** and per-dependency
version+source information — not a set of per-PM boolean flags.

---

## 5. Supported Package Managers

| Name   | Version-pinnable? | Notes |
|--------|:-----------------:|-------|
| System | No  | Passive; uses whatever the OS provides. Never runs `sudo`. Always "available". |
| Spack  | Yes | Full version control, can build from source. |
| Mamba  | Yes | Via micromamba; conda-forge channel. |
| Brew   | No  | Homebrew. Cannot reliably pin versions; treated as a last-resort PM. |
| Nix    | Yes | Nix package manager with flake-based pinning. |
| Docker | Yes | Runs all tools inside a container image where dependencies are system packages. Requires a base distro with broad package availability. |

**Not supported:** vcpkg is excluded from this version.

### PM availability rules

- **System** is always available.
- **Docker** is available when Docker or Podman is installed; the container
  distro selection is a separate concern.
- All other PMs are only considered if already installed on the host.

---

## 6. Version Discovery & PM Selection

### 6.1 PM Capability Registry

For each (dependency, PM) pair the system knows:

- Whether the PM can provide the dependency at all.
- Which versions are available (queried at runtime).
- Whether a version is already installed/cached locally.
- The PM-specific package name and any variant/option mapping.

This registry is queried **lazily** (only for installed PMs) and **cached**
for the duration of a session.

### 6.2 Version name mapping

The system maintains a mapping between the version conventions used by every
supported PM and a canonical version scheme (semver where possible). This
mapping translates version constraints across PMs.

Example: Python 3.12 is `python@3.12` in Spack, `python=3.12` in Mamba's
conda-forge, `python@3.12` in Brew (not pinnable), `python312` in Nix.

### 6.3 Selection algorithm

1. Detect which PMs are installed on the host.
2. For each installed PM, determine which template dependencies it can satisfy
   (respecting version constraints).
3. Compute the set of **viable PMs** — those that can satisfy ALL dependencies
   (possibly combined with System for deps already on the host).
4. If no PM can satisfy all deps alone, report this clearly with a per-dep
   breakdown.
5. When the user pins a dependency to a PM, recompute viability for remaining
   deps and lock the PM globally.

---

## 7. TUI Specification

The TUI is the primary interactive interface. It runs in the terminal using a
modern TUI framework (e.g., Textual, Ratatui, or Bubbletea — language TBD).

### 7.1 Main window layout

Split horizontally (or tabbed) into two parts:

#### Part A — "Template Options"

List of template-specific feature toggles (on/off or pick-from-list), as
declared in the template metadata.

#### Part B — "Dependencies"

Three sub-sections stacked vertically:

- **B-top: Quick presets** — three actions (buttons or key shortcuts):
  a) **"Detect"** (default) — mark deps found on the host as "system", the
     rest as "auto".
  b) **"All system"** — mark every dep as "system".
  c) **"All auto"** — mark every dep as "auto" (let the system choose PM).

- **B-middle: Dependency list** — flat list of all template dependencies
  (filtered by enabled features). Each row shows:
  - Dependency name
  - Resolved version string and source PM
  - Icons/emoji for each PM that *can* provide this dependency

- **B-bottom: Viable PM selector** — shows which PMs can satisfy ALL deps:
  - If all deps are satisfied by System alone, "System" appears.
  - If a PM is already pinned, only that PM is shown (locked).
  - Otherwise, all viable PMs plus "I don't know yet" are listed.
  - User can select one to pin the PM globally.

### 7.2 Dependency version pop-up

Activated by pressing Enter on a dependency row. Tabbed window:

- **"auto"** (always present)
- **"system"** (always present)
- One tab per installed PM that provides ≥1 version of this dependency

**Critical UX:** the user must **select** (commit to) exactly one tab,
independently of merely **viewing** tabs. Implementation options:
- Radio-button / exclusive checkbox at the top of each tab.
- Or a clear "pin this source" action separate from tab navigation.

#### Tab contents

**"auto" tab:**
Optional min/max version fields. System finds the best PM automatically.
Pre-selected for deps not already on the host.

**"system" tab:**
Marks the dep as provided by the host OS. Sub-options:
  a) "If missing from system, install from \<PM\> automatically"
  b) "If missing from system, raise an error"

Pre-selected for deps already installed on the host.

**PM tab** (one per installed PM that supports this dep):
Lists all available versions from that PM. Indicates which versions are already
downloaded/cached. Selecting a version here **pins the PM globally** — other
deps can no longer use a different PM (but can still use "system"). Deps the
pinned PM cannot satisfy are flagged as "requires attention".

### 7.3 PM pinning and un-pinning

- **Pinning:** user selects a PM version for any dependency.
  - B-bottom refreshes to show only the pinned PM.
  - Other deps' pop-ups show other PM tabs for *viewing* only (grayed out).
  - Deps unsatisfiable by the pinned PM are highlighted in red.

- **Un-pinning:** user changes ALL deps to "auto" or "system" AND selects
  "I don't know yet" in B-bottom.

---

## 8. Scaffolding Pipeline

The pipeline is a command-line orchestrator (e.g., implemented as `justfile`
recipes) that performs:

1. **Template selection** — user picks a template from the library.
2. **Version discovery** — the TUI (or headless mode) runs, producing
   per-dependency version+source and the chosen PM identifier.
3. **Template rendering** — Cookiecutter (or equivalent engine) is invoked
   with user answers and version discovery output as extra context.
4. **Post-generation bootstrap** — the generated project is git-initialized,
   pre-commit hooks are installed, and optionally `setup` + `validate` are run.

### 8.1 Output of version discovery

The version discovery system outputs:

- Selected version for each dependency.
- The chosen PM (or "system" / "docker").
- Per-dependency source (system vs. the PM).
- External prefix paths for PM-managed tools.

Formats:
- **Shell:** space-separated `key=value` pairs for template engine injection.
- **JSON:** structured output for programmatic consumption.

### 8.2 Non-interactive / CI mode

When running without a TTY (or when CI env vars are set):
- Skip the TUI.
- Auto-select the best viable PM (or System if sufficient).
- Choose highest compatible version per dep, preferring already-installed.
- Fail with clear error if no PM can satisfy all deps.

### 8.3 Template testing

The pipeline must support a `test-the-template` mode that:

1. Generates a project in a temporary directory with default values.
2. Runs `setup`, `test`, `validate` inside the generated project.
3. If `package` is exposed, also runs `test-package`.
4. Cleans up.

Additionally, isolated container testing (e.g., via LXD) should be supported
to validate templates on a clean OS image.

---

## 9. Shared Infrastructure

### 9.1 Justfile modules

Reusable `.just` files that templates compose via `import` or `mod`:
- `common.just` — standard recipes all projects share.
- `python-poetry.just` — Python + Poetry recipes.
- `cpp-cmake.just` — C++/CMake build recipes.
- `rust-cargo.just` — Rust/Cargo recipes.
- `spack-env.just`, `mamba-env.just`, `mise-env.just` — PM-specific
  environment activation recipes.
- `prek-hooks.just` — pre-commit hook management.

### 9.2 Pre-commit hook fragments

YAML fragments per language/concern (python, cpp, rust, shell, toml, yaml,
docs) that templates assemble into a final `.pre-commit-config.yaml`.

### 9.3 Environment activation templates

Jinja2 (or equivalent) templates for generating:
- `spack.yaml` — Spack environment spec.
- `environment.yml` — Mamba/conda environment spec.
- `ensure-environment.sh` — portable script that activates the selected PM
  environment before build/test/lint.

### 9.4 Shared scripts

Small shell scripts for common tasks:
- PM presence detection and bootstrap.
- Tool version extraction.
- Remote-ahead checks for release workflows.

---

## 10. PM Backend Interfaces

Each PM backend must implement a common interface:

```
detect()        → bool           # Is this PM installed?
list_packages() → [PackageInfo]  # What can this PM provide?
query(dep, constraint) → [VersionInfo]  # Available versions for a dep.
is_installed(dep, version) → bool       # Is this version cached/built?
install(dep, version) → Path           # Install and return prefix path.
package_name(dep) → str                # PM-specific package name.
```

### 10.1 Backend implementation status for V1

| Backend | Status |
|---------|--------|
| System  | Full implementation (detection via `$PATH`). |
| Spack   | Full implementation. |
| Mamba   | Full implementation. |
| Brew    | Full implementation. |
| Nix     | Interface only; stub. |
| Docker  | Interface only; stub. |

---

## 11. Monorepo Support (Experimental)

The framework should support generating multi-project monorepos:

- An interactive wizard that lets users pick multiple templates as subprojects.
- A root `justfile` that dispatches to subproject justfiles.
- Shared pre-commit config across the monorepo.
- Unified PM environment for all subprojects.
- Ability to declare inter-project dependencies.

Monorepo support is secondary to single-project templates and may ship in a
reduced form in V1.

---

## 12. Technology Constraints

- **Template engine:** Cookiecutter (or compatible).
- **Command runner:** just (https://just.systems).
- **Version discovery language:** open. Must be modern, well-suited for TUI
  development. Acceptable: Python (Textual), Rust (Ratatui), Go (Bubbletea).
  A split architecture (TUI in one language, logic in another via IPC) is
  acceptable if justified.
- The framework must be installable without `sudo`.
- Minimize external runtime dependencies.
- Must run on Linux (primary) and macOS (secondary).

---

## 13. Out of Scope for V1

- Nix PM backend (interface only; stub).
- Docker PM backend (interface only; stub).
- `REQUIREMENTS.md` generation for end-users.
- GUI or web-based interface.
- Windows support.

---

## 14. Success Criteria

- A user can generate a project from any shipped template and get a working
  project that depends on at most one PM.
- Every generated project passes `setup`, `test`, and `validate` out of the
  box.
- The TUI clearly communicates which PMs are viable and why others are not.
- Non-interactive mode works reliably in CI.
- The selection algorithm never produces a configuration where two PMs
  interfere.
- Templates for at least Python, C++, Rust, Shell, and one mixed-language
  project are shipped.
- The entire framework can be set up on a fresh Ubuntu 24.04 machine with
  only `just`, `pipx`, and `git` as prerequisites.
