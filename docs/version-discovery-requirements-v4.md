# Version Discovery — Product Requirements

Status: DRAFT v4
Date: 2026-04-07

## What this document is

A high-level description of *what* the system does and *why*, written for a talented development team that will decide every internal design detail. This document intentionally omits everything that is not visible: data structures, class hierarchies, file layouts, API signatures and even some project architecture decisions.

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

- **Executables** — programs that can be invoked with a `--version` flag (or similar). The System backend detects these in a sanitized environment (§2.5); installable PM backends query their own catalogs.
- **Libraries** — detected via `pkg-config`, `*-config` scripts, or as a last resort `ldconfig`.

### 2.2 Package managers

The system supports multiple package managers (PMs). Each PM is a backend that can detect whether it's installed, query its catalog for available versions of a dependency, and report what's already installed locally.

| PM | Pinnable | Upgradeable | Notes |
|--------|:------:|:-----------:|-------|
| System | No | No | The host OS's own packages. Always available. Passive (no sudo). See §2.5. |
| Spack | Yes | Yes | HPC-oriented, builds from source, has binary caches. |
| Mamba | Yes | Yes | Conda-forge packages via micromamba. |
| Brew | No | No | Homebrew. Pre-built bottles. |
| Nix | Yes | Yes | Nix packages. |
| Docker | Yes | No | Alternative "system" inside a container image. See §6. |

PMs fall into two categories:

- **Base PMs** (System, Docker) provide a base layer of dependencies. The user selects exactly one base PM: either System (the host) or a Docker profile. System is the default when no Docker profile is chosen.
- **Installable PMs** (Spack, Mamba, Nix, Brew) install individual packages into isolated environments on top of the base PM. The user selects at most one installable PM. They are pinnable and upgradeable.

A project's PM configuration is therefore a pair: **(base PM, installable PM)**. For example: (System, Spack), (Docker/ubuntu2404-gcc, Spack), (Docker/fedora42-python, None). The base PM provides what it can; the installable PM fills the gaps. If the base PM covers everything, no installable PM is needed.

Brew is a special case: it installs packages but does not create isolated environments, so it is neither pinnable nor upgradeable through version-discovery. It acts as a supplementary source, similar to System.

Docker deserves further explanation. Unlike installable PMs that add packages alongside the host, Docker provides an entire environment image that *replaces* System as the base PM. Everything pre-installed in the image becomes the base layer from version-discovery's perspective. When Docker is selected as the base PM, deps come either from the image or from the chosen installable PM layered on top (see §6.4) — the same composition model as System + installable PM, just with a different base. Docker is non-upgradeable: changing versions in the base layer means rebuilding the image (see §7.4).

### 2.3 Single-PM constraint

The user selects exactly one base PM and at most one installable PM. There is no constraint between base and installable — they always compose. The constraint is that at most one installable PM is active: all installable deps must come from the same PM. If the chosen installable PM can't provide a dep and the base PM can't either, that's a conflict the user must resolve.

### 2.4 Sessions

