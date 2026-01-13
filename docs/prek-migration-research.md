# Prek Migration Research

## Executive Summary

This document provides research findings on migrating from [pre-commit](https://pre-commit.com/) to [prek](https://prek.j178.dev/), a Rust-based reimplementation of pre-commit. The research covers pros and cons, compatibility considerations, and a detailed migration plan for each template in this repository.

**Research Date:** January 8, 2025

---

## Table of Contents

1. [What is Prek?](#what-is-prek)
2. [Pros and Cons](#pros-and-cons)
3. [Compatibility Analysis](#compatibility-analysis)
4. [Current Pre-commit Usage](#current-pre-commit-usage)
5. [Migration Plan](#migration-plan)
6. [Sources](#sources)

---

## What is Prek?

Prek is a reimagined version of pre-commit, built in Rust. It is designed to be a faster, dependency-free, and drop-in alternative for pre-commit while providing additional long-requested features.

### Key Features

- **Single binary with no dependencies** - Does not require Python or any other runtime
- **Drop-in replacement** - Uses the same `.pre-commit-config.yaml` configuration format
- **Significantly faster** - 2.9x to 10x faster than pre-commit in benchmarks
- **Built-in Rust-native hooks** - Common hooks implemented in Rust for better performance
- **Workspace mode** - Built-in support for monorepos
- **uv integration** - Uses uv for Python virtual environments and dependencies
- **Shared toolchains** - Environments and toolchains shared between hooks
- **Parallel execution** - Hooks can run in parallel by priority

### Version Information

- Current version: v0.2.27 (as of January 2026)
- GitHub stars: 3.1k
- License: MIT

---

## Pros and Cons

### Pros

| Benefit | Description |
|---------|-------------|
| **Performance** | 2.9x to 10x faster than pre-commit. Cold installation on Apache Airflow: 18s vs 187s (10.17x faster) |
| **No Python dependency** | Single binary, no need to install Python or manage virtual environments |
| **Lower disk usage** | Uses approximately half the disk space (810MB vs 1.6GB in Airflow benchmark) |
| **Drop-in replacement** | Existing `.pre-commit-config.yaml` files work unchanged |
| **Built-in hooks** | Rust-native implementations of common hooks (trailing-whitespace, check-yaml, check-json, etc.) |
| **Workspace mode** | Native support for monorepos with per-subproject configurations |
| **uv integration** | Automatic Python version management and fast dependency installation |
| **Parallel execution** | Hooks with the same priority can run concurrently |
| **Better CLI** | `prek run --last-commit`, `prek run --directory`, `prek list` command |
| **Active development** | Actively maintained with regular releases |
| **Major project adoption** | Used by Apache Airflow, FastAPI, CPython, PDM, and others |
| **GitHub Action** | Official `j178/prek-action` for CI/CD integration |
| **mise integration** | Can be installed via `mise use prek` |

### Cons

| Drawback | Description |
|----------|-------------|
| **Newer tool** | Less battle-tested than pre-commit (though used by major projects) |
| **Some features missing** | Not all pre-commit subcommands/languages have full parity yet (see [TODO](https://prek.j178.dev/todo/)) |
| **`repo: builtin` incompatibility** | Using `repo: builtin` makes config incompatible with pre-commit |
| **Ruby support limited** | Does not auto-install Ruby versions (uses system Ruby or version managers) |
| **check-yaml --unsafe** | Fast path doesn't support `--unsafe` flag (falls back to standard execution) |
| **Community feedback** | Some users prefer tools that don't manage dependencies (per HN discussion) |
| **Learning curve** | Team members need to learn new tool (though minimal due to compatibility) |

### Community Perspectives (from Hacker News)

- **Positive**: "UV has been a godsend so why not?" - Users appreciate the speed improvements
- **Positive**: "The most intriguing feature is no Python dependencies"
- **Concern**: Some view pre-commit pattern as redundant with CI checks
- **Use case**: Secret detection is a strong use case for pre-commit hooks (catching before push)
- **Note**: pre-commit maintainer has been resistant to uv integration, making prek attractive

---

## Compatibility Analysis

### Built-in Fast Path Hooks

Prek automatically uses Rust-native implementations for these hooks from `https://github.com/pre-commit/pre-commit-hooks`:

| Hook ID | Description |
|---------|-------------|
| `trailing-whitespace` | Trim trailing whitespace |
| `check-added-large-files` | Prevent committing large files |
| `check-case-conflict` | Check for case-insensitive conflicts |
| `end-of-file-fixer` | Ensure newline at EOF |
| `fix-byte-order-marker` | Remove UTF-8 BOM |
| `check-json` | Validate JSON files |
| `check-toml` | Validate TOML files |
| `check-yaml` | Validate YAML files (without `--unsafe`) |
| `check-xml` | Validate XML files |
| `mixed-line-ending` | Normalize line endings |
| `check-symlinks` | Check for broken symlinks |
| `check-merge-conflict` | Check for merge conflicts |
| `detect-private-key` | Detect private keys |
| `no-commit-to-branch` | Prevent commits to protected branches |
| `check-executables-have-shebangs` | Ensure executables have shebangs |

### Hooks Used in This Repository

Analysis of hooks used across all templates:

| Hook Repository | Used In | Prek Compatibility |
|-----------------|---------|-------------------|
| `pre-commit/pre-commit-hooks` | All templates | ✅ Full (with fast path) |
| `astral-sh/ruff-pre-commit` | Python templates | ✅ Full |
| `scop/pre-commit-shfmt` | All templates | ✅ Full |
| `igorshubovych/markdownlint-cli` | Most templates | ✅ Full |
| `ComPWA/taplo-pre-commit` | Most templates | ✅ Full |
| `lyz-code/yamlfix` | Most templates | ✅ Full |
| `adrienverge/yamllint` | All templates | ✅ Full |
| `sirwart/ripsecrets` | Most templates | ✅ Full |
| `codespell-project/codespell` | Several templates | ✅ Full |
| `crate-ci/typos` | Several templates | ✅ Full |
| `RobertCraigie/pyright-python` | Python templates | ✅ Full |
| `python-poetry/poetry` | Python templates | ✅ Full |
| `cheshirekow/cmake-format-precommit` | C++ templates | ✅ Full |
| `pre-commit/mirrors-clang-format` | C++ templates | ✅ Full |
| `commitizen-tools/commitizen` | mcp-server-python | ✅ Full |
| `local` hooks | All templates | ✅ Full |
| `meta` hooks | Root, slidev | ✅ Full |

**Result**: All hooks used in this repository are compatible with prek.

---

## Current Pre-commit Usage

### Configuration Files Found

| Location | Template Type | Hooks Count |
|----------|---------------|-------------|
| `.pre-commit-config.yaml` | Root repository | 21 hooks |
| `templates/asciidoc-framework/` | AsciiDoc | 12 hooks |
| `templates/bash/` | Bash | 11 hooks |
| `templates/complex-python-1/` | Python (complex) | 18 hooks |
| `templates/flutter-cpp-ffi/` | Flutter + C++ | 18 hooks |
| `templates/mcp-server-python/` | Python (MCP) | 16 hooks |
| `templates/nanobind-cpp23-poetry/` | C++ + Python | 24 hooks |
| `templates/simple-cpp23/` | C++ | 22 hooks |
| `templates/simple-python-1/` | Python | 17 hooks |
| `templates/slidev-presentation/` | Slidev | 10 hooks |

### Common Patterns Across Templates

1. **General hygiene hooks** from `pre-commit/pre-commit-hooks` (all templates)
2. **Shell formatting** with `shfmt` (all templates)
3. **YAML linting** with `yamllint` (all templates)
4. **Local hooks** for:
   - ShellCheck
   - Justfile formatting
   - Project-specific checks (tests, type checking, etc.)
5. **Secret scanning** with `ripsecrets` (most templates)
6. **Spelling** with `codespell` and/or `typos` (most templates)

### Special Considerations

1. **check-yaml with --unsafe**: Used in `mcp-server-python` template - prek will fall back to standard execution (not fast path)
2. **Local hooks with complex bash**: Several templates use complex bash one-liners that work with prek
3. **Stages**: Several templates use `stages: [pre-push]` and `stages: [manual]` - fully supported by prek
4. **commit-msg hooks**: `mcp-server-python` uses commitizen for commit message linting - supported by prek

---

## Migration Plan

### Phase 1: Root Repository

**Effort**: Low
**Risk**: Low

#### Steps

1. Install prek:
   ```bash
   # Using mise (recommended since mise is already used)
   mise use prek

   # Or using pipx
   pipx install prek

   # Or using uv
   uv tool install prek
   ```

2. Reinstall git hooks:
   ```bash
   prek install -f
   ```

3. Test the migration:
   ```bash
   prek run --all-files
   ```

4. Update documentation:
   - Update README.md to reference `prek` instead of `pre-commit`
   - Update any CI/CD workflows to use `j178/prek-action`

#### Configuration Changes

No changes needed to `.pre-commit-config.yaml` - it works as-is.

**Optional optimization**: Replace `pre-commit/pre-commit-hooks` with `repo: builtin` for faster execution (note: this makes the config incompatible with pre-commit):

```yaml
# Before (compatible with both)
- repo: https://github.com/pre-commit/pre-commit-hooks
  rev: v6.0.0
  hooks:
    - id: check-yaml
    - id: trailing-whitespace

# After (prek-only, faster)
- repo: builtin
  hooks:
    - id: check-yaml
    - id: trailing-whitespace
```

#### Root Justfile Changes Required

The root `justfile` contains multiple references to `pre-commit` that need to be updated:

| Line | Current | Change To |
|------|---------|-----------|
| 17 | `# Setup: ensure tools (pipx, cookiecutter, pre-commit)` | `# Setup: ensure tools (pipx, cookiecutter, prek)` |
| 57 | `command -v pre-commit >/dev/null 2>&1 \|\| pipx install pre-commit` | `command -v prek >/dev/null 2>&1 \|\| pipx install prek` |
| 233 | `pre-commit install --install-hooks` | `prek install --install-hooks` |
| 1099 | `pre-commit autoupdate` | `prek auto-update` |
| 1104 | `just setup` (after pre-commit autoupdate) | No change needed |
| 1114 | `pre-commit autoupdate` | `prek auto-update` |
| 1199 | `pre-commit autoupdate` | `prek auto-update` |
| 1224-1234 | `_precommit_bootstrap` recipe | Rename to `_prek_bootstrap` and update commands |
| 1229 | `command -v pre-commit` | `command -v prek` |
| 1230 | `"pre-commit is not installed..."` | `"prek is not installed..."` |
| 1234 | `pre-commit install --install-hooks` | `prek install --install-hooks` |
| 1239 | `format: _precommit_bootstrap` | `format: _prek_bootstrap` |
| 1249 | `pre-commit run "$hook_id"` | `prek run "$hook_id"` |
| 1268 | `validate: format` | No change needed |
| 1272 | `pre-commit run --all-files` | `prek run --all-files` |
| 1275 | `update-pre-commit:` | `update-prek:` |
| 1279 | `pre-commit autoupdate` | `prek auto-update` |
| 1287 | `validate-changes ... : format` | No change needed |
| 1307 | `pre-commit run --from-ref` | `prek run --from-ref` |

**Summary of justfile recipe renames:**
- `_precommit_bootstrap` → `_prek_bootstrap`
- `update-pre-commit` → `update-prek`

---

### Phase 2: Template Updates

For each template, the migration involves:

1. **Update justfile** to use `prek` command (all 9 templates have justfiles with pre-commit references)
2. **Update documentation** to reference prek
3. **Optionally** add prek installation to setup instructions

#### Common Justfile Changes for All Templates

All templates have justfiles that reference `pre-commit`. The typical changes needed are:

```bash
# Common patterns to replace in template justfiles:

# Installation check
command -v pre-commit  →  command -v prek
pipx install pre-commit  →  pipx install prek

# Hook installation
pre-commit install  →  prek install
pre-commit install --install-hooks  →  prek install --install-hooks

# Running hooks
pre-commit run  →  prek run
pre-commit run --all-files  →  prek run --all-files
pre-commit run --from-ref  →  prek run --from-ref

# Updating hooks
pre-commit autoupdate  →  prek auto-update

# Comments and documentation strings
"pre-commit"  →  "prek"
```

#### Template: simple-python-1

**Effort**: Low | **Risk**: Low

- All hooks are compatible
- No `.pre-commit-config.yaml` changes needed
- **Justfile changes**: Update all `pre-commit` references to `prek`

#### Template: complex-python-1

**Effort**: Low | **Risk**: Low

- All hooks are compatible
- Local pyright hooks work unchanged
- No `.pre-commit-config.yaml` changes needed
- **Justfile changes**: Update all `pre-commit` references to `prek`

#### Template: mcp-server-python

**Effort**: Low | **Risk**: Low

- Uses `check-yaml --unsafe` - will use fallback (still works)
- Commitizen hook for commit-msg is supported
- No `.pre-commit-config.yaml` changes needed
- **Justfile changes**: Update all `pre-commit` references to `prek`

#### Template: simple-cpp23

**Effort**: Low | **Risk**: Low

- All hooks compatible including cmake-format, clang-format
- Local cppcheck and clang-tidy hooks work unchanged
- Sanitizer hooks (asan, tsan, msan) work unchanged
- **Justfile changes**: Update all `pre-commit` references to `prek`

#### Template: nanobind-cpp23-poetry

**Effort**: Low | **Risk**: Low

- Mixed C++/Python template
- All hooks compatible
- Poetry and pyright hooks work unchanged
- **Justfile changes**: Update all `pre-commit` references to `prek`

#### Template: flutter-cpp-ffi

**Effort**: Low | **Risk**: Low

- Flutter/Dart hooks use `mise exec` - works unchanged
- C++ hooks (clang-format, cppcheck) compatible
- Kotlin formatting hook compatible
- **Justfile changes**: Update all `pre-commit` references to `prek`

#### Template: bash

**Effort**: Low | **Risk**: Low

- Simple configuration
- All hooks compatible
- Bats test hook works unchanged
- **Justfile changes**: Update all `pre-commit` references to `prek`

#### Template: asciidoc-framework

**Effort**: Low | **Risk**: Low

- Simple configuration
- AsciiDoctor validation hook works unchanged
- **Justfile changes**: Update all `pre-commit` references to `prek`

#### Template: slidev-presentation

**Effort**: Low | **Risk**: Low

- Uses `mise exec` for pnpm-based tools
- All hooks compatible
- **Justfile changes**: Update all `pre-commit` references to `prek`

---

### Phase 3: CI/CD Updates

#### GitHub Actions

Replace `pre-commit/action` with `j178/prek-action`:

```yaml
# Before
- uses: pre-commit/action@v3.0.0

# After
- uses: j178/prek-action@v1
  with:
    extra-args: '--all-files'
```

#### GitLab CI

```yaml
# Before
pre-commit:
  script:
    - pip install pre-commit
    - pre-commit run --all-files

# After
prek:
  script:
    - curl --proto '=https' --tlsv1.2 -LsSf https://github.com/j178/prek/releases/latest/download/prek-installer.sh | sh
    - prek run --all-files
```

---

### Phase 4: Documentation Updates

1. Update all README files to reference prek
2. Update setup instructions in each template
3. Update CONTRIBUTING guides if present
4. Add prek to mise.toml in templates that use mise

---

## Rollback Plan

If issues are encountered:

1. Reinstall pre-commit hooks:
   ```bash
   pre-commit install -f
   ```

2. The `.pre-commit-config.yaml` files remain compatible with pre-commit (unless `repo: builtin` was used)

3. Revert any CI/CD changes to use `pre-commit/action`

---

## Recommendations

### Immediate Actions

1. **Adopt prek for the root repository** - Low risk, immediate performance benefits
2. **Keep configurations compatible** - Don't use `repo: builtin` initially to maintain fallback capability
3. **Update CI/CD** - Use `j178/prek-action` for faster CI runs

### Future Considerations

1. **Monitor prek development** - Track the [TODO list](https://prek.j178.dev/todo/) for full feature parity
2. **Consider `repo: builtin`** - Once team is comfortable, switch to builtin hooks for maximum performance
3. **Leverage workspace mode** - If repository structure changes to monorepo, prek's workspace mode will be beneficial

---

## Sources

### Official Documentation

1. **Prek Official Documentation**: https://prek.j178.dev/
2. **Prek Quickstart**: https://prek.j178.dev/quickstart/
3. **Prek Differences from pre-commit**: https://prek.j178.dev/diff/
4. **Prek Benchmarks**: https://prek.j178.dev/benchmark/
5. **Prek Built-in Hooks**: https://prek.j178.dev/builtin/
6. **Prek Installation**: https://prek.j178.dev/installation/

### GitHub Repositories

7. **Prek GitHub Repository**: https://github.com/j178/prek
8. **Prek GitHub Action**: https://github.com/j178/prek-action

### Package Registries

9. **PyPI - prek**: https://pypi.org/project/prek/
10. **Lib.rs - prek**: https://lib.rs/crates/prek

### Community Discussions

11. **Hacker News Discussion**: https://news.ycombinator.com/item?id=45931273
12. **AI Echoes Blog - Prek vs Pre-commit**: https://aiechoes.substack.com/p/happier-developers-faster-teams-why

### Related Tools

13. **pre-commit Official**: https://pre-commit.com/
14. **pre-commit-uv Discussion**: https://github.com/tox-dev/pre-commit-uv/discussions/51

---

## Appendix: Hook Compatibility Matrix

| Hook | pre-commit | prek | prek fast path |
|------|------------|------|----------------|
| trailing-whitespace | ✅ | ✅ | ✅ |
| end-of-file-fixer | ✅ | ✅ | ✅ |
| check-yaml | ✅ | ✅ | ✅ (without --unsafe) |
| check-yaml --unsafe | ✅ | ✅ | ❌ (fallback) |
| check-json | ✅ | ✅ | ✅ |
| check-toml | ✅ | ✅ | ✅ |
| check-merge-conflict | ✅ | ✅ | ✅ |
| check-added-large-files | ✅ | ✅ | ✅ |
| mixed-line-ending | ✅ | ✅ | ✅ |
| detect-private-key | ✅ | ✅ | ✅ |
| ruff | ✅ | ✅ | ❌ |
| ruff-format | ✅ | ✅ | ❌ |
| pyright | ✅ | ✅ | ❌ |
| shfmt | ✅ | ✅ | ❌ |
| markdownlint | ✅ | ✅ | ❌ |
| yamllint | ✅ | ✅ | ❌ |
| taplo-format | ✅ | ✅ | ❌ |
| clang-format | ✅ | ✅ | ❌ |
| cmake-format | ✅ | ✅ | ❌ |
| local hooks | ✅ | ✅ | N/A |
| meta hooks | ✅ | ✅ | N/A |
