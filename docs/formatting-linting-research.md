# Formatting and Linting Tools Research

**Research Date**: December 5, 2025

This document contains research on formatting and linting tools for each file type present in the cookiecutter templates.

---

## 1. Python (.py)

### Best Practices
- Use automated formatters to ensure consistent code style
- Integrate linting into pre-commit hooks for early error detection
- Use type checkers for catching type-related bugs before runtime
- Follow PEP 8 style guidelines

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **Ruff** | Extremely fast Python linter and formatter written in Rust (10-100x faster than alternatives) | ✅ `ruff-format` |
| **Black** | Opinionated code formatter | ✅ |
| **autopep8** | Formats code to conform to PEP 8 | ✅ |
| **YAPF** | Yet Another Python Formatter by Google | ✅ |
| **isort** | Sorts imports alphabetically and by section | ✅ |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **Ruff** | Fast linter that replaces Flake8, isort, and many others | ✅ `ruff-check` |
| **Pylint** | Thorough analysis with configurable rules | ✅ |
| **Flake8** | Combines multiple linters (pyflakes, pycodestyle, mccabe) | ✅ |
| **Pyflakes** | Lightweight, focuses on logical errors | ✅ |
| **Pylama** | Runs several linters at once | ✅ |

### Type Checkers
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **mypy** | Static type checker | ✅ |
| **Pyright** | Fast type checker by Microsoft | ✅ |
| **Pyre** | Type checker by Meta, good for large projects | ✅ |

### Security Scanners
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **Bandit** | Scans for common security flaws | ✅ |
| **Safety** | Checks for known vulnerabilities in dependencies | ✅ |
| **GuardDog** | Scans packages before installation | ✅ |

### Optimal Choice for Pre-commit
**Ruff** is the recommended tool because:
1. **Speed**: 10-100x faster than alternatives (written in Rust)
2. **All-in-one**: Replaces Flake8, isort, Black, and many other tools
3. **Easy integration**: Official pre-commit hooks available
4. **Active development**: Maintained by Astral (same team as uv)
5. **Community support**: Rapidly growing adoption

#### Pre-commit Configuration
```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.14.10
    hooks:
      # Run the linter with auto-fix
      - id: ruff-check
        args: [ --fix ]
      # Run the formatter
      - id: ruff-format
```

### Sources
1. https://content.techgig.com/career-advice/essential-python-code-quality-tools-for-developer... (Jun 7, 2025)
2. https://medium.com/@kutayeroglu/automate-python-formatting-with-ruff-and-pre-commit-b6... (Apr 30, 2025)
3. https://docs.astral.sh/ruff/integrations/#pre-commit (Official Ruff Documentation)
4. https://github.com/astral-sh/ruff (GitHub Repository)

---

## 2. Shell/Bash (.sh, .bash, .bats)

### Best Practices
- Follow Google's Bash Style Guide
- Use static analysis to catch common errors before runtime
- Automate formatting for consistent style across team
- Support POSIX Shell, Bash, and mksh

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **shfmt** | Shell parser, formatter, and interpreter written in Go | ✅ `shfmt` |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **ShellCheck** | Static analysis tool for shell scripts (38.8k GitHub stars) | ✅ `shellcheck` |

### Optimal Choice for Pre-commit
Use both **ShellCheck** (linting) and **shfmt** (formatting):

1. **ShellCheck**: Industry standard for shell script linting
   - Catches common errors, bugs, and bad practices
   - Provides helpful suggestions and explanations
   - Widely adopted (38.8k GitHub stars)

2. **shfmt**: The standard shell formatter
   - Supports POSIX Shell, Bash, and mksh
   - Written in Go for speed
   - Consistent formatting across projects

#### Pre-commit Configuration
```yaml
repos:
  # Shell script linting
  - repo: https://github.com/koalaman/shellcheck-precommit
    rev: v0.11.0
    hooks:
      - id: shellcheck
        # args: ["--severity=warning"]  # Optionally only show warnings+

  # Shell script formatting
  - repo: https://github.com/scop/pre-commit-shfmt
    rev: v3.12.0-2
    hooks:
      - id: shfmt  # prebuilt upstream executable
```

