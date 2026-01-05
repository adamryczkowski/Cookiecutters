# Formatting and Linting Recommendations Report

**Report Date**: December 5, 2025
**Purpose**: Provide actionable recommendations for formatting and linting tools to integrate with pre-commit hooks across all file types in the cookiecutter templates.

---

## Executive Summary

This report summarizes the research findings and provides concrete recommendations for formatting and linting tools for 15 file types found in the cookiecutter templates repository. All recommendations prioritize:

1. **Pre-commit integration** - Native support for the pre-commit framework
2. **Community support** - Active development and wide adoption
3. **Maintainability** - Well-documented, stable tools
4. **Performance** - Fast execution for developer experience

---

## Quick Reference Table

| File Type | Recommended Tool(s) | Pre-commit Repository | Stars |
|-----------|---------------------|----------------------|-------|
| Python | Ruff | `astral-sh/ruff-pre-commit` | 35k+ |
| Shell/Bash | ShellCheck + shfmt | `koalaman/shellcheck-precommit` | 38.8k |
| Markdown | markdownlint-cli | `igorshubovych/markdownlint-cli` | 986 |
| TOML | Taplo | `ComPWA/taplo-pre-commit` | 2.1k |
| JSON | pre-commit-hooks | `pre-commit/pre-commit-hooks` | 6.3k |
| YAML | yamllint | `adrienverge/yamllint` | 3.3k |
| C++ | clang-format + clang-tidy | `pocc/pre-commit-hooks` | 376 |
| Dart | dart format + analyze | Local hooks | - |
| Kotlin | ktlint | `macisamuele/language-formatters-pre-commit-hooks` | 6.6k |
| AsciiDoc | asciidoc-linter | Local hooks | 10 |
| CMake | cmake-format + cmake-lint | `cheshirekow/cmake-format-precommit` | 1.1k |
| Just | just --fmt | Local hooks | 29.6k |
| INI | Python configparser | Local hooks | - |
| XML | xmllint | `lsst-ts/pre-commit-xmllint` | 5 |
| .env | dotenv-linter | `dotenv-linter/dotenv-linter` | 2k |

---

## Complete Pre-commit Configuration

Below is a comprehensive `.pre-commit-config.yaml` that includes all recommended tools:

```yaml
# .pre-commit-config.yaml
# Generated: December 5, 2025

repos:
  # =============================================================================
  # General Hooks
  # =============================================================================
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: check-json
      - id: pretty-format-json
        args: [--autofix]
      - id: check-yaml
        args: [--allow-multiple-documents]
      - id: check-toml
      - id: end-of-file-fixer
      - id: trailing-whitespace

  # =============================================================================
  # Python
  # =============================================================================
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.14.10
    hooks:
      - id: ruff-check
        args: [--fix]
      - id: ruff-format

  # =============================================================================
  # Shell/Bash
  # =============================================================================
  - repo: https://github.com/koalaman/shellcheck-precommit
    rev: v0.11.0
    hooks:
      - id: shellcheck

  - repo: https://github.com/scop/pre-commit-shfmt
    rev: v3.12.0-2
    hooks:
      - id: shfmt

  # =============================================================================
  # Markdown
  # =============================================================================
  - repo: https://github.com/igorshubovych/markdownlint-cli
    rev: v0.47.0
    hooks:
      - id: markdownlint
        # Use markdownlint-fix for auto-fixing

  # =============================================================================
  # TOML
  # =============================================================================
  - repo: https://github.com/ComPWA/taplo-pre-commit
    rev: v0.9.3
    hooks:
      - id: taplo-format
      - id: taplo-lint

  # =============================================================================
  # YAML
  # =============================================================================
  - repo: https://github.com/adrienverge/yamllint
    rev: v1.37.1
    hooks:
      - id: yamllint
        # args: [-d, relaxed]  # Use relaxed preset if needed

  # =============================================================================
  # C/C++
  # =============================================================================
  - repo: https://github.com/pocc/pre-commit-hooks
    rev: v1.3.5
    hooks:
      - id: clang-format
        args: [--style=Google]
      - id: clang-tidy
      - id: cppcheck
        args: [--enable=all]

  # =============================================================================
  # Kotlin
  # =============================================================================
  - repo: https://github.com/macisamuele/language-formatters-pre-commit-hooks
    rev: v2.14.0
    hooks:
      - id: pretty-format-kotlin
        args: [--autofix]

  # =============================================================================
  # CMake
  # =============================================================================
  - repo: https://github.com/cheshirekow/cmake-format-precommit
    rev: v0.6.13
    hooks:
      - id: cmake-format
      - id: cmake-lint

  # =============================================================================
  # XML
  # =============================================================================
  - repo: https://github.com/lsst-ts/pre-commit-xmllint
    rev: v1.0.0
    hooks:
      - id: format-xmllint

  # =============================================================================
  # Environment Files (.env)
  # =============================================================================
  - repo: https://github.com/dotenv-linter/dotenv-linter
    rev: v4.0.0
    hooks:
      - id: dotenv-linter

  # =============================================================================
  # Local Hooks (for tools without pre-commit repos)
  # =============================================================================
  - repo: local
    hooks:
      # Dart
      - id: dart-format
        name: dart format
        entry: dart format --set-exit-if-changed
        language: system
        types: [dart]
      - id: dart-analyze
        name: dart analyze
        entry: dart analyze --fatal-infos
        language: system
        types: [dart]

      # Just
      - id: just-format-check
        name: just format check
        entry: just --fmt --check --unstable
        language: system
        files: justfile
        pass_filenames: false

      # AsciiDoc
      - id: asciidoctor-validate
        name: Validate AsciiDoc
        entry: asciidoctor -o /dev/null
        language: system
        types: [asciidoc]

      # INI
      - id: check-ini
        name: Check INI syntax
        entry: python -c "import configparser, sys; [configparser.ConfigParser().read(f) for f in sys.argv[1:]]"
        language: python
        types: [ini]
```

