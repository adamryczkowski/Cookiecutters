# TUI — Product Requirements

Status: DRAFT v1
Date: 2026-04-07

## What this document is

A high-level description of *what* the TUI does and *why*, written for a talented development team that will decide every internal design detail. This document intentionally omits everything that is not visible: data structures, class hierarchies, file layouts, API signatures and even some project architecture decisions.

The TUI is one of several consumers of the version-discovery library (see *version-discovery-requirements-v4*). This document assumes that library is built and available as an in-process API.

## 1. Purpose

The TUI is the **primary interactive interface** for template-based project scaffolding. It is the only user-facing application in the system — the version-discovery engine and the scaffolding pipeline are libraries and scripts that the TUI orchestrates.

Its job is to collect three categories of input from the user:

1. **Template options** — feature toggles declared by the template.
2. **Dependency versions and sources** — which version of each dependency to use and where it comes from (the base PM, auto, or a specific installable PM).
3. **Package manager selection** — which base PM provides the environment and which single installable PM (if any) fills the gaps.

The TUI drives a version-discovery session, presenting the engine's state in a way that makes viability, conflicts, and trade-offs immediately visible. When the user confirms, it produces a machine-readable output that the scaffolding pipeline consumes.

## 2. Relationship to other components

```
┌──────────┐     ┌──────────────────┐     ┌───────────────────┐
│ Template │────▶│version-discovery │────▶│  Scaffolding      │
│ metadata │     │library (engine)  │     │  pipeline         │
└──────────┘     └────────┬─────────┘     └───────────────────┘
                          │  in-process API
                     ┌────┴────┐
                     │   TUI   │
                     └─────────┘
```

- The **TUI** imports the version-discovery library directly — no IPC, no subprocess calls. It creates a session, reacts to state changes, and reads computed results.
- The **scaffolding pipeline** invokes the TUI as a subprocess and consumes its stdout output. It then feeds the output into the template engine to produce a generated project.
- The **headless CLI** (part of version-discovery) is a separate code path that shares the same engine but has no TUI; it is not covered here.

## 3. The two-tier PM model

Package managers fall into two tiers, and the TUI must make this distinction visible and intuitive.

### 3.1 Base PMs

Base PMs provide the foundational layer of dependencies. The user selects **exactly one**:

- **System** — the host OS's own packages. Always available. The version-discovery engine probes for System dependencies in a sanitized environment that strips contributions from any active installable PM (see version-discovery-requirements-v4 §2.5), so the results reflect what the OS itself provides, not what a currently activated Spack/Mamba/Nix/Mise session happens to offer.
- **Docker profiles** — container images that replace the host as the base environment. Each Docker profile the template ships is a separate choice (e.g. "ubuntu2404-gcc", "fedora42-python"). Only available when Docker is installed and the template provides profiles.

System is the default. Selecting a Docker profile replaces System entirely — the image's pre-installed packages become the base layer.

### 3.2 Installable PMs

Installable PMs layer on top of the base PM to fill gaps. The user selects **at most one**:

- **Spack**, **Mamba**, **Nix** — pinnable, upgradeable, create isolated environments.
- **Brew** — installs packages but cannot pin versions; acts as a supplementary source.

If the base PM already satisfies all dependencies, no installable PM is needed.

### 3.3 The PM pair

A project's PM configuration is always a pair: **(base PM, installable PM)**. Examples: (System, Spack), (Docker/ubuntu2404-gcc, Mamba), (System, None). The base PM provides what it can; the installable PM fills the rest. The TUI must present both choices clearly and show how they compose.

## 4. Screens and layout

The TUI has one main screen and one modal pop-up. There is no multi-screen navigation, no wizards, no separate pages. Everything the user needs is visible or one keypress away.

### 4.1 Main screen

The main screen is divided into two panels, arranged either side-by-side (if terminal width permits) or as two tabs.

#### Panel A — Template info and options