### Sources
1. https://github.com/koalaman/shellcheck (38.8k stars)
2. https://github.com/mvdan/sh (8.4k stars) - shfmt
3. https://github.com/koalaman/shellcheck-precommit
4. https://github.com/scop/pre-commit-shfmt
5. https://microsoft.github.io/code-with-engineering-playbook/code-reviews/recipes/bash/

---

## 3. Markdown (.md)

### Best Practices
- Use consistent heading styles
- Ensure proper list formatting
- Check for broken links
- Maintain consistent line lengths

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **Prettier** | Opinionated code formatter (supports Markdown) | ⚠️ `mirrors-prettier` archived |
| **mdformat** | Python-based Markdown formatter | ✅ |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **markdownlint-cli** | Node-based Markdown linter (986 stars, 57k+ users) | ✅ `markdownlint`, `markdownlint-fix` |
| **pymarkdownlnt** | Python-based Markdown linter | ✅ |

### Optimal Choice for Pre-commit
**markdownlint-cli** is recommended for linting:
1. **Widely adopted**: Used by 57,000+ projects
2. **Active maintenance**: Regular updates (v0.47.0)
3. **Auto-fix support**: `markdownlint-fix` hook available
4. **Comprehensive rules**: Checks style of Markdown/CommonMark files

Note: The `pre-commit/mirrors-prettier` repository was archived on Apr 11, 2024. Consider using `mdformat` for Python-based formatting or running Prettier via npm.

#### Pre-commit Configuration
```yaml
repos:
  # Markdown linting
  - repo: https://github.com/igorshubovych/markdownlint-cli
    rev: v0.47.0
    hooks:
      - id: markdownlint
        # Or use markdownlint-fix for auto-fixing
        # - id: markdownlint-fix
```

### Sources
1. https://github.com/igorshubovych/markdownlint-cli (986 stars)
2. https://prettier.io/docs/precommit
3. https://github.com/pre-commit/mirrors-prettier (archived)

---

## 4. TOML (.toml)

### Best Practices
- Use consistent formatting for tables and arrays
- Validate syntax to catch errors early
- Maintain proper indentation and alignment

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **Taplo** | TOML toolkit written in Rust (2.1k stars) | ✅ `taplo-format` |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **Taplo** | TOML linter and validator | ✅ `taplo-lint` |
| **check-toml** | Basic TOML syntax validation | ✅ (pre-commit-hooks) |

### Optimal Choice for Pre-commit
**Taplo** is recommended for both formatting and linting:
1. **All-in-one**: Provides both formatting and linting
2. **Written in Rust**: Fast performance
3. **Active development**: v0.9.3 released Aug 19, 2024
4. **TOML v1.0.0 compliant**: Full specification support
5. **VS Code extension**: Available for editor integration

#### Pre-commit Configuration
```yaml
repos:
  # TOML formatting and linting
  - repo: https://github.com/ComPWA/taplo-pre-commit
    rev: v0.9.3
    hooks:
      - id: taplo-format
      - id: taplo-lint
```

Alternative for basic validation only:
```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: check-toml
```

### Sources
1. https://github.com/tamasfe/taplo (2.1k stars)
2. https://github.com/ComPWA/taplo-pre-commit (31 stars)
3. https://taplo.tamasfe.dev/ (Official documentation)
4. https://github.com/pre-commit/pre-commit-hooks

---

## 5. JSON (.json)

### Best Practices
- Validate JSON syntax before committing
- Use consistent formatting (indentation, trailing commas)
- Check for duplicate keys

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **Prettier** | Opinionated code formatter | ⚠️ mirrors archived |
| **jq** | Command-line JSON processor | Manual setup |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **check-json** | Validates JSON syntax | ✅ (pre-commit-hooks) |
| **pretty-format-json** | Formats JSON files | ✅ (pre-commit-hooks) |

### Optimal Choice for Pre-commit
Use **pre-commit-hooks** for JSON validation:
1. **Official hooks**: Maintained by pre-commit team
2. **Simple setup**: No additional dependencies
3. **Widely used**: Part of standard pre-commit-hooks package

#### Pre-commit Configuration
```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: check-json
      - id: pretty-format-json
        args: [--autofix]
```

### Sources
1. https://github.com/pre-commit/pre-commit-hooks (6.3k stars)

---

## 6. YAML (.yaml, .yml)

