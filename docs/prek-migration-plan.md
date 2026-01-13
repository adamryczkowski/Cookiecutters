# Prek Migration Plan

## Overview

This document outlines the migration plan from [pre-commit](https://pre-commit.com/) to [prek](https://prek.j178.dev/) for the Cookiecutters repository and all its templates.

**Plan Date:** January 8, 2025

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Migration Scope](#migration-scope)
3. [Command Mapping Reference](#command-mapping-reference)
4. [Milestones](#milestones)
5. [Detailed Migration Steps](#detailed-migration-steps)
6. [Testing Strategy](#testing-strategy)
7. [Rollback Plan](#rollback-plan)
8. [Sources](#sources)

---

## Executive Summary

This plan migrates the Cookiecutters repository from pre-commit to prek, a Rust-based reimplementation that offers:

- **2.9x to 10x faster** execution
- **Single binary** with no Python dependency
- **Drop-in replacement** - existing `.pre-commit-config.yaml` files work unchanged
- **pipx installation** - same installation method as pre-commit

The migration is designed to be:
- **Simple**: Use `pipx install prek` everywhere (same as current pre-commit installation)
- **Maintainable**: Keep `.pre-commit-config.yaml` files compatible with both tools
- **Incremental**: Divided into milestones that can be tested independently

---

## Migration Scope

### Files to Modify

| Location | Type | Changes Required |
|----------|------|------------------|
| `justfile` | Root | Update pre-commit → prek commands |
| `.pre-commit-config.yaml` | Root | No changes (compatible) |
| `templates/simple-python-1/{{cookiecutter._project_slug}}/justfile` | Template | Update commands |
| `templates/complex-python-1/{{cookiecutter.repo_name}}/justfile` | Template | Update commands |
| `templates/mcp-server-python/{{cookiecutter._project_slug}}/justfile` | Template | Update commands |
| `templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile` | Template | Update commands |
| `templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/justfile` | Template | Update commands |
| `templates/flutter-cpp-ffi/{{cookiecutter.project_slug}}/justfile` | Template | Update commands |
| `templates/bash/{{cookiecutter.project_slug}}/justfile` | Template | Update commands |
| `templates/asciidoc-framework/{{cookiecutter.project_slug}}/justfile` | Template | Update commands |
| `templates/slidev-presentation/{{cookiecutter.project_slug}}/justfile` | Template | Update commands |

### Documentation to Update

- Template README files mentioning pre-commit
- Template FEATURES files mentioning pre-commit
- `pyproject.toml` files with pre-commit references

---

## Command Mapping Reference

| pre-commit Command | prek Command | Notes |
|--------------------|--------------|-------|
| `pre-commit install` | `prek install` | Same behavior |
| `pre-commit install --install-hooks` | `prek install --install-hooks` | Same behavior |
| `pre-commit run` | `prek run` | Same behavior |
| `pre-commit run --all-files` | `prek run --all-files` | Same behavior |
| `pre-commit run HOOK_ID` | `prek run HOOK_ID` | Same behavior |
| `pre-commit run --from-ref X --to-ref Y` | `prek run --from-ref X --to-ref Y` | Same behavior |
| `pre-commit autoupdate` | `prek auto-update` | **Note hyphen difference** |
| `pre-commit autoupdate --freeze` | `prek auto-update --freeze` | Same behavior |
| `pipx install pre-commit` | `pipx install prek` | Same installation method |
| `poetry run pre-commit ...` | `poetry run prek ...` | Works with poetry |

### New prek-Only Features (Optional)

| Command | Description |
|---------|-------------|
| `prek run --last-commit` | Run on files changed in last commit |
| `prek run --directory DIR` | Run on files in specific directory |
| `prek list` | List all available hooks |
| `prek auto-update --cooldown-days N` | Mitigate supply chain attacks |

---

## Milestones

### Milestone 1: Root Repository Migration

**Scope:** Migrate the root Cookiecutters repository only
**Effort:** Low
**Risk:** Low

**Changes:**
1. Update root `justfile` to use prek commands
2. Test with `just validate`
3. Verify all hooks work correctly

**Acceptance Criteria:**
- `just setup` installs prek via pipx
- `just format` runs formatting hooks via prek
- `just validate` runs all hooks via prek
- `just update-prek` updates hook versions

---

### Milestone 2: Python Template Migration

**Scope:** Migrate Python-based templates
**Effort:** Low
**Risk:** Low

**Templates:**
- `simple-python-1`
- `complex-python-1`
- `mcp-server-python`

**Changes:**
1. Update justfiles to use prek commands
2. Update README files
3. Update pyproject.toml references

**Acceptance Criteria:**
- `just test-the-template simple-python-1` passes
- `just test-the-template complex-python-1` passes
- `just test-the-template mcp-server-python` passes

---

### Milestone 3: C++ Template Migration

**Scope:** Migrate C++-based templates
**Effort:** Low
**Risk:** Low

**Templates:**
- `simple-cpp23`
- `nanobind-cpp23-poetry`
- `flutter-cpp-ffi`

**Changes:**
1. Update justfiles to use prek commands
2. Update README files

**Acceptance Criteria:**
- `just test-the-template simple-cpp23` passes
- `just test-the-template nanobind-cpp23-poetry` passes
- `just test-the-template flutter-cpp-ffi` passes

---

### Milestone 4: Other Template Migration

**Scope:** Migrate remaining templates
**Effort:** Low
**Risk:** Low

**Templates:**
- `bash`
- `asciidoc-framework`
- `slidev-presentation`

**Changes:**
1. Update justfiles to use prek commands
2. Update README files

**Acceptance Criteria:**
- `just test-the-template bash` passes
- `just test-the-template asciidoc-framework` passes
- `just test-the-template slidev-presentation` passes

---

### Milestone 5: Documentation and Cleanup

**Scope:** Update all documentation
**Effort:** Low
**Risk:** Low

**Changes:**
1. Update all TEMPLATE_FEATURES.md files
2. Update cookiecutter.json references
3. Update template-meta.toml references
4. Final validation of all templates

**Acceptance Criteria:**
- All documentation references prek instead of pre-commit
- `just validate` passes on root repository
- All template tests pass

---

## Detailed Migration Steps

### Root Justfile Changes

The root `justfile` contains the following pre-commit references that need updating:

```bash
# Line 17: Comment update
# Before: # Setup: ensure tools (pipx, cookiecutter, pre-commit) and install pre-commit hooks
# After:  # Setup: ensure tools (pipx, cookiecutter, prek) and install prek hooks

# Line 57: Installation check
# Before: command -v pre-commit >/dev/null 2>&1 || pipx install pre-commit
# After:  command -v prek >/dev/null 2>&1 || pipx install prek

# Line 233: Hook installation
# Before: pre-commit install --install-hooks
# After:  prek install --install-hooks

# Lines 1099, 1114, 1199: autoupdate calls
# Before: pre-commit autoupdate
# After:  prek auto-update

# Lines 1223-1234: _precommit_bootstrap recipe
# Rename to: _prek_bootstrap
# Update all internal references

# Line 1249: Hook execution
# Before: pre-commit run "$hook_id"
# After:  prek run "$hook_id"

# Line 1272: Validate all files
# Before: pre-commit run --all-files
# After:  prek run --all-files

# Line 1275: Recipe rename
# Before: update-pre-commit:
# After:  update-prek:

# Line 1279: autoupdate
# Before: pre-commit autoupdate
# After:  prek auto-update

# Line 1307: Run from ref
# Before: pre-commit run --from-ref
# After:  prek run --from-ref
```

### Template Justfile Pattern Changes

All template justfiles follow similar patterns. The common changes are:

```bash
# Installation check pattern
# Before: command -v pre-commit >/dev/null 2>&1 || pipx install pre-commit
# After:  command -v prek >/dev/null 2>&1 || pipx install prek

# Hook installation pattern
# Before: pre-commit install --install-hooks
# After:  prek install --install-hooks

# Poetry-based hook installation pattern
# Before: poetry run pre-commit install --install-hooks
# After:  poetry run prek install --install-hooks

# Running hooks pattern
# Before: pre-commit run "$hook_id" --all-files
# After:  prek run "$hook_id" --all-files

# Before: pre-commit run --all-files
# After:  prek run --all-files

# Poetry-based running pattern
# Before: poetry run pre-commit run --all-files
# After:  poetry run prek run --all-files

# Autoupdate pattern
# Before: pre-commit autoupdate
# After:  prek auto-update

# Before: pre-commit autoupdate --freeze
# After:  prek auto-update --freeze

# Poetry-based autoupdate pattern
# Before: poetry run pre-commit autoupdate --freeze
# After:  poetry run prek auto-update --freeze

# Recipe rename pattern
# Before: upgrade-pre-commit-dependencies:
# After:  upgrade-prek-dependencies:

# Before: alias update-pre-commit := upgrade-pre-commit-dependencies
# After:  alias update-prek := upgrade-prek-dependencies

# Comment updates
# Before: # Install pre-commit hooks
# After:  # Install prek hooks

# Before: # Run all pre-commit hooks
# After:  # Run all prek hooks
```

### Template Types and Their Specific Patterns

#### Python Templates (poetry-based)

Templates: `simple-python-1`, `complex-python-1`, `mcp-server-python`

These templates use `poetry run pre-commit` because pre-commit is a dev dependency:

```bash
# Before: poetry run pre-commit install --install-hooks
# After:  poetry run prek install --install-hooks

# Before: poetry run pre-commit run --all-files
# After:  poetry run prek run --all-files

# Before: poetry run pre-commit autoupdate --freeze
# After:  poetry run prek auto-update --freeze
```

**Note:** These templates may need to update their `pyproject.toml` to replace `pre-commit` with `prek` in dev dependencies.

#### Non-Poetry Templates (system-based)

Templates: `bash`, `simple-cpp23`, `flutter-cpp-ffi`, `asciidoc-framework`, `slidev-presentation`

These templates use system-installed pre-commit via pipx:

```bash
# Before: command -v pre-commit >/dev/null 2>&1 || pipx install pre-commit
# After:  command -v prek >/dev/null 2>&1 || pipx install prek

# Before: pre-commit install --install-hooks
# After:  prek install --install-hooks

# Before: pre-commit run --all-files
# After:  prek run --all-files
```

#### Mixed Templates (poetry + system)

Template: `nanobind-cpp23-poetry`

This template uses both poetry and system-installed tools:

```bash
# System installation
# Before: command -v pre-commit >/dev/null 2>&1 || pipx install pre-commit
# After:  command -v prek >/dev/null 2>&1 || pipx install prek

# Poetry-based execution
# Before: poetry run pre-commit install --install-hooks
# After:  poetry run prek install --install-hooks
```

---

## Testing Strategy

### Per-Milestone Testing

After each milestone, run the following tests:

```bash
# For root repository (Milestone 1)
just setup
just format
just validate

# For each template (Milestones 2-4)
just test-the-template <template-name>
```

### Full Regression Testing

After all milestones are complete:

```bash
# Run all template tests
just test-the-template simple-python-1
just test-the-template complex-python-1
just test-the-template mcp-server-python
just test-the-template simple-cpp23
just test-the-template nanobind-cpp23-poetry
just test-the-template flutter-cpp-ffi
just test-the-template bash
just test-the-template asciidoc-framework
just test-the-template slidev-presentation

# Validate root repository
just validate
```

### Compatibility Verification

Verify that `.pre-commit-config.yaml` files still work with pre-commit (for rollback capability):

```bash
# Temporarily install pre-commit
pipx install pre-commit

# Test compatibility
pre-commit run --all-files

# Reinstall prek
pipx uninstall pre-commit
pipx install prek
```

---

## Rollback Plan

If issues are encountered during or after migration:

### Immediate Rollback

1. Reinstall pre-commit:
   ```bash
   pipx uninstall prek
   pipx install pre-commit
   ```

2. Reinstall git hooks:
   ```bash
   pre-commit install -f
   ```

3. The `.pre-commit-config.yaml` files remain compatible with pre-commit (no `repo: builtin` is used)

### Partial Rollback

If only specific templates have issues:

1. Revert justfile changes for affected templates
2. Keep root repository on prek
3. Document incompatibility for future investigation

### Rollback Indicators

Consider rollback if:
- Hook execution fails consistently
- Performance is worse than pre-commit
- Critical hooks don't work as expected
- Template tests fail after migration

---

## Sources

### Official Documentation

1. **Prek Official Documentation**: https://prek.j178.dev/
2. **Prek Installation Guide**: https://prek.j178.dev/installation/
3. **Prek CLI Reference**: https://prek.j178.dev/cli/
4. **Prek Quickstart**: https://prek.j178.dev/quickstart/

### GitHub Repositories

5. **Prek GitHub Repository**: https://github.com/j178/prek
6. **Prek GitHub Action**: https://github.com/j178/prek-action

### Package Registries

7. **PyPI - prek**: https://pypi.org/project/prek/

### Research Document

8. **Prek Migration Research**: [docs/prek-migration-research.md](prek-migration-research.md)

---

## Appendix: Files Requiring Changes

### Complete File List

```
# Root repository
justfile

# Python templates
templates/simple-python-1/{{cookiecutter._project_slug}}/justfile
templates/simple-python-1/{{cookiecutter._project_slug}}/pyproject.toml
templates/simple-python-1/{{cookiecutter._project_slug}}/README.md
templates/simple-python-1/TEMPLATE_FEATURES.md
templates/simple-python-1/template-meta.toml

templates/complex-python-1/{{cookiecutter.repo_name}}/justfile
templates/complex-python-1/{{cookiecutter.repo_name}}/README.adoc
templates/complex-python-1/hooks/post_gen_project.py

templates/mcp-server-python/{{cookiecutter._project_slug}}/justfile
templates/mcp-server-python/{{cookiecutter._project_slug}}/pyproject.toml
templates/mcp-server-python/{{cookiecutter._project_slug}}/README.md
templates/mcp-server-python/hooks/post_gen_project.py

# C++ templates
templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile
templates/simple-cpp23/{{cookiecutter.project_slug}}/README.md
templates/simple-cpp23/TEMPLATE_FEATURES.md
templates/simple-cpp23/template-meta.toml
templates/simple-cpp23/cookiecutter.json
templates/simple-cpp23/hooks/post_gen_project.py

templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/justfile
templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/README.md
templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/CMakeLists.txt
templates/nanobind-cpp23-poetry/TEMPLATE_FEATURES.md
templates/nanobind-cpp23-poetry/hooks/post_gen_project.py

templates/flutter-cpp-ffi/{{cookiecutter.project_slug}}/justfile
templates/flutter-cpp-ffi/{{cookiecutter.project_slug}}/README.md
templates/flutter-cpp-ffi/{{cookiecutter.project_slug}}/mise.toml
templates/flutter-cpp-ffi/TEMPLATE_FEATURES.md
templates/flutter-cpp-ffi/hooks/post_gen_project.py

# Other templates
templates/bash/{{cookiecutter.project_slug}}/justfile
templates/bash/{{cookiecutter.project_slug}}/README.md
templates/bash/TEMPLATE_FEATURES.md
templates/bash/cookiecutter.json
templates/bash/hooks/post_gen_project.py

templates/asciidoc-framework/{{cookiecutter.project_slug}}/justfile
templates/asciidoc-framework/{{cookiecutter.project_slug}}/README.md
templates/asciidoc-framework/{{cookiecutter.project_slug}}/README.adoc
templates/asciidoc-framework/{{cookiecutter.project_slug}}/scripts/lint.sh
templates/asciidoc-framework/{{cookiecutter.project_slug}}/scripts/check.sh
templates/asciidoc-framework/cookiecutter.json

templates/slidev-presentation/{{cookiecutter.project_slug}}/justfile
templates/slidev-presentation/{{cookiecutter.project_slug}}/README.md
```

### Search Pattern for Finding All References

```bash
# Find all files with pre-commit references
rg -l "pre-commit|precommit" .

# Find specific patterns in justfiles
rg -n "pre-commit" templates/ -g 'justfile'
```
