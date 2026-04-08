# Version Discovery — Product Requirements

Status: DRAFT v3
Date: 2026-04-07

## What this document is

A high-level description of *what* the system does and *why*, written for a development team that will decide every internal design detail. This document intentionally omits data structures, class hierarchies, file layouts, and API signatures. See the v2 spec for those details if needed as inspiration, but the dev team is free to deviate from it.

## 1. Purpose

Version-discovery is a **library with a thin CLI** that solves one problem: given a project template that requires specific tools (compilers, runtimes, build systems, libraries), figure out which versions of those tools are available on the current machine, pick the best ones, and tell the caller what was chosen.

It is consumed by:

- A TUI (separate project) that lets users interactively pick versions.
- A headless CLI for CI pipelines that auto-selects and prints results.
- A scaffolding pipeline that feeds the selections into cookiecutter.
- Script generators that produce install/activate scripts for the chosen package manager.

The engine has **no user interface of its own**.

## 2. Core concepts

### 2.1 Dependencies

A template declares its dependencies in a TOML metadata file. Each dependency has a canonical name (e.g. "python", "gcc", "cmake"), a version constraint, and whether it is required or optional. Dependencies may be gated behind feature toggles (e.g. "enable_docs" gates plantuml and texlive).

Dependencies come in two kinds:

- **Executables** — programs on `$PATH` that can be invoked with a `--version` flag (or similar).
- **Libraries** — detected via `pkg-config`, `*-config` scripts, or as a last resort `ldconfig`.

### 2.2 Package managers

The system supports multiple package managers (PMs). Each PM is a backend that can detect whether it's installed, query its catalog for available versions of a dependency, and report what's already installed locally.

| PM | Notes |
|--------|-------|
| System | Tools already on `$PATH`. Always available. Passive (no sudo). |
| Spack | HPC-oriented, builds from source, has binary caches. |
| Mamba | Conda-forge packages via micromamba. |
| Brew | Homebrew. Pre-built bottles. |
| Nix | Nix packages. |
| Docker | Entire container image. See §6. |