### Best Practices
- Validate YAML syntax
- Check for cosmetic issues (indentation, line length, trailing spaces)
- Ensure consistent document structure
- Avoid duplicate keys

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **yamlfmt** | YAML formatter using ruamel.yaml | ✅ `yamlfmt` |
| **Prettier** | Opinionated code formatter | ⚠️ mirrors archived |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **yamllint** | YAML linter (3.3k stars, 25k users) | ✅ `yamllint` |
| **check-yaml** | Basic YAML syntax validation | ✅ (pre-commit-hooks) |

### Optimal Choice for Pre-commit
**yamllint** is recommended for linting:
1. **Widely adopted**: Used by 25,000+ projects
2. **Comprehensive checks**: Syntax + cosmetic issues (line length, indentation, trailing spaces)
3. **Active development**: v1.37.1 released May 4, 2025
4. **100% test coverage**: Well-tested codebase
5. **Configurable**: Supports custom rules and presets (relaxed, default, strict)

#### Pre-commit Configuration
```yaml
repos:
  # YAML linting
  - repo: https://github.com/adrienverge/yamllint
    rev: v1.37.1
    hooks:
      - id: yamllint
        # args: [-d, relaxed]  # Use relaxed preset

  # Basic YAML validation (alternative/additional)
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: check-yaml
        args: [--allow-multiple-documents]
```

For YAML formatting, consider:
```yaml
repos:
  - repo: https://github.com/jumanjihouse/pre-commit-hook-yamlfmt
    rev: 0.2.3
    hooks:
      - id: yamlfmt
```

### Sources
1. https://github.com/adrienverge/yamllint (3.3k stars)
2. https://yamllint.readthedocs.io/
3. https://github.com/pre-commit/pre-commit-hooks
4. https://github.com/jumanjihouse/pre-commit-hook-yamlfmt (76 stars)

---

## 7. C++ (.cpp, .hpp, .h)

### Best Practices
- Use consistent code formatting across the team
- Apply static analysis to catch bugs early
- Follow style guides (Google, LLVM, Mozilla, etc.)
- Check for include dependencies

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **clang-format** | LLVM-based code formatter | ✅ `clang-format` |
| **uncrustify** | Highly configurable C/C++ formatter | ✅ `uncrustify` |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **clang-tidy** | LLVM-based static analyzer | ✅ `clang-tidy` |
| **cppcheck** | Static analysis for C/C++ | ✅ `cppcheck` |
| **cpplint** | Google C++ style checker | ✅ `cpplint` |
| **oclint** | Static code analyzer | ✅ `oclint` |
| **include-what-you-use** | Header dependency analyzer | ✅ `include-what-you-use` |

### Optimal Choice for Pre-commit
Use **pocc/pre-commit-hooks** which provides all major C/C++ tools:
1. **Comprehensive**: Includes clang-format, clang-tidy, cppcheck, cpplint, and more
2. **376 stars**: Well-maintained and widely used
3. **Cross-platform**: Works on Linux, macOS, Windows
4. **Version enforcement**: Can enforce specific tool versions

Recommended combination:
- **clang-format** for formatting (with style like Google, LLVM, etc.)
- **clang-tidy** for comprehensive static analysis

#### Pre-commit Configuration
```yaml
repos:
  - repo: https://github.com/pocc/pre-commit-hooks
    rev: v1.3.5
    hooks:
      # Formatting
      - id: clang-format
        args: [--style=Google]  # or LLVM, Mozilla, Chromium, Microsoft
      # Static analysis
      - id: clang-tidy
      # Additional linting
      - id: cppcheck
        args: [--enable=all]
```

Full configuration with all available hooks:
```yaml
repos:
  - repo: https://github.com/pocc/pre-commit-hooks
    rev: v1.3.5
    hooks:
      - id: clang-format
        args: [--style=Google]
      - id: clang-tidy
      - id: oclint
      - id: uncrustify
      - id: cppcheck
      - id: cpplint
      - id: include-what-you-use
```

### Sources
1. https://github.com/pocc/pre-commit-hooks (376 stars)
2. https://clang.llvm.org/docs/ClangFormat.html
3. https://clang.llvm.org/extra/clang-tidy/

---

## 8. Dart (.dart)

