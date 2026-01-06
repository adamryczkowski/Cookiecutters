# TEMPLATE_FEATURES: bash

Date: 2025-12-16

This document enumerates all improvements this template brings over a single Bash script and provides a precise feature manifest with pointers to the scaffolded files and configurations.

## What this template provides at a glance

- Modern Bash project structure with separate bin/, lib/, tests/, and scripts/ directories.
- bats-core unit testing framework integration with example tests.
- ShellCheck static analysis for shell script linting.
- shfmt formatting for consistent code style.
- Pre-commit hooks for automated quality checks (shellcheck, shfmt, secrets scanning).
- Justfile with reproducible, idempotent tasks: setup, test, lint, format, validate, clean.
- Common library with logging, utility functions, and version comparison helpers.
- Post-generation hook bootstrapping git and writing a Next steps log.

## Improvements over "a single Bash script"

- Project structure and organization
  - Separate directories for executables (bin/), libraries (lib/), tests (tests/), and scripts (scripts/).
  - Clear separation of concerns between CLI entry points and reusable library functions.
  - Modular design enabling easy extension and maintenance.

- Testing infrastructure
  - [bats-core](https://github.com/bats-core/bats-core) v1.13.0 integration for unit testing.
  - Test helper functions in [tests/test_helper.bash](templates/bash/{{cookiecutter.project_slug}}/tests/test_helper.bash) for common assertions.
  - Example test file [tests/main.bats](templates/bash/{{cookiecutter.project_slug}}/tests/main.bats) demonstrating testing patterns.

- Code quality automation
  - ShellCheck v0.11.0 for static analysis via [pre-commit hook](templates/bash/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:82).
  - shfmt v3.12.0 for consistent formatting via [pre-commit hook](templates/bash/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:77).
  - Pre-commit pipeline in [.pre-commit-config.yaml](templates/bash/{{cookiecutter.project_slug}}/.pre-commit-config.yaml) with:
    - Core pre-commit hooks (EOF, whitespace, shebang checks, merge conflicts).
    - Secret scanning with ripsecrets.
    - Spell checking with codespell and typos.
    - YAML formatting and linting.
    - Justfile formatting.

- Reproducible developer workflow
  - [justfile](templates/bash/{{cookiecutter.project_slug}}/justfile) commands wrap common flows:
    - setup: install pre-commit hooks and check for required tools.
    - test: run bats tests.
    - lint: run shellcheck on all scripts.
    - format: format scripts with shfmt.
    - format-check: verify formatting without modifying files.
    - validate: run all pre-commit hooks.
    - update-pre-commit: update hook versions.
    - clean: remove artifacts and caches.
  - Strict bash flags (set -euo pipefail) for safety in all scripts.

- Library functions
  - Common library [lib/common.sh](templates/bash/{{cookiecutter.project_slug}}/lib/common.sh) provides:
    - Logging functions (log_debug, log_info, log_warn, log_error, log_success).
    - Color support with terminal detection.
    - Utility functions (command_exists, require_command, trim, is_root).
    - Version comparison functions (version_compare, version_gte).
    - Temporary directory management with cleanup traps.
    - User confirmation prompts.

- VCS hygiene
  - Comprehensive [.gitignore](templates/bash/{{cookiecutter.project_slug}}/.gitignore) for editor files, OS artifacts, test outputs, and caches.

- Post-generation guidance
  - Hook writes .cookiecutter_postgen.log with next steps.
  - Optionally initializes a git repository.
  - Makes shell scripts executable automatically.

## Feature manifest (files and capabilities)

- Cookiecutter context
  - [cookiecutter.json](templates/bash/cookiecutter.json): variables for project naming, description, author, email, bash version.

- Project structure
  - [bin/{{cookiecutter.project_slug}}](templates/bash/{{cookiecutter.project_slug}}/bin/{{cookiecutter.project_slug}}): Main CLI executable with argument parsing, help, and version commands.
  - [lib/common.sh](templates/bash/{{cookiecutter.project_slug}}/lib/common.sh): Reusable library functions.
  - [tests/test_helper.bash](templates/bash/{{cookiecutter.project_slug}}/tests/test_helper.bash): Test helper functions and fixtures.
  - [tests/main.bats](templates/bash/{{cookiecutter.project_slug}}/tests/main.bats): Example bats test file.
  - [scripts/test-package.sh](templates/bash/{{cookiecutter.project_slug}}/scripts/test-package.sh): Package verification script.

- Automation tasks
  - [justfile](templates/bash/{{cookiecutter.project_slug}}/justfile): setup, test, lint, format, format-check, validate, update-pre-commit, clean.

- Pre-commit automation
  - [.pre-commit-config.yaml](templates/bash/{{cookiecutter.project_slug}}/.pre-commit-config.yaml): curated hooks
    - pre-commit-hooks repo: end-of-file-fixer, trailing-whitespace, check-executables-have-shebangs, check-shebang-scripts-are-executable, etc.
    - ripsecrets: secret scanning.
    - shfmt: shell script formatting.
    - shellcheck: shell script linting.
    - codespell/typos: documentation spell checking.
    - yamlfix/yamllint: YAML formatting and linting.
    - local: justfile formatting, bats tests (pre-push stage).

- Documentation
  - [README.md](templates/bash/{{cookiecutter.project_slug}}/README.md): project structure, requirements, quick start, development workflow.

- Git hygiene
  - [.gitignore](templates/bash/{{cookiecutter.project_slug}}/.gitignore): excludes editor files, build artifacts, test outputs, caches.

- Post-generation hook
  - [hooks/post_gen_project.py](templates/bash/hooks/post_gen_project.py): initializes git, updates pre-commit hooks, makes scripts executable.

## Quickstart (developer tasks)

- Initialize environment and hooks
  - Run: just setup
- Run the test suite
  - Run: just test
- Run shellcheck linting
  - Run: just lint
- Format all scripts
  - Run: just format
- Run all quality hooks on all files
  - Run: just validate
- Clean artifacts and caches
  - Run: just clean

## Post-generation behavior

- Creates .cookiecutter_postgen.log with "Next steps" including just targets.
- Initializes a git repository if .git is absent (idempotent).
- Makes all .sh and .bats files in bin/, lib/, scripts/, and tests/ executable.

## References (authoritative sources consulted on 2025-12-16)

- bats-core v1.13.0: https://github.com/bats-core/bats-core
- ShellCheck v0.11.0: https://github.com/koalaman/shellcheck
- shellcheck-precommit: https://github.com/koalaman/shellcheck-precommit
- shfmt v3.12.0: https://github.com/mvdan/sh
- pre-commit-shfmt: https://github.com/scop/pre-commit-shfmt
- pre-commit framework: https://pre-commit.com/
- puppet-bootstrap repository: ~/tmp/puppet-bootstrap (local reference)

## Reminder (project operator notes to keep in mind)

- Today is 16th of December 2025.
- Completing the task may involve use or knowledge of tools and libraries. Assume that these tools and libraries changed substantially, and you need to do the Web research in order to use them correctly.
- Be prepared to do a Web search on every step of your progress towards the goal of this task as needed. When you do Web search:
  1) Use the browsermcp to do the web search.
  2) Start with general web search (DuckDuckGo or Google) unless you are dead-sure about a specific source URL.
  3) When using web search make sure to check at least five different places,
  4) Provide the links to the sources you actually used.
  5) Do not end up just looking at the Google/DuckDuckGo search page, always follow up the links given by the search engines.
  6) In case opening a link fails, don't give up on this thread of thought but try again, maybe using a different means.
  7) Don't open PDF files via Web search; use pdf-reader-mcp for this.