Some PMs are "pinnable" — the user can lock the entire project to one PM, meaning all non-system deps must come from it. System and Brew are not pinnable (they don't create isolated environments in the same way).

### 2.3 Single-PM constraint

At most one pinnable PM is active at a time. When the user (or auto-select) picks a version from a pinnable PM, all other deps should come from the same PM or from System. If the pinned PM can't provide a dep, that's a conflict the user must resolve.

### 2.4 Sessions

The engine is stateful within a session. It tracks which PM is pinned, what version was selected for each dep, which features are enabled, and which PMs are viable. Every mutation (changing a dep's source, toggling a feature, pinning a PM) triggers recomputation of viability and conflicts.

## 3. Dependency Registry

### 3.1 The problem it solves

Today the codebase has the same information repeated in many places: "what is python called in Brew?" lives in the Brew backend, "how do I read gcc's version?" lives in the system-path backend, "is cmake major-only or major.minor?" lives in the selector. When we add Docker probing and script generation, they need the same info. A single source of truth is needed.

### 3.2 What the registry contains

The registry is a database of every dependency the system knows about. For each dependency it records:

1. **Canonical name** and any aliases (e.g. "python" has alias "python3"; "java" has aliases "openjdk", "jdk").

2. **PM name mapping** — what each PM calls this dependency. For example, python is "python" in Spack, "python@3" in Brew, "python" in Mamba, "python3" in Nix. If a PM can't provide the dep at all, that's recorded too.

3. **How to detect the installed version** — executable dependencies are detected by running a command (e.g. `python3 --version`) and parsing the output with a regex. Libraries are detected via `pkg-config --modversion <module>`, a `*-config --version` script, or by scanning `ldconfig`. Some tools print version info to stderr instead of stdout; some have versioned binary names (gcc-14, python3.12). All of this is captured.

4. **Version normalization** — some tools have quirky versioning. Protobuf changed its scheme at v21 so "3.29.3" really means "29.3". OpenJDK has vendor prefixes like "temurin-21.0.9+10.0.LTS". Brew appends revision suffixes like "3.14.3_1". The registry knows how to normalize these to a canonical form.

5. **Compatibility grain** — whether two versions are "the same" at the major level (gcc 15.1 ≈ 15.2) or major.minor level (python 3.12.3 ≈ 3.12.7). This affects version display, auto-selection, and constraint evaluation.

6. **Capability checks** — some dependencies need more than just version detection. For example, system Ruby needs ruby-dev headers to be useful for building native extensions.

### 3.3 Extensibility

The registry ships with built-in entries for common dependencies (python, gcc, cmake, node, etc. — roughly 30 executables and a handful of libraries). Template authors can extend it by shipping a TOML overlay file that adds custom dependencies or overrides PM mappings.

### 3.4 Standalone usability

The registry must be usable independently of the rest of the engine. The Docker prober (§6) needs it to know what commands to run inside containers. Script generators (§7) need it to know PM-specific package names. Test harnesses need it to verify probe patterns against sample outputs.

The registry should be serializable to a portable format (TOML or JSON) so external tools can consume it without importing the Python package.

## 4. Version selection

### 4.1 Viability

A PM is "viable" if, between it and System, all required dependencies can be satisfied. The engine computes viability for every detected PM and updates it whenever the user changes anything.

### 4.2 Auto-select (headless mode)

For CI and non-interactive use, the engine runs an auto-selection algorithm:

1. Exclude system-PATH versions (not reproducible across machines).
2. If the template favors a particular PM, try it first.
3. Among viable PMs, prefer the one with the most deps already installed locally (fastest to get going).
4. For each dep, select the highest stable version.
5. Fall back to remote/downloadable versions, then build-from-source.
6. Fail with a clear error listing what's unsatisfied if no PM works.

### 4.3 Version constraints

Constraints use pip/semver-style syntax: `>=3.12`, `<3.14`, `>=3.12,<3.14`, `==3.12.5`, `~=3.12.0`, `^3.12`. They are evaluated against normalized version tuples.

## 5. Output

The engine produces three output formats:

- **Shell** — space-separated `key=value` pairs for consumption by shell scripts and cookiecutter. Includes version, source PM, and filesystem prefix for each dep, plus which PM was chosen overall.
- **JSON** — structured equivalent of the shell format.
- **Full JSON** — same as JSON but includes every discovered version per dep (for debugging).

## 6. Docker as a package manager

Docker is fundamentally different from other PMs. Instead of installing individual packages, it provides a complete environment image.

### 6.1 Template-supplied Dockerfiles

A template can ship one or more Dockerfiles, each targeting a different distro or base image (e.g. Ubuntu 24.04, Fedora 41, Alpine). These are declared in the template metadata.

### 6.2 Probing

An external step (which may be a CLI subcommand of version-discovery or a separate script) does the following for each Docker profile:

1. Builds or pulls the image.
2. Starts a container.
3. Runs the version-detection logic from the Dependency Registry inside the container — the same probe commands and parse patterns used on the host. This is the key integration point that makes the registry valuable: one definition of "how to detect python's version" works everywhere.
4. Produces a probe manifest (a JSON file) listing which deps were found, their versions and paths, and which deps are missing.

### 6.3 All-or-nothing mode

By default, Docker is all-or-nothing: a Docker profile is only viable if it provides every dependency the template needs. If it's missing any, it's not an option.

### 6.4 Augmented mode

When a Docker profile is missing some deps, a second Dockerfile layer can be stacked on top. This augmentation layer installs a nested PM (e.g. Spack) and uses it to install the missing deps inside the container.

The workflow:

1. Build the base image, probe it, find what's missing.
2. Run version-discovery inside the container in "nested" mode. The base-image packages appear as System (because they are the system inside the container). Version-discovery selects a PM for the missing deps.
3. Generate an augmentation Dockerfile that installs the PM and the missing deps on top of the base.
4. Re-probe the augmented image to confirm everything is satisfied.

Dockerfiles are composable (`FROM base AS augmented`), so this stacking is straightforward.

Template authors control whether augmentation is allowed, which PM to prefer inside Docker, and a cap on how many missing deps are acceptable before the profile is rejected as not viable.

### 6.5 Multi-profile selection

When multiple Docker profiles are viable, prefer the one with the fewest missing deps (least augmentation), then the template's preferred distro, then the smallest image size.

## 7. Script generation

Version-discovery can generate shell scripts for three purposes. These scripts are idempotent, use bash, and should pass shellcheck.

### 7.1 PM installation

Generate a script that installs a given PM on the current system. Covered PMs: Spack, Mamba, Brew, Mise, Nix, Vcpkg. Not applicable for System (always present) or Docker (user's responsibility).

### 7.2 Dependency installation

Generate a script that installs all selected dependencies using the chosen PM. The script uses the session's selections (which deps, which versions) and the registry's PM name mappings.

**Spack deserves special attention:**

- The generated script should automatically discover and configure binary caches (known public mirrors like binaries.spack.io, plus any declared by the template author). The goal is that Spack installs pre-built binaries whenever possible instead of compiling from source.
- The script should use Spack's `--reuse` concretization flag, which tells the concretizer to prefer specs that already exist in the binary cache — even if a slightly newer patch version is available. This dramatically improves cache hit rates.
- Dependencies should be installed via a Spack environment (`spack -e . install`) rather than individual `spack install` commands, to ensure coherent dependency resolution.
- After installation, report which packages came from cache vs. were built from source.

For other PMs the scripts are simpler (e.g. `brew install python@3.12 gcc cmake`).

### 7.3 Environment activation

Generate a sourceable script that puts the PM's installed packages on `$PATH`. For Spack this means activating the Spack environment; for Mamba, activating the conda environment; for Brew, prepending Cellar paths; for Docker, exec-ing into the container.

## 8. Template metadata

The template metadata file (TOML) is the primary input to version-discovery. It declares:

- Template name and description.
- Dependencies with version constraints, required/optional flag, and PM-specific build options (e.g. Spack variants).
- Feature toggles that gate optional dependency groups.
- Which PMs the template supports and prefers.
- Docker profile declarations (Dockerfiles, base images, augmentation policy).
- Spack mirror URLs for binary cache configuration.
- Whether to generate install/activate scripts, and where to put them.

## 9. CLI

The CLI is a thin wrapper around the engine. Key subcommands:

- **select** — auto-select versions for a template, print results.
- **query** — show available versions for a single tool across all PMs.
- **check** — exit 0/1 depending on whether a requirement is satisfiable.
- **backends** — list detected PMs and their status.
- **probe** — run the registry's version probe for a single tool (useful for debugging and Docker probing).
- **registry** — dump the built-in dependency registry in TOML or JSON.
- **generate install-pm / install-deps / activate / all** — produce shell scripts (§7).
- **docker-probe** — build Docker profiles and produce the probe manifest (§6.2).

## 10. Error handling

- If a PM backend fails to query, warn and continue with others.
- If no PM can satisfy all deps, report a detailed breakdown of what each PM can and cannot provide.
- Conflicts (deps unsatisfiable under the current pinning) are recorded for the caller to present — the engine doesn't decide how to display them.
- Auto-select returns a clear error listing every unsatisfied dep.

## 11. Caching

PM queries can be slow (especially remote catalogs). Results are cached in memory for the lifetime of a session. No disk persistence between runs, though individual backends may implement their own caching (e.g. Spack's package database).

## 12. Technology constraints

- Must expose a clean in-process API (library, not just CLI) so frontends can import it directly.
- No sudo required.
- Linux is primary; macOS is secondary.
- Distributable as a pip-installable package.

## 13. Quality requirements

- Backend queries should complete within 3 seconds on a typical machine.
- Queries should be non-blocking where possible so frontends can show partial results while slower backends load.
- Every backend, the constraint parser, the selection algorithm, the output formatters, the registry probes, and the script generators must have unit tests.
- Integration tests should exercise the CLI end-to-end with a sample template.
- A mock PM backend must exist for testing engine logic without real PMs.
- Generated scripts must pass shellcheck.

## 14. Delivery milestones

| Phase | What | Outcome |
|-------|------|---------|
| M1 | Core engine: System + Spack backends, constraint parser, auto-select, shell output | Can auto-select for a C++ template |
| M2 | Mamba + Brew backends, JSON output, viability, PM pinning, full session API | Engine serves any template; ready for frontends |
| M3 | Dependency Registry — consolidate all scattered metadata into one place; refactor backends to use it | Single source of truth; registry usable standalone |
| M4 | Docker PM — probing, backend, viability, augmentation | Docker profiles work end-to-end |
| M5 | Script generation — PM install, dep install (with Spack binary cache), activation | `generate` CLI subcommands work |
| M6 | Nix backend, integration tests across all backends, polish | Release-ready |
