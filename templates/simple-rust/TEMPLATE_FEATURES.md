# TEMPLATE_FEATURES: simple-rust

Date: 2025-01-12

This document enumerates all improvements this template brings over a bare Cargo project and provides a precise feature manifest with pointers to the scaffolded files and configurations.

## What this template provides at a glance

- Modern Rust project structure with library and binary targets.
- cargo-nextest for fast, parallel test execution.
- cargo-llvm-cov for code coverage reporting.
- cargo-audit and cargo-deny for security and license auditing.
- rustfmt and clippy configuration for consistent code style.
- Prek hooks for automated quality checks (formatting, linting, security).
- Justfile with reproducible, idempotent tasks: setup, build, test, format, validate, lint, audit, clean.
- Spack or mise-en-place for Rust toolchain provisioning.
- Post-generation hook bootstrapping git and writing a Next steps log.

## Improvements over "cargo new"

- Project structure and organization
  - Separate library (`src/lib.rs`) and binary (`src/main.rs`) targets.
  - Integration tests in `tests/` directory.
  - Scripts directory for toolchain provisioning and package verification.

- Testing infrastructure
  - [cargo-nextest](https://nexte.st/) for fast, parallel test execution.
  - Configuration in [.config/nextest.toml](templates/simple-rust/{{cookiecutter.project_slug}}/.config/nextest.toml).
  - Doc tests via `cargo test --doc`.
  - Coverage reporting via cargo-llvm-cov.

- Code quality automation
  - rustfmt configuration in [rustfmt.toml](templates/simple-rust/{{cookiecutter.project_slug}}/rustfmt.toml).
  - clippy configuration in [clippy.toml](templates/simple-rust/{{cookiecutter.project_slug}}/clippy.toml).
  - Pre-commit pipeline in [.pre-commit-config.yaml](templates/simple-rust/{{cookiecutter.project_slug}}/.pre-commit-config.yaml) with:
    - Core pre-commit hooks (EOF, whitespace, shebang checks, merge conflicts).
    - Secret scanning with ripsecrets.
    - Spell checking with codespell and typos.
    - Shell script formatting with shfmt and linting with shellcheck.
    - Markdown linting with markdownlint.
    - TOML formatting and linting with taplo.
    - YAML formatting with yamlfix and linting with yamllint.
    - Rust formatting with cargo fmt, linting with clippy, and cargo check.
    - Justfile formatting.

- Security auditing
  - [cargo-audit](https://github.com/rustsec/rustsec/tree/main/cargo-audit) for vulnerability scanning.
  - [cargo-deny](https://github.com/EmbarkStudios/cargo-deny) for license and dependency checks.
  - Configuration in [deny.toml](templates/simple-rust/{{cookiecutter.project_slug}}/deny.toml).

- Reproducible developer workflow
  - [justfile](templates/simple-rust/{{cookiecutter.project_slug}}/justfile) commands wrap common flows:
    - setup: provision Rust toolchain and install prek hooks.
    - build: compile the project.
    - build-release: compile with optimizations.
    - test: run tests with nextest.
    - test-doc: run doc tests.
    - test-all: run all tests.
    - format: format code with rustfmt and prek hooks.
    - validate: run all prek hooks.
    - lint: run clippy linting.
    - audit: run security audit (cargo-audit + cargo-deny).
    - coverage-report: generate HTML coverage report.
    - coverage-check: verify coverage threshold.
    - package: build release binary.
    - test-package: verify release binary.
    - clean: remove build artifacts.
    - upgrade-dependencies: update all dependencies.

- Toolchain provisioning
  - [spack.yaml](templates/simple-rust/{{cookiecutter.project_slug}}/spack.yaml) for Spack-based provisioning.
  - [mise.toml](templates/simple-rust/{{cookiecutter.project_slug}}/mise.toml) for mise-en-place provisioning.
  - [scripts/rust-ensure.sh](templates/simple-rust/{{cookiecutter.project_slug}}/scripts/rust-ensure.sh) for automatic toolchain detection and provisioning.
  - [scripts/install-cargo-tools.sh](templates/simple-rust/{{cookiecutter.project_slug}}/scripts/install-cargo-tools.sh) for cargo tool installation.

- VCS hygiene
  - Comprehensive [.gitignore](templates/simple-rust/{{cookiecutter.project_slug}}/.gitignore) for Rust build artifacts, editor files, and OS artifacts.

- Post-generation guidance
  - Hook writes .cookiecutter_postgen.log with next steps.
  - Optionally initializes a git repository.
  - Makes shell scripts executable automatically.

## Feature manifest (files and capabilities)

- Cookiecutter context
  - [cookiecutter.json](templates/simple-rust/cookiecutter.json): variables for project naming, description, author, email, Rust version, edition.

- Project structure
  - [src/lib.rs](templates/simple-rust/{{cookiecutter.project_slug}}/src/lib.rs): Library code with example functions and tests.
  - [src/main.rs](templates/simple-rust/{{cookiecutter.project_slug}}/src/main.rs): CLI entrypoint.
  - [tests/integration_test.rs](templates/simple-rust/{{cookiecutter.project_slug}}/tests/integration_test.rs): Integration tests.
  - [scripts/rust-ensure.sh](templates/simple-rust/{{cookiecutter.project_slug}}/scripts/rust-ensure.sh): Rust toolchain provisioning.
  - [scripts/install-cargo-tools.sh](templates/simple-rust/{{cookiecutter.project_slug}}/scripts/install-cargo-tools.sh): Cargo tools installation.
  - [scripts/test-package.sh](templates/simple-rust/{{cookiecutter.project_slug}}/scripts/test-package.sh): Package verification script.

- Build configuration
  - [Cargo.toml](templates/simple-rust/{{cookiecutter.project_slug}}/Cargo.toml): Project manifest with library and binary targets, lints configuration.
  - [rustfmt.toml](templates/simple-rust/{{cookiecutter.project_slug}}/rustfmt.toml): Formatter configuration.
  - [clippy.toml](templates/simple-rust/{{cookiecutter.project_slug}}/clippy.toml): Linter configuration.
  - [deny.toml](templates/simple-rust/{{cookiecutter.project_slug}}/deny.toml): Dependency audit configuration.
  - [.config/nextest.toml](templates/simple-rust/{{cookiecutter.project_slug}}/.config/nextest.toml): Test runner configuration.

- Automation tasks
  - [justfile](templates/simple-rust/{{cookiecutter.project_slug}}/justfile): setup, build, test, format, validate, lint, audit, coverage-report, package, clean, upgrade-dependencies.

- Prek automation
  - [.pre-commit-config.yaml](templates/simple-rust/{{cookiecutter.project_slug}}/.pre-commit-config.yaml): curated hooks
    - pre-commit-hooks repo: end-of-file-fixer, trailing-whitespace, check-executables-have-shebangs, check-toml, check-yaml, etc.
    - ripsecrets: secret scanning.
    - codespell/typos: documentation spell checking.
    - shfmt: shell script formatting.
    - markdownlint: markdown linting.
    - taplo: TOML formatting and linting.
    - yamlfix/yamllint: YAML formatting and linting.
    - doublify/pre-commit-rust: cargo fmt, clippy, cargo check.
    - local: shellcheck, justfile formatting, cargo-nextest (pre-push), cargo-audit (pre-push), cargo-deny (pre-push).

- Toolchain provisioning
  - [spack.yaml](templates/simple-rust/{{cookiecutter.project_slug}}/spack.yaml): Spack environment for Rust toolchain.
  - [mise.toml](templates/simple-rust/{{cookiecutter.project_slug}}/mise.toml): mise-en-place configuration for Rust.

- Documentation
  - [README.md](templates/simple-rust/{{cookiecutter.project_slug}}/README.md): project structure, requirements, quick start, development workflow.

- Git hygiene
  - [.gitignore](templates/simple-rust/{{cookiecutter.project_slug}}/.gitignore): excludes target/, editor files, OS artifacts.
  - [.editorconfig](templates/simple-rust/{{cookiecutter.project_slug}}/.editorconfig): editor configuration.
  - [.markdownlint.yaml](templates/simple-rust/{{cookiecutter.project_slug}}/.markdownlint.yaml): markdown linting rules.
  - [codespell_exceptions.txt](templates/simple-rust/{{cookiecutter.project_slug}}/codespell_exceptions.txt): spelling exceptions.
  - [typos.toml](templates/simple-rust/{{cookiecutter.project_slug}}/typos.toml): typos configuration.

- Template metadata
  - [template-meta.toml](templates/simple-rust/template-meta.toml): monorepo compatibility metadata.

- Post-generation hook
  - [hooks/post_gen_project.py](templates/simple-rust/hooks/post_gen_project.py): initializes git, makes scripts executable.

## Quickstart (developer tasks)

- Initialize environment and hooks
  - Run: just setup
- Build the project
  - Run: just build
- Run the test suite
  - Run: just test
- Run clippy linting
  - Run: just lint
- Run security audit
  - Run: just audit
- Format all code
  - Run: just format
- Run all prek hooks on all files
  - Run: just validate
- Generate coverage report
  - Run: just coverage-report
- Build release binary
  - Run: just package
- Clean artifacts and caches
  - Run: just clean

## Post-generation behavior

- Creates .cookiecutter_postgen.log with "Next steps" including just targets.
- Initializes a git repository if .git is absent (idempotent).
- Makes all .sh files in scripts/ executable.

## References (authoritative sources)

- Rust Edition 2024: https://doc.rust-lang.org/edition-guide/rust-2024/
- cargo-nextest: https://nexte.st/
- cargo-llvm-cov: https://github.com/taiki-e/cargo-llvm-cov
- cargo-audit: https://github.com/rustsec/rustsec/tree/main/cargo-audit
- cargo-deny: https://github.com/EmbarkStudios/cargo-deny
- rustfmt: https://github.com/rust-lang/rustfmt
- clippy: https://github.com/rust-lang/rust-clippy
- pre-commit-rust: https://github.com/doublify/pre-commit-rust
- Spack: https://spack.io/
- mise-en-place: https://mise.jdx.dev/

----

This file is generated by the template to help users and maintainers quickly understand the scope and rationale of the scaffold.