- Whenever the problem involves advanced knowledge of an open-source tool or library, consider downloading its source code from GitHub or other repository hosting service and inspecting the source code to understand how it works.
- If the command you executed took long and there is "^C" in the terminal, you assume that the command was interrupted because the operator decided it was taking too long. In this case, you should not assume that the command was successful.
- Make yourself a reminder to never execute complex commands that contain quoted strings or conditionals directly. Either use execute simple commands or write a generic script in the scripts folder with accompanying just action if justfile is present in the project root.
- If the task requires reading local files make sure to first list their location with either git ls-tree --name-only -r $(git rev-parse --abbrev-ref HEAD) or fd command first.
- Try hard not to use command line to edit source files. Use dedicated tools that are at your disposal.
- The local system is running Ubuntu 24.04 LTS. With the following alias in .bashrc: alias cat=bat. Bat is an interactive tool by default; use cat --paging=never <file>.
- You can rely on the following commands being installed: rg, fd, pipx, cookiecutter, just, poetry, pre-commit, git, bat, mise.
- If the task involves working with Python project and there is pyproject.toml in the project's root, assume it is a poetry project and use poetry run if you expect the command to be run in the project's environment.
- Don't assume you know how to write Asciidoc and asciimath (stem) syntax. Always check the documentation using web search: https://asciimath.org/ and https://docs.asciidoctor.org/asciidoc/latest/syntax-quick-reference/
- Whenever you edit a justfile, don't assume you know the syntax, but always check the documentation using web search: https://just.system/man/en
- Whenever you add a tool to pre-commit, make sure to check the documentation of the tool, and research how it can be integrated to the pre-commit first.
- While operating on git repository do not attempt to change its state, and in particular, do not commit stuff.
- If you observe that anything promised to you in the system is missing - e.g. missing or wrong software environment, missing MCP tools, broken connection to a resource, missing files - immediately inform the operator, and wait for the instructions. Do not attempt to fix nor circumvent the problem yourself unless explicitly instructed to do so.

----

This file is generated by the template to help users and maintainers quickly understand the scope and rationale of the scaffold.