At the top of Panel A, a read-only summary of the template: its name, a short description, whether it ships Docker profiles, and any other template-level properties that help the user understand what they are configuring. This summary is always visible, even for templates with no feature toggles.

Below the summary, a list of the template's feature toggles as declared in the template metadata. Each toggle is either boolean (on/off) or a choice from a short list. Changing a toggle may add or remove dependencies (e.g. enabling "docs" adds plantuml and texlive). When a toggle changes, the dependency list in Panel B updates immediately.

If the template declares no feature toggles, Panel A shows only the template summary.

#### Panel B — Dependencies and PM selection

Panel B is the heart of the TUI. It is subdivided into four vertically stacked sections:

- **B-top: Quick presets** (§4.3)
- **B-middle: Dependency list** (§4.4)
- **B-base: Base PM selector** (§4.5)
- **B-install: Installable PM selector** (§4.6)

The two PM selectors occupy the bottom of Panel B, stacked vertically, with the base PM selector above the installable PM selector. This top-to-bottom arrangement mirrors the conceptual layering: base first, installable on top.

### 4.2 Action bar and status bar

The bottom edge of the main screen has two fixed elements, always visible regardless of scroll position:

**Action bar** — contains two buttons:

- **Apply** — commits the current selections and exits the TUI with output. Disabled (grayed out) whenever the configuration has blocking errors or the engine is still loading information required to determine whether the configuration is valid. Keyboard shortcut: e.g. Ctrl+Enter.
- **Cancel** — exits the TUI without producing output (non-zero exit code). Keyboard shortcut: Esc when no modal pop-up is open.

These are the only two **normal** ways to leave the TUI. Abrupt termination such as terminal close or process interrupt is outside the TUI UX contract. If a modal pop-up is open, Escape closes the pop-up first rather than cancelling the whole session.

**Status bar** — a single line immediately above the action bar that shows the most important piece of contextual information:

- When everything is valid: a brief summary of the current configuration (e.g. "System + Spack · 5 deps resolved · ready to apply").
- When there are blocking errors: the highest-priority error in a contrasting color (e.g. "✗ cmake: no PM can provide >=3.28 — open to resolve"). If multiple errors exist, the status bar cycles through them or shows a count with the first one (e.g. "✗ 2 conflicts — cmake, ninja").
- When there are warnings but no errors: the warning count and first warning (e.g. "⚠ python 3.11.2 on system does not satisfy >=3.12").
- During loading: a progress indicator (e.g. "Loading Spack catalog…").

The status bar is purely informational — it does not accept input. Its role is to ensure the user always knows whether they can Apply and, if not, why. The status bar shows the highest-priority global state; inline messages in the dependency list and PM selectors provide the local details for a specific dependency or selector.

### 4.3 Quick presets (B-top)

Three actions, available as buttons or keyboard shortcuts:

| Preset | Effect |
|--------|--------|
| **Detect** (default) | For each dependency, check whether the currently selected base PM already provides a satisfying version. If yes, mark it "base". If no, mark it "auto". |
| **All base** | Mark every dependency as provided by the base PM, regardless of whether it is actually present. Useful when the user knows the target environment has everything. |
| **All auto** | Mark every dependency as "auto", deferring all decisions to the engine. |

"Detect" is applied automatically when the TUI opens and re-applied whenever the user changes the base PM, giving the user a sensible starting point that reflects the chosen base environment.

### 4.4 Dependency list (B-middle)

A flat, scrollable list showing every dependency required by the template given the currently enabled features. Each row displays:

- **Dependency name** (canonical name from the registry).
- **Resolved version** — the version that will be used, as currently determined by the engine.
- **Source** — where the version comes from: the base PM name (e.g. "system", "docker:ubuntu2404-gcc"), "auto", or a specific installable PM name.
- **PM availability indicators** — small icons or glyphs showing which PMs *can* provide this dependency. This includes both the base PM and each installable PM. If multiple can, multiple indicators appear. This gives the user an at-a-glance view of their options without opening the pop-up.

