# TUI — Product Requirements

Status: DRAFT v1
Date: 2026-04-07

## What this document is

A high-level description of *what* the TUI does and *why*, written for a talented development team that will decide every internal design detail. This document intentionally omits everything that is not visible: data structures, class hierarchies, file layouts, API signatures and even some project architecture decisions.

The TUI is one of several consumers of the version-discovery library (see *version-discovery-requirements-v4*). This document assumes that library is built and available as an in-process API.

## 1. Purpose

The TUI is the **primary interactive interface** for template-based project scaffolding in the Cookiecutters framework. It replaces what was previously a mix of shell prompts and ad-hoc version selection scripts with a single, coherent terminal application.

Its job is to collect three categories of input from the user:

1. **Template options** — feature toggles declared by the template.
2. **Dependency versions and sources** — which version of each tool to use and where it comes from (system, auto, or a specific PM).
3. **Package manager selection** — which single installable PM (if any) manages the non-system dependencies.

The TUI drives a version-discovery session, presenting the engine's state in a way that makes viability, conflicts, and trade-offs immediately visible. When the user confirms, it hands the selections to the scaffolding pipeline.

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
- The **scaffolding pipeline** (justfile recipes, cookiecutter) invokes the TUI as a subprocess and consumes its stdout output.
- The **headless CLI** (part of version-discovery) is a separate code path that shares the same engine but has no TUI; it is not covered here.

## 3. Screens and layout

The TUI has one main screen and one modal pop-up. There is no multi-screen navigation, no wizards, no separate pages. Everything the user needs is visible or one keypress away.

### 3.1 Main screen

The main screen is divided into two panels, arranged either side-by-side (if terminal width permits) or as two tabs.

#### Panel A — Template options

A list of the template's feature toggles as declared in the template metadata. Each toggle is either boolean (on/off) or a choice from a short list. Changing a toggle may add or remove dependencies (e.g. enabling "docs" adds plantuml and texlive). When a toggle changes, the dependency list in Panel B updates immediately.

Panel A is empty (or hidden) for templates that declare no feature toggles.

#### Panel B — Dependencies and PM selection

Panel B is the heart of the TUI. It is subdivided into three vertically stacked sections:

- **B-top: Quick presets** (§3.2)
- **B-middle: Dependency list** (§3.3)
- **B-bottom: PM selector** (§3.4)

### 3.2 Quick presets (B-top)

Three actions, available as buttons or keyboard shortcuts:

| Preset | Effect |
|--------|--------|
| **Detect** (default) | For each dependency, check whether the host already provides a satisfying version. If yes, mark it "system". If no, mark it "auto". |
| **All system** | Mark every dependency as "system" regardless of whether it is actually present. Useful when the user knows the target machine has everything. |
| **All auto** | Mark every dependency as "auto", deferring all decisions to the engine. |

"Detect" is applied automatically when the TUI opens, giving the user a sensible starting point.

### 3.3 Dependency list (B-middle)

A flat, scrollable list showing every dependency required by the template given the currently enabled features. Each row displays:

- **Dependency name** (canonical name from the registry).
- **Resolved version** — the version that will be used, as currently determined by the engine.
- **Source** — where the version comes from: "system", "auto", or the name of a specific PM.
- **PM availability indicators** — small icons or glyphs showing which PMs *can* provide this dependency. If multiple PMs can, multiple indicators appear. This gives the user an at-a-glance view of their options without opening the pop-up.