### Best Practices
- Use `dart format` for consistent code style
- Use `dart analyze` for static analysis
- Follow Effective Dart guidelines
- Use `analysis_options.yaml` for project-specific rules

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **dart format** | Built-in Dart formatter | Via dart_pre_commit |
| **dart_pre_commit** | Pre-commit hooks for Dart | ✅ |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **dart analyze** | Built-in Dart analyzer | Via dart_pre_commit |
| **dart_pre_commit** | Comprehensive Dart hooks (v6.1.0) | ✅ |

### Optimal Choice for Pre-commit
**dart_pre_commit** package is recommended:
1. **Comprehensive**: Format, analyze, Flutter compatibility, outdated check
2. **Active development**: v6.1.0 released Nov 2025
3. **Cross-platform**: Linux, macOS, Windows support
4. **OSV-Scanner**: Security vulnerability scanning included

Available tasks in dart_pre_commit:
- **Format task** - Dart code formatting
- **Analyze Task** - Static analysis
- **Flutter Compatibility Task** - Flutter-specific checks
- **Outdated Task** - Dependency freshness
- **Pull Up Dependencies Task** - Dependency management
- **OSV-Scanner Task** - Security scanning

#### Pre-commit Configuration
First, add to `pubspec.yaml`:
```yaml
dev_dependencies:
  dart_pre_commit: ^6.1.0
```

Then configure `.pre-commit-config.yaml`:
```yaml
repos:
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

Or use dart_pre_commit's git_hooks integration:
```yaml
# In pubspec.yaml
dev_dependencies:
  dart_pre_commit: ^6.1.0
  git_hooks: ^0.6.0
```

### Sources
1. https://pub.dev/packages/dart_pre_commit (26 likes, 5.81k downloads)
2. https://github.com/Skycoder42/dart_pre_commit (13 stars)
3. https://dart.dev/tools/dart-format
4. https://dart.dev/tools/dart-analyze

---

## 9. AsciiDoc (.adoc)

### Best Practices
- Validate AsciiDoc syntax
- Check for broken cross-references
- Ensure consistent formatting
- Enforce heading structure and whitespace rules

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **asciidoctor** | AsciiDoc processor (can validate) | Manual setup |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **asciidoc-linter** | Python-based AsciiDoc linter (10 stars) | ⚠️ Feature request pending |
| **asciidoctor** | Validates AsciiDoc syntax during processing | Manual setup |
| **vale** | Prose linter (supports AsciiDoc) | ✅ |

### Optimal Choice for Pre-commit
AsciiDoc has limited dedicated linting tools. Options include:

1. **asciidoc-linter** (docToolchain/asciidoc-linter)
   - Python-based command-line tool
   - Checks for common issues and style violations
   - Enforces rules for heading structure, formatting, whitespace, image usage
   - Pre-commit integration requested (issue #22, Mar 2025)

2. **asciidoctor** - Run as a validation step (check for errors)

3. **vale** - Prose linter that supports AsciiDoc for style checking

#### Pre-commit Configuration
```yaml
repos:
  # AsciiDoc validation using asciidoctor
  - repo: local
    hooks:
      - id: asciidoctor-validate
        name: Validate AsciiDoc
        entry: asciidoctor -o /dev/null
        language: system
        types: [asciidoc]

  # Alternative: asciidoc-linter (Python-based)
  - repo: local
    hooks:
      - id: asciidoc-lint
        name: AsciiDoc Linter
        entry: python -m asciidoc_linter
        language: python
        types: [asciidoc]
        additional_dependencies: [asciidoc-linter]

  # Optional: Prose linting with vale
  - repo: https://github.com/errata-ai/vale
    rev: v3.9.0
    hooks:
      - id: vale
        types: [asciidoc]