Dependencies that have a conflict (e.g. the pinned installable PM cannot provide them and the base PM doesn't have them either) are visually distinguished — color, icon, or both. The user must resolve these before confirming.

If the engine detected and stripped active PM environments during System probing (see version-discovery-requirements-v4 §2.5), the TUI should display a brief informational notice (e.g. "Active Spack environment detected and excluded from System probes"). This helps the user understand why a dependency they can see on their command line does not appear as "system-provided".

Pressing Enter on a dependency row opens the version pop-up (§5).

### 4.5 Base PM selector (B-base)

A single-select list where the user explicitly chooses the base environment. This is not auto-computed — it is a deliberate user decision.

The list always contains:

- **System** (selected by default).
- One entry for each Docker profile the template provides, if Docker is installed (e.g. "Docker: ubuntu2404-gcc", "Docker: fedora42-python").

The list is hidden if the template has no Docker profiles.
Otherwise, if Docker is not installed, the selector is non-interactive, but it remains visible so the user can still see what other Docker bases would be available. Both reasons of why the base PM selector is non-interactive should be explained in the summary tab. An information if no profiles exists, otherwise a warning Docker is not installed on the system.

When the user changes the base PM:

1. The dependency list re-evaluates: deps that the new base provides are marked differently from those it doesn't. The "Detect" preset is re-applied automatically.
2. The installable PM selector recomputes viability against the new base.
3. Any hard-pinned installable PM versions remain pinned (if still viable), but the user is warned if conflicts arise. One source of conflicts is when the new base PM fails to provide a dependency that the pinned installable PM is also unable to satisfy, leaving no way to resolve it. The TUI surfaces this immediately by flagging the dependency item in the list and by showing the highest-priority failure in the status bar.

### 4.6 Installable PM selector (B-install)

Shows which installable PMs can satisfy all remaining dependencies (those not covered by the base PM) and lets the user choose one. The engine computes viability; the TUI renders it.

The possible states:

| State | What is shown |
|-------|---------------|
| No installable PM needed | "None needed — all deps satisfied by base" is shown. Non-interactive. |
| Multiple PMs viable, none pinned | All viable PMs listed, plus a "Not decided yet" option (selected by default). |
| Exactly one PM viable | That PM is shown and pre-selected. The list is non-interactive. |
| An installable PM is pinned | Only the pinned PM is shown. The list is non-interactive until the user un-pins. |
| No PM viable | An error state. The list shows a diagnostic explaining which deps cannot be satisfied and why. |

Selecting a PM here is a "soft pin" — it constrains the engine to resolve all auto-assigned deps through this PM, but does not assign specific versions to individual deps. The user can change their selection freely until they hard-pin a specific version via the pop-up (§5.5).

## 5. Version pop-up

Activated by pressing Enter on any dependency in B-middle. This is a modal overlay with one tab per available source. The user's task is to **select** exactly one tab (committing to that source) and, within it, optionally refine the version.

### 5.1 Tab structure

Every pop-up has at least two tabs:

- **Auto** — always present.
- **Base** — always present. Labeled with the currently selected base PM name (e.g. "System" or "Docker: ubuntu2404-gcc").

Plus one tab for each installed installable PM that can provide at least one version of this dependency.

### 5.2 Critical UX: selecting vs. viewing

The most important UX constraint: **selecting a tab (committing to it as the source) must be a distinct action from viewing it**. The user must be able to browse all tabs — inspect what each PM offers — without accidentally changing their selection.

Possible implementations (for the development team to choose):

- A radio button or exclusive checkbox at the top of each tab panel; switching tabs for viewing does not toggle it.
- A dedicated "Use this source" button on each tab that is separate from tab navigation.
- Visual styling that makes the committed tab unmistakably distinct from the merely-viewed tab (e.g. a filled dot vs. an outlined dot in the tab header).

The committed tab is highlighted in the tab bar at all times, regardless of which tab the user is currently viewing.

### 5.3 Auto tab

Lets the engine decide which installable PM provides this dependency. The user can optionally set a minimum version, a maximum version, or both. These override the template's default constraints for this specific dependency within this session. The engine picks the best available version from any viable installable PM. The UI must make it visible that user overrides are in effect.

Pre-selected by default for dependencies not found in the base PM.

### 5.4 Base tab

Declares that this dependency should come from the base PM. Shows two sub-options:

- **"If missing, install from installable PM automatically"** — the scaffolded project's setup script will install this dependency from the chosen installable PM if the base environment doesn't have it. Grayed out if no installable PM is selected yet.
- **"If missing, raise an error"** — the scaffolded project refuses to proceed without this dependency.

Pre-selected by default for dependencies that are detected in the base PM.

This tab shows the currently detected version in the base PM (if any) and whether it satisfies the template's constraints. If it does not, a warning is displayed. For Docker profiles, the detected version comes from the probe manifest, not a live query.

### 5.5 Installable PM tabs

One tab for each installed installable PM that can provide this dependency. Each tab shows:

- A scrollable list of all versions available from this PM.
- For each version: whether it is already downloaded/cached/built locally.
- For each version: whether it satisfies the template's version constraints (unsatisfying versions are dimmed or annotated).

Selecting a specific version on an installable PM tab does two things:

1. Pins this dependency to come from this PM at this version.
2. **Pins the installable PM globally** — all other dependencies that were on "auto" will now be resolved through this PM. Dependencies assigned to the base PM remain there.

### 5.6 Cascading effects of pinning an installable PM

When the user pins an installable PM (either via a PM tab in the pop-up or via B-install):

- The installable PM selector (B-install) updates to show only the pinned PM.
- Other dependencies' pop-ups still show tabs for other installable PMs, but those tabs are **view-only** (grayed out, selection disabled). The user can see what other PMs offer but cannot commit to them.
- Dependencies that the pinned installable PM cannot provide and that the base PM doesn't have either are flagged as conflicts in B-middle. The user must either:
  - Switch them to "base" (and accept the fallback or error behavior), or
  - Un-pin the installable PM and choose a different one.

### 5.7 Un-pinning the installable PM

Un-pinning requires *all* of the following:

1. Every dependency's source is set to "auto" or "base" (no dep explicitly assigned to an installable PM).
2. The installable PM selector (B-install) is set to "Not decided yet".

When un-pinned, the engine recomputes viability for all installable PMs, and the full set of viable options reappears in B-install. All installable PM tabs in pop-ups become selectable again.

Note: changing the base PM in B-base does **not** un-pin the installable PM. The two selections are independent. However, changing the base PM may cause new conflicts if the installable PM can no longer cover the gaps, which the user must then resolve.

## 6. Confirmation and output

### 6.1 Confirming

The user confirms selections via the **Apply** button in the action bar (§4.2) or its keyboard shortcut. Confirmation is blocked if:

- Any required dependency has an unresolved conflict.
- The base PM is a Docker profile but Docker is not available.

The Apply button is visibly disabled whenever any blocking condition exists; the status bar (§4.2) shows why.

Before confirming, an optional summary view shows the final selections: base PM, installable PM, per-dep version and source, enabled features. This is a read-only review, not an additional editing step.

### 6.2 Cancellation

The user can quit the TUI at any time via the **Cancel** button in the action bar (§4.2) or its keyboard shortcut when no modal pop-up is open (e.g. Esc). If a modal pop-up is open, Escape closes that pop-up first. Cancellation produces no output and signals failure to the calling pipeline (non-zero exit code).

### 6.3 Output format

On confirmation, the TUI writes its output to stdout in the format consumed by the scaffolding pipeline:

- **Shell format** (default): space-separated `key=value` pairs. Example:
  ```
  _base_pm=system _install_pm=spack _python_version=3.12.7 _python_source=system _gcc_version=15.1.0 _gcc_source=spack _gcc_external_prefix=/home/user/.spack/opt/...
  ```
- **JSON format** (via a flag): structured equivalent.

The output includes:

- The base PM identifier ("system" or "docker:\<profile\>").
- The installable PM identifier (or "none").
- Per-dependency: version, source PM, and filesystem prefix (if PM-managed).
- Per-dependency: whether it's required or optional, for downstream consumption.
- Feature toggle values.

All TUI diagnostic output (progress, warnings, prompts) goes to stderr so it doesn't contaminate the machine-readable stdout.

## 7. Responsiveness and progressive loading

PM catalog queries can be slow (seconds for remote Spack queries, sub-second for Brew). The TUI must remain responsive during loading:

- The dependency list renders immediately with whatever information is available. Base PM detection (system probes or reading Docker probe manifests) is fast and completes first.
- Installable PM availability indicators appear incrementally as each backend finishes loading.
- The installable PM selector in B-install updates as viability is recomputed.
- The status bar shows loading progress while data is incomplete, and the Apply button remains disabled until the engine has enough information to decide whether the current configuration is valid.
- Version lists in pop-ups load on demand (when the user opens an installable PM tab for a specific dependency), with a spinner or progress indicator.
- The user can interact with already-loaded data while other backends are still querying. They are never blocked from browsing Panel A, scrolling B-middle, choosing a base PM, or opening pop-ups for deps whose data has arrived.

## 8. Keyboard-driven interaction

The TUI must be fully operable via keyboard. Mouse support is a bonus but not required. Key areas:

- Arrow keys (or vim-style hjkl) for navigation within lists and between panels.
- Tab/Shift+Tab for cycling between Panel A, B-top, B-middle, B-base, B-install, and the action bar.
- Enter to open the version pop-up; Escape to close it (or cancel if no pop-up is open).
- Shortcut keys for Apply and Cancel (§4.2).
- Shortcut keys for the three quick presets.
- Within the version pop-up: left/right (or number keys) to switch viewed tabs; a distinct key to commit to the currently viewed tab.

A keyboard shortcut reference should be accessible from within the TUI (e.g. `?` key).

## 9. Planning vs. upgrading mode

The TUI operates in two modes that share the same screen, layout, and pop-ups. The difference is what is mutable.

### 9.1 Planning mode (no state file)

When launched without a state file, the TUI starts in **planning mode**. Everything is open: the user can choose any base PM, any installable PM, toggle features, and pin any version. This is the initial scaffolding workflow.

### 9.2 Upgrading mode (state file provided)

When launched with an existing state file, the TUI starts in **upgrading mode**. It pre-populates all fields from the saved state and applies the following constraints:

**What is locked:**

- **Installable PM selection is locked.** The engine does not load installable PM backends other than the one already recorded in the state file. The installable PM selector (B-install) shows only the pinned PM and is non-interactive. If the state file records no installable PM, none are loaded and B-install shows "None". This eliminates the possibility of changing installable PMs during an upgrade — the user must re-scaffold to switch PMs.
- **System as base PM is locked.** If the state file records System as the base PM, the base PM selector (B-base) is non-interactive. System cannot be changed to Docker or vice versa during an upgrade.

**What is mutable:**

- **Docker profile switching is allowed.** If the state file records a Docker profile as the base PM, the user may switch to a different Docker profile (e.g. upgrading from `ubuntu2404-gcc` to `ubuntu2604-gcc`). The base PM selector shows all available Docker profiles and allows selection among them. Switching to System is not allowed.
- **Dependency versions can be changed** within the pinned installable PM. The pop-up tabs show available versions (including newer ones not yet installed) from the locked installable PM. The base tab reflects the current base PM's detected versions.
- **Feature toggles cannot be changed**.

**Visual treatment:**

- Dependencies that have **no opportunity for change** (only one version available, no alternative source, no newer/older versions) are **disabled** in the dependency list — visually dimmed and not selectable. Pressing Enter on them does nothing.
- Dependencies that **do have options** (upgrades, downgrades, or source changes within the locked PM) are **highlighted** to draw the user's attention to actionable items. However, dependencies that allow upgrades are highlighted more prominently.
- The status bar indicates upgrading mode (e.g. "Upgrading · Spack · 2 of 7 deps have newer versions available").

### 9.3 Shared behavior

On confirmation in either mode, the TUI produces the same output format (§6.3). The scaffolding pipeline uses it to regenerate setup scripts and configuration files. The version-discovery engine's upgrade API feeds into the installable PM tabs, showing available upgrade/downgrade candidates for each pinned dep.

## 10. Requested additions to version-discovery

The TUI requires the following capabilities from the version-discovery library. Most are implied by the v4 requirements but are called out here for clarity:

1. **Incremental loading notifications** — the engine should support a callback or event mechanism that notifies the TUI when an installable PM backend finishes loading, so the UI can update progressively. If the engine only supports synchronous queries, the TUI will need to run them in background threads, but a first-class async/event API is strongly preferred.

2. **Per-dependency base PM detection result** — the engine should expose not just whether a dependency is satisfied by the base PM, but what version was found (if any), so the TUI can display it in the Base tab.

3. **Conflict details** — when a dependency is in conflict, the engine should provide **structured data** (which PM was tried, what constraint failed, what versions were available) — not human-readable messages. Formulating English-language explanations is the TUI's responsibility; the engine supplies the facts.

4. **Installable PM viability with reasons** — when an installable PM is non-viable, the engine should say why (which deps it can't satisfy, given the current base PM). The TUI can then show this as a tooltip or inline diagnostic in B-install.

5. **Soft-pin vs. hard-pin distinction** — the engine should distinguish between "the user selected this installable PM in B-install" (soft pin — engine resolves individual versions) and "the user pinned a specific version from a specific PM for a specific dep" (hard pin — version is locked). This distinction affects what the TUI shows as mutable vs. locked.

6. **State file round-tripping** — the engine must be able to load a previously saved state file and reconstruct a session from it, so the TUI can support the upgrade workflow (§9). The state file must record both the base PM and installable PM selections.

7. **Base PM change recomputation** — when the base PM changes, the engine must recompute all dependency satisfaction against the new base, update installable PM viability, and report any new conflicts. This must be fast enough to feel interactive.

8. **Sanitization report** — after System probing, the engine must report which PM environments were detected and stripped (§2.5 of version-discovery-requirements-v4), so the TUI can display an informational notice to the user.

## 11. Error presentation

Errors fall into two categories:

- **Blocking errors** (prevent confirmation): unresolved conflicts, no viable installable PM when one is needed, Docker profile selected but Docker unavailable (can happen during upgrade). Displayed inline in the dependency list and/or PM selectors with clear explanation. The confirm action is disabled.
- **Warnings** (informational): e.g. installable PM query failed for one backend but others succeeded. Displayed as annotations, never blocking.

The TUI never silently swallows errors. If an installable PM backend fails to query, the dependency list shows that PM's indicator as unavailable with a note.

## 12. Technology constraints

- Must run in a fully-featured terminal emulator such as https://github.com/kovidgoyal/kitty
- Python is the implementation language (consistent with version-discovery being a Python library; in-process import avoids IPC complexity).
- A modern Python TUI framework (Textual is the current recommendation; the team may choose otherwise if justified).
- Linux only.
- No sudo required.
- Must work over SSH (no assumptions about local display or mouse).

## 13. Quality requirements

- Startup to interactive must be under 2 seconds on a warm system (PM binaries cached, no first-time setup).
- All user actions (toggle, navigate, open pop-up) must feel instantaneous (<100ms visual feedback).
- The TUI must handle terminal resize gracefully.
- Screen-reader accessibility is a non-goal for v1 but the design should not preclude it.
- Unit tests for all view-model logic (state transitions, conflict detection display, preset application, base PM switching).
- Integration tests that drive the TUI programmatically using a version-discovery mock PM and mock template. Verifies every visible output.
- No TUI output should be written to stdout except the final confirmed selections.