Dependencies that have a conflict (e.g. the pinned PM cannot provide them and system doesn't have them either) are visually distinguished — color, icon, or both. The user must resolve these before confirming.

Pressing Enter on a dependency row opens the version pop-up (§4).

### 3.4 PM selector (B-bottom)

A single-select list of viable PMs. "Viable" means the PM, together with the base PM, can satisfy all required dependencies under the current feature toggles and version constraints. The engine computes this; the TUI just renders it.

The possible states:

| State | What is shown |
|-------|---------------|
| No PM needed | Only "System" appears (all deps satisfied by the host). |
| Multiple PMs viable, none pinned | All viable PMs listed, plus a "Not decided yet" option (selected by default). |
| Exactly one PM viable | That PM is shown and pre-selected. The list is non-interactive. |
| A PM is pinned (via the version pop-up) | Only the pinned PM is shown. The list is non-interactive until the user un-pins. |
| No PM viable | An error state. The list is empty or shows a diagnostic explaining what went wrong. |

Selecting a PM in this list is equivalent to pinning it: it locks the PM globally and triggers recomputation of all dependency sources and viability. However, this is a "soft pin" — it only constrains the engine, it does not assign specific versions to individual deps. The user can still change it by selecting a different PM or "Not decided yet" (which un-pins).

### 3.5 Docker profiles

When the template ships Docker profiles and Docker is available, the PM selector shows Docker entries alongside the installable PMs. Each Docker profile appears as a separate entry (e.g. "Docker: ubuntu2404-gcc", "Docker: fedora42-python"). Selecting a Docker profile changes the *base PM* from System to that Docker profile; the engine then recomputes which deps the image provides and which installable PM (if any) fills the gaps.

If a Docker profile covers all deps, no installable PM is needed and the user is done. If it has gaps, the TUI behaves exactly as it does for System + installable PM: the user sees which deps are missing and can select an installable PM to fill them.

## 4. Version pop-up

Activated by pressing Enter on any dependency in B-middle. This is a modal overlay with one tab per available source. The user's task is to **select** exactly one tab (committing to that source) and, within it, optionally refine the version.

### 4.1 Tab structure

Every pop-up has at least two tabs:

- **Auto** — always present.
- **System** — always present.

Plus one tab for each installed PM that can provide at least one version of this dependency.

### 4.2 Critical UX: selecting vs. viewing

The most important UX constraint: **selecting a tab (committing to it as the source) must be a distinct action from viewing it**. The user must be able to browse all tabs — inspect what each PM offers — without accidentally changing their selection.

Possible implementations (for the development team to choose):

- A radio button or exclusive checkbox at the top of each tab panel; switching tabs for viewing does not toggle it.
- A dedicated "Use this source" button on each tab that is separate from tab navigation.
- Visual styling that makes the committed tab unmistakably distinct from the merely-viewed tab (e.g. a filled dot vs. an outlined dot in the tab header).

The committed tab is highlighted in the tab bar at all times, regardless of which tab the user is currently viewing.

### 4.3 Auto tab

Lets the engine decide which PM provides this dependency. The user can optionally set a minimum version, a maximum version, or both. These override the template's default constraints for this specific dependency within this session. The engine picks the best available version from any viable PM.

Pre-selected by default for dependencies not found on the host.

### 4.4 System tab

Declares that this dependency should come from the host OS. Shows two sub-options:

- **"If missing, install from \<PM\> automatically"** — the scaffolded project's setup script will install this dependency from the chosen PM if the host doesn't have it. The PM name is filled in from the currently selected installable PM (or left blank if no PM is selected yet).
- **"If missing, raise an error"** — the scaffolded project refuses to proceed without this tool.

Pre-selected by default for dependencies that *are* found on the host.

This tab also shows the currently detected system version (if any) and whether it satisfies the template's constraints. If it does not, a warning is displayed.

### 4.5 PM tabs

One tab for each installed PM that can provide this dependency. Each tab shows:

- A scrollable list of all versions available from this PM.
- For each version: whether it is already downloaded/cached/built locally.
- For each version: whether it satisfies the template's version constraints (unsatisfying versions are dimmed or annotated).

Selecting a specific version on a PM tab does two things:

1. Pins this dependency to come from this PM at this version.
2. **Pins the PM globally** — all other dependencies that were on "auto" will now be resolved through this PM. Dependencies on "system" remain on "system".

### 4.6 Cascading effects of pinning

When the user pins a PM (either via a PM tab in the pop-up or via B-bottom):

- The PM selector (B-bottom) updates to show only the pinned PM.
- Other dependencies' pop-ups still show tabs for other PMs, but those tabs are **view-only** (grayed out, selection disabled). The user can see what other PMs offer but cannot commit to them.
- Dependencies that the pinned PM cannot provide and that system doesn't have are flagged as conflicts in B-middle. The user must either:
  - Switch them to "system" (and accept the fallback or error behavior), or
  - Un-pin the PM and choose a different one.

### 4.7 Un-pinning

Un-pinning requires *all* of the following:

1. Every dependency's source is set to "auto" or "system" (no dep explicitly assigned to a PM).
2. The PM selector (B-bottom) is set to "Not decided yet".

When un-pinned, the engine recomputes viability for all PMs, and the full set of viable PMs reappears in B-bottom. All PM tabs in pop-ups become selectable again.

## 5. Confirmation and output

### 5.1 Confirming

The user confirms selections via a dedicated key (e.g. Ctrl+Enter or a "Confirm" button). Confirmation is blocked if any required dependency has an unresolved conflict.

Before confirming, an optional summary view shows the final selections: PM, per-dep version and source, enabled features. This is a read-only review, not an additional editing step.

### 5.2 Cancellation

The user can quit the TUI at any time (e.g. Esc, Ctrl+C). Cancellation produces no output and signals failure to the calling pipeline (non-zero exit code).

### 5.3 Output format

On confirmation, the TUI writes its output to stdout in the format expected by the scaffolding pipeline:

- **Shell format** (default): space-separated `key=value` pairs. Example:
  ```
  _python_version=3.12.7 _python_source=system _gcc_version=15.1.0 _gcc_source=spack _gcc_external_prefix=/home/user/.spack/opt/... _use_spack=true _pm=spack
  ```
- **JSON format** (via a flag): structured equivalent.

The output includes:

- Per-dependency: version, source PM, and filesystem prefix (if PM-managed).
- Global: the chosen PM identifier (or "system" / "docker:\<profile\>").
- Per-dependency: whether it's required or optional, for downstream consumption.
- Feature toggle values.

All TUI diagnostic output (progress, warnings, prompts) goes to stderr so it doesn't contaminate the machine-readable stdout.

## 6. Responsiveness and progressive loading

PM catalog queries can be slow (seconds for remote Spack queries, sub-second for Brew). The TUI must remain responsive during loading:

- The dependency list renders immediately with whatever information is available (system detection is fast).
- PM availability indicators appear incrementally as each backend finishes loading.
- The PM selector in B-bottom updates as viability is recomputed.
- Version lists in pop-ups load on demand (when the user opens a PM tab for a specific dependency), with a spinner or progress indicator.
- The user can interact with already-loaded data while other backends are still querying. They are never blocked from browsing Panel A, scrolling B-middle, or opening pop-ups for deps whose data has arrived.

## 7. Keyboard-driven interaction

The TUI must be fully operable via keyboard. Mouse support is a bonus but not required. Key areas:

- Arrow keys (or vim-style hjkl) for navigation within lists and between panels.
- Tab/Shift+Tab for cycling between Panel A, B-top, B-middle, B-bottom.
- Enter to open the version pop-up; Escape to close it.
- A shortcut key to confirm and exit (e.g. Ctrl+Enter).
- Shortcut keys for the three quick presets.
- Within the version pop-up: left/right (or number keys) to switch viewed tabs; a distinct key to commit to the currently viewed tab.

A keyboard shortcut reference should be accessible from within the TUI (e.g. `?` key).

## 8. Requested additions to version-discovery

The TUI requires the following capabilities from the version-discovery library. Most are implied by the v4 requirements but are called out here for clarity:

1. **Incremental loading notifications** — the engine should support a callback or event mechanism that notifies the TUI when a PM backend finishes loading, so the UI can update progressively. If the engine only supports synchronous queries, the TUI will need to run them in background threads, but a first-class async/event API is strongly preferred.

2. **Per-dependency system detection result** — the engine should expose not just whether a dependency is satisfied, but what version was found on the host (if any), so the TUI can display it in the System tab.

3. **Conflict details** — when a dependency is in conflict, the engine should provide a structured explanation (which PM was tried, what constraint failed, what versions were available). The TUI needs this to give the user actionable guidance.

4. **PM viability with reasons** — when a PM is non-viable, the engine should say why (which deps it can't satisfy). The TUI can then show this as a tooltip or inline diagnostic.

5. **Soft-pin vs. hard-pin distinction** — the engine should distinguish between "the user selected this PM in the PM selector" (soft pin — engine resolves individual versions) and "the user pinned a specific version from a specific PM for a specific dep" (hard pin — version is locked). This distinction affects what the TUI shows as mutable vs. locked.

## 9. Error presentation

Errors fall into two categories:

- **Blocking errors** (prevent confirmation): unresolved conflicts, no viable PM. Displayed inline in the dependency list and/or PM selector with clear explanation. The confirm action is disabled.
- **Warnings** (informational): system version doesn't match constraints but user chose "system" anyway; PM query failed for one backend but others succeeded. Displayed as annotations, never blocking.

The TUI never silently swallows errors. If a PM backend fails to query, the dependency list shows that PM's indicator as unavailable with a note.

## 10. Technology constraints

- Must run in a standard terminal emulator (xterm-256color or equivalent). No GUI dependencies.
- Python is the implementation language (consistent with version-discovery being a Python library; in-process import avoids IPC complexity).
- A modern Python TUI framework (Textual is the current recommendation; the team may choose otherwise if justified).
- Linux only.
- No sudo required.
- Must work over SSH (no assumptions about local display or mouse).

## 11. Quality requirements

- Startup to interactive must be under 2 seconds on a warm system (PM binaries cached, no first-time setup).
- All user actions (toggle, navigate, open pop-up) must feel instantaneous (<100ms visual feedback).
- The TUI must handle terminal resize gracefully.
- Screen-reader accessibility is a non-goal for v1 but the design should not preclude it.
- Unit tests for all view-model logic (state transitions, conflict detection display, preset application).
- Integration tests that drive the TUI programmatically with a mock version-discovery session and verify output.
- No TUI output should be written to stdout except the final confirmed selections.