```

### Sources
1. https://github.com/docToolchain/asciidoc-linter (10 stars)
2. https://asciidoctor.org/
3. https://vale.sh/ (Prose linter)

---

## 10. Kotlin (.kt, .kts)

### Best Practices
- Use consistent code style (Kotlin coding conventions)
- Apply static analysis to catch bugs early
- Use `.editorconfig` for editor-agnostic settings

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **ktlint** | Anti-bikeshedding Kotlin linter with built-in formatter (6.6k stars) | ✅ |
| **ktfmt** | Kotlin formatter by Facebook | Manual setup |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **ktlint** | Kotlin linter with built-in formatter | ✅ |
| **detekt** | Static code analysis for Kotlin | ✅ |

### Optimal Choice for Pre-commit
**ktlint** is recommended for both formatting and linting:
1. **All-in-one**: Built-in formatter and linter
2. **6.6k stars**: Widely adopted, maintained by Pinterest
3. **No configuration required**: Works out of the box
4. **Active development**: v1.8.0 released Nov 14, 2025
5. **.editorconfig support**: Respects editor settings

For additional static analysis, add **detekt**.

#### Pre-commit Configuration
```yaml
repos:
  # ktlint for formatting and linting
  - repo: https://github.com/macisamuele/language-formatters-pre-commit-hooks
    rev: v2.14.0
    hooks:
      - id: pretty-format-kotlin
        args: [--autofix]

  # Alternative: Direct ktlint usage
  - repo: local
    hooks:
      - id: ktlint
        name: ktlint
        entry: ktlint --format
        language: system
        types: [kotlin]
```

For detekt (additional static analysis):
```yaml
repos:
  - repo: https://github.com/detekt/detekt
    rev: v1.23.7
    hooks:
      - id: detekt
```

### Sources
1. https://github.com/pinterest/ktlint (6.6k stars)
2. https://pinterest.github.io/ktlint/
3. https://detekt.dev/

---

## 11. CMake (CMakeLists.txt)

### Best Practices
- Use consistent formatting for CMake listfiles
- Validate CMake syntax
- Follow CMake best practices for modern CMake (3.x+)

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **cmake-format** | CMake listfile formatter (1.1k stars) | ✅ |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **cmake-lint** | CMake listfile linter | ✅ |

### Optimal Choice for Pre-commit
**cmakelang** package (cheshirekow/cmake_format) is recommended:
1. **All-in-one**: Provides cmake-format, cmake-lint, cmake-annotate, ctest-to
2. **1.1k stars**: Widely adopted
3. **Configurable**: Supports JSON, YAML, or Python config files
4. **GPL-3.0 license**: Open source

Install via: `pip install cmakelang`

Note: The Takishima/cmake-pre-commit-hooks (30 stars) provides pre-commit hooks for C/C++ linters in CMake-based projects (clang-format, clang-tidy, cppcheck), but is for C++ files, not CMakeLists.txt formatting.

#### Pre-commit Configuration
```yaml
repos:
  # CMake formatting and linting
  - repo: https://github.com/cheshirekow/cmake-format-precommit
    rev: v0.6.13
    hooks:
      - id: cmake-format
      - id: cmake-lint

  # Alternative: Local setup
  - repo: local
    hooks:
      - id: cmake-format
        name: cmake-format
        entry: cmake-format -i
        language: python
        types: [cmake]
        additional_dependencies: [cmakelang]
      - id: cmake-lint
        name: cmake-lint
        entry: cmake-lint
        language: python
        types: [cmake]
        additional_dependencies: [cmakelang]
```

### Sources
1. https://github.com/cheshirekow/cmake_format (1.1k stars)
2. https://cmake-format.readthedocs.io/
3. https://github.com/Takishima/cmake-pre-commit-hooks (30 stars)

---

## 12. Just (justfile, .just)

### Best Practices
- Use consistent formatting for justfiles
- Follow Just's canonical formatting style
- Validate justfile syntax

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **just --fmt** | Built-in formatter (currently unstable) | Manual setup |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **just --fmt --check** | Check mode for formatting | Manual setup |

### Optimal Choice for Pre-commit
Use **just --fmt** (built-in formatter):
1. **Built-in**: No additional dependencies
2. **Official**: Maintained by Just project (29.6k stars)
3. **Canonical formatting**: Consistent whitespace and newlines

Note: The `--fmt` flag is currently marked as unstable and requires `--unstable` flag.

#### Pre-commit Configuration
```yaml
repos:
  - repo: local
    hooks:
      - id: just-format
        name: just format
        entry: just --fmt --unstable
        language: system
        files: justfile
        pass_filenames: false
      - id: just-format-check
        name: just format check
        entry: just --fmt --check --unstable
        language: system
        files: justfile
        pass_filenames: false