---

## Detailed Recommendations by File Type

### 1. Python (.py)

**Recommended Tool**: [Ruff](https://github.com/astral-sh/ruff)

**Why Ruff?**
- 10-100x faster than alternatives (written in Rust)
- All-in-one: replaces Flake8, isort, Black, and 50+ other tools
- Active development by Astral (same team as uv)
- 35k+ GitHub stars

**Configuration**:
```yaml
- repo: https://github.com/astral-sh/ruff-pre-commit
  rev: v0.14.10
  hooks:
    - id: ruff-check
      args: [--fix]
    - id: ruff-format
```

---

### 2. Shell/Bash (.sh, .bash, .bats)

**Recommended Tools**: [ShellCheck](https://github.com/koalaman/shellcheck) + [shfmt](https://github.com/mvdan/sh)

**Why this combination?**
- ShellCheck: Industry standard for shell linting (38.8k stars)
- shfmt: Standard shell formatter, written in Go for speed

**Configuration**:
```yaml
- repo: https://github.com/koalaman/shellcheck-precommit
  rev: v0.11.0
  hooks:
    - id: shellcheck

- repo: https://github.com/scop/pre-commit-shfmt
  rev: v3.12.0-2
  hooks:
    - id: shfmt
```

---

### 3. Markdown (.md)

**Recommended Tool**: [markdownlint-cli](https://github.com/igorshubovych/markdownlint-cli)

**Why markdownlint-cli?**
- Used by 57,000+ projects
- Auto-fix support available
- Comprehensive rule set

**Configuration**:
```yaml
- repo: https://github.com/igorshubovych/markdownlint-cli
  rev: v0.47.0
  hooks:
    - id: markdownlint
```

---

### 4. TOML (.toml)

**Recommended Tool**: [Taplo](https://github.com/tamasfe/taplo)

**Why Taplo?**
- All-in-one formatting and linting
- Written in Rust for performance
- TOML v1.0.0 compliant

**Configuration**:
```yaml
- repo: https://github.com/ComPWA/taplo-pre-commit
  rev: v0.9.3
  hooks:
    - id: taplo-format
    - id: taplo-lint
```

---

### 5. JSON (.json)

**Recommended Tool**: [pre-commit-hooks](https://github.com/pre-commit/pre-commit-hooks)

**Why pre-commit-hooks?**
- Official hooks maintained by pre-commit team
- Simple setup, no additional dependencies

**Configuration**:
```yaml
- repo: https://github.com/pre-commit/pre-commit-hooks
  rev: v5.0.0
  hooks:
    - id: check-json
    - id: pretty-format-json
      args: [--autofix]
```

---

### 6. YAML (.yaml, .yml)

**Recommended Tool**: [yamllint](https://github.com/adrienverge/yamllint)

**Why yamllint?**
- Used by 25,000+ projects
- Comprehensive checks (syntax + cosmetic)
- 100% test coverage

**Configuration**:
```yaml
- repo: https://github.com/adrienverge/yamllint
  rev: v1.37.1
  hooks:
    - id: yamllint
```

---

### 7. C++ (.cpp, .hpp, .h)

**Recommended Tools**: [clang-format](https://clang.llvm.org/docs/ClangFormat.html) + [clang-tidy](https://clang.llvm.org/extra/clang-tidy/)

**Why this combination?**
- Industry standard LLVM-based tools
- Comprehensive static analysis
- Multiple style presets (Google, LLVM, Mozilla, etc.)

**Configuration**:
```yaml
- repo: https://github.com/pocc/pre-commit-hooks
  rev: v1.3.5
  hooks:
    - id: clang-format
      args: [--style=Google]
    - id: clang-tidy
    - id: cppcheck
      args: [--enable=all]
```

---

### 8. Dart (.dart)

**Recommended Tools**: Built-in `dart format` + `dart analyze`

**Why built-in tools?**
- Official Dart SDK tools
- No additional dependencies
- Follows Effective Dart guidelines

**Configuration**:
```yaml
- repo: local
  hooks:
    - id: dart-format
      name: dart format
      entry: dart format --set-exit-if-changed
      language: system
      types: [dart]
    - id: dart-analyze
      name: dart analyze
      entry: dart analyze --fatal-infos
      language: system
      types: [dart]
```

---

### 9. Kotlin (.kt, .kts)

**Recommended Tool**: [ktlint](https://github.com/pinterest/ktlint)

**Why ktlint?**
- All-in-one formatter and linter
- 6.6k stars, maintained by Pinterest
- No configuration required

**Configuration**:
```yaml
- repo: https://github.com/macisamuele/language-formatters-pre-commit-hooks
  rev: v2.14.0
  hooks:
    - id: pretty-format-kotlin
      args: [--autofix]
```

---

### 10. AsciiDoc (.adoc)

**Recommended Tools**: asciidoctor (validation) + [asciidoc-linter](https://github.com/docToolchain/asciidoc-linter)

**Note**: Pre-commit integration for asciidoc-linter is pending (issue #22).

**Configuration**:
```yaml
- repo: local
  hooks:
    - id: asciidoctor-validate
      name: Validate AsciiDoc
      entry: asciidoctor -o /dev/null
      language: system
      types: [asciidoc]
```

---

### 11. CMake (CMakeLists.txt)

**Recommended Tool**: [cmakelang](https://github.com/cheshirekow/cmake_format)

**Why cmakelang?**
- All-in-one: cmake-format, cmake-lint, cmake-annotate
- 1.1k stars, widely adopted
- Configurable via JSON, YAML, or Python

**Configuration**:
```yaml
- repo: https://github.com/cheshirekow/cmake-format-precommit
  rev: v0.6.13
  hooks:
    - id: cmake-format
    - id: cmake-lint
```

---

### 12. Just (justfile)

**Recommended Tool**: Built-in `just --fmt`

**Why built-in?**
- Official Just formatter
- No additional dependencies
- Canonical formatting style

**Note**: Requires `--unstable` flag.

**Configuration**:
```yaml
- repo: local
  hooks:
    - id: just-format-check
      name: just format check
      entry: just --fmt --check --unstable
      language: system
      files: justfile
      pass_filenames: false
```

---

### 13. INI (.ini)

**Recommended Tool**: Python `configparser`

**Why configparser?**
- Built into Python standard library
- Simple syntax validation

**Configuration**:
```yaml
- repo: local
  hooks:
    - id: check-ini
      name: Check INI syntax
      entry: python -c "import configparser, sys; [configparser.ConfigParser().read(f) for f in sys.argv[1:]]"
      language: python
      types: [ini]
```

---

### 14. XML (.xml)

**Recommended Tool**: [xmllint](http://xmlsoft.org/xmllint.html)

**Why xmllint?**
- Standard XML tool from libxml2
- Well-established and reliable

**Configuration**:
```yaml
- repo: https://github.com/lsst-ts/pre-commit-xmllint
  rev: v1.0.0
  hooks:
    - id: format-xmllint
```

---

### 15. Environment Files (.env)

**Recommended Tool**: [dotenv-linter](https://github.com/dotenv-linter/dotenv-linter)

**Why dotenv-linter?**
- Lightning-fast (written in Rust, 60x faster than alternatives)
- 2k stars, 94 contributors
- 14 built-in checks
- Supports check, fix, and diff commands

**Configuration**:
```yaml
- repo: https://github.com/dotenv-linter/dotenv-linter
  rev: v4.0.0
  hooks:
    - id: dotenv-linter
```

---

## Installation Requirements

### System Dependencies

Some tools require system-level installation:

| Tool | Installation Command |
|------|---------------------|
| ShellCheck | `apt install shellcheck` or `brew install shellcheck` |
| shfmt | `go install mvdan.cc/sh/v3/cmd/shfmt@latest` |
| clang-format | `apt install clang-format` or `brew install clang-format` |
| clang-tidy | `apt install clang-tidy` or `brew install llvm` |
| xmllint | `apt install libxml2-utils` or `brew install libxml2` |
| asciidoctor | `gem install asciidoctor` or `apt install asciidoctor` |
| just | `cargo install just` or `brew install just` |
| dotenv-linter | `cargo install dotenv-linter` |
| Dart SDK | [dart.dev/get-dart](https://dart.dev/get-dart) |

### Python Dependencies

For Python-based tools, install via pip:

```bash
pip install ruff cmakelang
```

### Node.js Dependencies

For Node-based tools:

```bash
npm install -g markdownlint-cli
```

---

## Conclusion

This report provides a comprehensive set of recommendations for formatting and linting tools across all file types in the cookiecutter templates. The recommended tools were selected based on:

1. **Pre-commit integration** - All tools have native or easy pre-commit support
2. **Community adoption** - Widely used tools with active maintenance
3. **Performance** - Fast tools (many written in Rust or Go)
4. **Ease of use** - Minimal configuration required

For detailed research on each tool including alternatives considered, see [`formatting-linting-research.md`](formatting-linting-research.md).