The engine is stateful within a session. It tracks which PM is pinned, what version was selected for each dep, which features are enabled, and which PMs are viable. Every mutation (changing a dep's source, toggling a feature, pinning a PM) triggers recomputation of viability and conflicts.

### 2.5 Environment sanitization

The System backend must detect what the **host OS itself** provides — not what happens to be on `$PATH` because the user activated a Spack environment, a Conda env, a Nix shell, or a Mise session before launching version-discovery. If the engine naively probes the caller's `$PATH`, a dependency provided by an activated installable PM would be misattributed to System, leading to incorrect viability calculations and conflicts that only surface later when the PM environment is not active.

The engine must therefore probe for System dependencies in a **sanitized environment**: a subprocess whose `PATH` and related variables have been scrubbed of contributions from known installable PMs. The sanitization procedure:

1. **Detect active PM environments** — check for well-known markers: `SPACK_ENV`, `SPACK_ROOT` in `PATH`; `CONDA_PREFIX`, `CONDA_DEFAULT_ENV`; `IN_NIX_SHELL`, Nix store paths in `PATH`; `MISE_*` variables, Mise shim directories; Homebrew Cellar paths (`/opt/homebrew`, `/home/linuxbrew`). The registry of known markers should be extensible.

2. **Construct a clean `PATH`** — remove all path segments attributable to detected PMs. Also strip or unset PM-specific environment variables (`CONDA_PREFIX`, `SPACK_ENV`, `NIX_PATH`, `MISE_DATA_DIR`, etc.) that could influence tool resolution.

3. **Probe in a sanitized subprocess** — run all System version-detection commands (the probe commands from the Dependency Registry) inside a subprocess that inherits the sanitized environment. This ensures that `python3 --version` finds the OS python, not the one from an active Conda env.

4. **Report what was stripped** — the engine should record which PM environments were detected-and-stripped, so callers (including the TUI) can inform the user: "Detected active Spack environment; System probes ran in a clean environment."

This approach is more reliable than attempting to deactivate PM environments in the running shell, because:

- Not all PMs have reliable non-interactive deactivation commands.
- The caller's shell state is left untouched.
- Subprocess-based probing is deterministic and testable.

Brew is a special case: it does not use environment activation in the way Spack/Mamba/Nix do, but it does add paths to `PATH` (e.g. `/opt/homebrew/bin`). Whether to strip Brew paths from System probes is a policy decision: since Brew-installed packages are persistent (not session-scoped), they arguably *are* part of the system baseline. The engine should strip Brew paths by default but allow this to be configurable.

## 3. Dependency Registry

### 3.1 The problem it solves

The same information about a dependency — what each PM calls it, how to read its version, how to normalize quirky version strings — is needed by every PM backend, by Docker probing, and by script generation. Without a single source of truth, this information gets duplicated and drifts.

### 3.2 What the registry contains

The registry is a database of every dependency the system knows about. For each dependency it records:

1. **Canonical name** and any aliases (e.g. "python" has alias "python3"; "java" has aliases "openjdk", "jdk").

2. **PM name mapping** — if a PM calls this dependency differently we need to know how. For example, python is "python" in Spack, "python@3" in Brew, "python" in Mamba, "python3" in Nix. If a PM can't provide the dep at all, that's recorded too.

3. **How to detect the installed version** — executable dependencies are detected by running a command (e.g. `python3 --version`) and parsing the output with a regex. For the System backend, these commands run in a sanitized subprocess (§2.5). Libraries are detected via `pkg-config --modversion <module>`, a `*-config --version` script, or by scanning `ldconfig`. Some tools print version info to stderr instead of stdout; some have versioned binary names (gcc-14, python3.12). All of this is captured.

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

An installable PM is "viable" if, between it and the base PM, all required dependencies can be satisfied. The engine computes viability for every detected installable PM and updates it whenever the user changes anything.

### 4.2 Auto-select (headless mode)

For CI and non-interactive use, the engine runs an auto-selection algorithm:

1. Exclude non-pinnable PMs (not reproducible across machines).
2. Select a base PM: Docker (if a profile is provided) or System. If the template favors a particular base, use it.
3. Select an installable PM. If the template states a preference, try it first; otherwise default order is Spack → Nix. If the base PM covers all deps, no installable PM is needed.
4. Remove versions that don't satisfy constraints.
5. If Docker is a base and the Docker-provided version satisfies constraints, select it and skip the installable PM step.
6. Select the highest version of the given installed dependency.
7. If missing, select the highest version of the downloaded dependency.
8. If missing, select the highest version available.
9. Fail with a clear error listing what's unsatisfied if no PM works.

### 4.3 Version constraints

Constraints use pip/semver-style syntax: `>=3.12`, `<3.14`, `>=3.12,<3.14`, `==3.12.5`, `~=3.12.0`, `^3.12`. They are evaluated against normalized version tuples.

## 5. Output

The engine produces two output formats:

- **Shell** — space-separated `key=value` pairs for consumption by shell scripts and cookiecutter. Includes version, source PM, and filesystem prefix for each dep, plus which PM was chosen overall.
- **JSON** — structured equivalent of the shell format.

## 6. Docker as a base package manager

Docker provides a complete environment image that acts as an alternative base PM, replacing System. Instead of the host's packages, the container's pre-installed packages become the base layer. Like System, Docker composes with any installable PM.

### 6.1 Template-supplied Dockerfiles

A template can ship one or more Dockerfiles, each targeting a different distro or base image (e.g. Ubuntu 24.04, Fedora 41, Alpine). These are declared in the template metadata.

### 6.2 Probing

Probing is a **one-time, development-time procedure**. A template developer runs the prober when adding or updating a Dockerfile in the Cookiecutters repository. The resulting probe manifest (a JSON file) is committed to the repo alongside the Dockerfile and reused by all consumers — end users never need to run the prober themselves. Thanks to the information extracted during probing, version-discovery does not need to instantiate containers or run commands inside them at runtime; it can simply read the probe manifest to know which deps and versions the image provides. This makes Docker profiles fast and seamless for end users.

Because probing is only needed by template maintainers, the probing functionality is optional. It may be packaged as an "extra" (e.g. `pip install version-discovery[docker-probe]`) so that typical users do not pull in Docker-related dependencies.

The prober does the following for each Dockerfile:

1. Builds or pulls the image.
2. Starts a container.
3. Runs the version-detection logic from the Dependency Registry inside the container — the same probe commands and parse patterns used on the host. This is the key integration point that makes the registry valuable: one definition of "how to detect python's version" works everywhere.
4. Produces the probe manifest listing which deps were found, their versions and paths, and which deps are missing.
5. Computes and records a **checksum of the Dockerfile** in the probe manifest. At runtime, the engine compares the stored checksum against the current Dockerfile. If they differ, the engine refuses to use the stale probe manifest and reports that re-probing is required. This prevents silently using dependency data from a Dockerfile that has been modified since the last probe.

Providing versions of dependencies installed inside Docker profiles is part of version-discovery's responsibility — the same as providing versions of System-installed dependencies. The probe manifest is the mechanism; the engine must be able to answer "what version of python does docker:ubuntu2404-gcc provide?" just as it answers "what version of python does System provide?".

### 6.3 Standalone mode

A Docker profile is usable standalone if it provides every dependency the template needs — no installable PM required. The PM pair is (Docker, None).

### 6.4 Composed mode

When a Docker profile is missing some deps, an installable PM (e.g. Spack) fills the gaps — the PM pair is (Docker, Spack). This composition can be realized by layering a second Dockerfile on top of the base image.

The workflow:

1. Build the base image, probe it, find what's missing.
2. Run version-discovery as if run inside the container. The base-image packages appear as System (because they are the system inside the container). Version-discovery selects an installable PM for the missing deps. Don't instantiate the containers.
3. Generate a composed Dockerfile that installs the PM and the missing deps on top of the base.
4. Re-probe the composed image to confirm everything is satisfied.

Dockerfiles are composable (`FROM base AS composed`), so this layering is straightforward.

### 6.5 Multi-profile selection

When multiple Docker profiles are viable, prefer the one with the fewest missing deps (least composition needed), then the template's preferred distro, then the smallest image size.

## 7. Script generation

Version-discovery can generate shell scripts for four purposes. Except for dependency upgrades, these scripts are idempotent, use bash, and should pass shellcheck.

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

Generate a sourceable script that puts the PM's installed packages on the user's `PATH`. For Spack this means activating the Spack environment; for Mamba, activating the conda environment; for Brew, prepending Cellar paths; for Docker, exec-ing into the container.

### 7.4 Dependency upgrades

Over the lifetime of a project, dependencies inevitably need upgrading (or occasionally downgrading). Version-discovery must support this for pinned dependencies managed by upgradeable PMs (Spack, Mamba, Nix). System and Brew dependencies are outside version-discovery's control.

For projects provisioned with Docker as the base PM, upgrading individual deps in the image is not possible — the image must be rebuilt. However, template authors may publish updated Docker profiles over time (e.g. a new `ubuntu2604-gcc` Dockerfile with newer base packages). The upgrade workflow must allow the user to switch to a newer Docker profile, re-evaluate which deps the new base provides, and adjust the installable PM selections accordingly. This is the Docker equivalent of upgrading.

Upgrading is **not a script-only operation**. Choosing which version to upgrade to requires constraint evaluation, compatibility checking, and potentially resolving conflicts with other pinned deps. Therefore, upgrade workflows require version-discovery to be installed — they cannot be performed by a standalone generated script.

The upgrade workflow produces changes to the project's setup scripts and configuration files (the same ones created during initial scaffolding — see §8). The user does not run a separate upgrade script; instead, the next invocation of the project's normal setup command (e.g. `just setup`) picks up the changed version targets and installs them.

The engine must expose an API that lets callers query upgrade/downgrade candidates for a dep under the current pinning, and apply a chosen version change by updating the persisted project configuration.

## 8. Template metadata

The template metadata file (TOML) is the primary input to version-discovery. It declares:

- Template name and description.
- Dependencies with version constraints, required/optional flag, and PM-specific build options (e.g. Spack variants).
- Feature toggles that gate optional dependency groups.
- Which PMs the template supports and prefers.
- Docker profile declarations (Dockerfiles, base images, augmentation policy).
- Spack mirror URLs for binary cache configuration.
- Whether to generate install/activate scripts, and where to put them.

Additionally, the scaffolded project must include a **version-discovery state file** that records the selections made during initial setup (pinned PM, selected versions, enabled features). This file is consumed by the upgrade workflow (§7.4).

## 9. CLI

The CLI is a thin wrapper around the engine. Key subcommands:

- **select** — auto-select versions for a template, print results.
- **query** — show available versions for a single tool across all PMs.
- **check** — exit 0/1 depending on whether a requirement is satisfiable.
- **backends** — list detected PMs and their status.
- **probe** — run the registry's version probe for a single tool (useful for debugging and Docker probing).
- **registry** — dump the built-in dependency registry in TOML or JSON.
- **generate install-pm / install-deps / activate / all** — produce shell scripts (§7).
- **upgrade** — query available upgrade/downgrade candidates for a pinned dep, or apply a version change and regenerate scripts (§7.4).
- **docker-probe** — build Docker profiles and produce the probe manifest (§6.2). Template-developer tool; part of the optional `docker-probe` extra.

## 10. Error handling

- If a PM backend fails to query, warn and continue with others.
- If no PM can satisfy all deps, report a **structured breakdown** of what each PM can and cannot provide — which PM was tried, what constraint failed, what versions were available. The engine supplies machine-readable facts; formulating human-readable messages is the caller's (TUI or CLI) responsibility.
- Conflicts (deps unsatisfiable under the current pinning) are recorded as structured data for the caller to present — the engine does not produce English-language explanations beyond error codes and factual fields.
- Auto-select returns a structured error listing every unsatisfied dep with the same factual detail.
- If a Docker probe manifest's Dockerfile checksum does not match the current Dockerfile, the engine refuses to use it and reports a "stale probe manifest" error with the affected profile name.

## 11. Caching

PM queries can be slow (especially remote catalogs). Results are cached in memory for the lifetime of a session. No disk persistence between runs, though individual backends may implement their own caching (e.g. Spack's package database).

## 12. Technology constraints

- Must expose a clean in-process API (library, not just CLI) so frontends can import it directly.
- No sudo required.
- Linux only.

## 13. Quality requirements

- Queries should be non-blocking where possible so frontends can show partial results while slower backends load.
- Every backend, the constraint parser, the selection algorithm, the output formatters, the registry probes, the script generators, and the upgrade workflow must have unit tests.
- The environment sanitization logic (§2.5) must have tests that verify PM-contributed paths and variables are correctly stripped, and that System probes in a sanitized environment do not see PM-managed dependencies.
- Integration tests should exercise the CLI end-to-end with a sample template configurations.
- A mock PM backend must exist for testing engine logic without real PMs.
- Generated scripts must pass shellcheck.