```

### Sources
1. https://github.com/casey/just (29.6k stars)
2. https://just.systems/man/en/formatting-and-dumping-justfiles.html

---

## 13. INI (.ini)

### Best Practices
- Validate INI syntax
- Check for duplicate sections/keys
- Ensure consistent formatting

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| No dedicated tools | INI files are simple and rarely need formatting | - |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **Python configparser** | Can validate INI syntax | Manual setup |

### Optimal Choice for Pre-commit
INI files have limited dedicated tooling due to their simplicity. Options:

1. **Custom Python script** using `configparser` for validation
2. **EditorConfig** for basic formatting rules

#### Pre-commit Configuration
```yaml
repos:
  - repo: local
    hooks:
      - id: check-ini
        name: Check INI syntax
        entry: python -c "import configparser, sys; [configparser.ConfigParser().read(f) for f in sys.argv[1:]]"
        language: python
        types: [ini]
```

### Sources
1. https://docs.python.org/3/library/configparser.html

---

## 14. XML (.xml)

### Best Practices
- Validate XML syntax (well-formedness)
- Validate against schema (XSD) if available
- Use consistent formatting (indentation)

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **xmllint** | libxml2-based XML tool | ✅ `format-xmllint` |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **xmllint** | XML syntax validation | ✅ `check-xmllint` |

### Optimal Choice for Pre-commit
**lsst-ts/pre-commit-xmllint** is recommended:
1. **Uses xmllint**: Standard XML tool from libxml2
2. **Two hooks**: `format-xmllint` (format) and `check-xmllint` (validate)
3. **Simple setup**: Shell-based, no complex dependencies

#### Pre-commit Configuration
```yaml
repos:
  - repo: https://github.com/lsst-ts/pre-commit-xmllint
    rev: v1.0.0
    hooks:
      - id: format-xmllint  # Formats XML files
      # Or use check-xmllint for validation only (not recommended by maintainers)
```

Note: The maintainers recommend using `format-xmllint` over `check-xmllint`.

### Sources
1. https://github.com/lsst-ts/pre-commit-xmllint (5 stars)
2. http://xmlsoft.org/xmllint.html

---

## 15. Environment Files (.env, .env.example)

### Best Practices
- Validate .env file syntax
- Check for common issues (duplicated keys, incorrect delimiters)
- Ensure keys are uppercase
- Compare .env with .env.example for missing keys
- Never commit sensitive values (use .env.example as template)

### Formatting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **dotenv-linter** | Lightning-fast .env linter with fix command (2k stars) | ✅ `dotenv-linter` |

### Linting Tools
| Tool | Description | Pre-commit Support |
|------|-------------|-------------------|
| **dotenv-linter** | Comprehensive .env linter written in Rust | ✅ `dotenv-linter` |

### Optimal Choice for Pre-commit
**dotenv-linter** (dotenv-linter/dotenv-linter) is the recommended tool:
1. **Lightning-fast**: Written in Rust, 60x faster than alternatives
2. **2k stars**: Widely adopted, 94 contributors
3. **Comprehensive checks**: 14 built-in checks including:
   - Duplicated key
   - Ending blank line
   - Extra blank line
   - Incorrect delimiter
   - Key without value
   - Leading character
   - Lowercase key
   - Quote character
   - Schema violation
   - Space character
   - Substitution key
   - Trailing whitespace
   - Unordered key
   - Value without quotes
4. **Three commands**: `check`, `fix`, and `diff`
5. **Active development**: v4.0.0 released Oct 18, 2025
6. **MIT license**: Open source

Install via: `cargo install dotenv-linter` or use pre-built binaries

#### Pre-commit Configuration
```yaml
repos:
  - repo: https://github.com/dotenv-linter/dotenv-linter
    rev: v4.0.0
    hooks:
      - id: dotenv-linter
```

For auto-fixing issues:
```yaml
repos:
  - repo: local
    hooks:
      - id: dotenv-linter-fix
        name: dotenv-linter fix
        entry: dotenv-linter fix
        language: system
        types: [file]
        files: \.env.*$
```

### Sources
1. https://github.com/dotenv-linter/dotenv-linter (2k stars)
2. https://crates.io/crates/dotenv-linter
3. https://dotenv-linter.github.io/

---
