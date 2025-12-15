# TEMPLATE_FEATURES: simple-python-1

Date: 2025-12-15

This document enumerates all improvements this template brings over a single Python file and provides a precise feature manifest with pointers to the scaffolded files and configurations.

## What this template provides at a glance

- Spack-based system dependency management for Python runtime with automatic installation.
- Poetry 2.x project with pyproject-based packaging and dependency groups (dev, test).
- In-project virtualenv via poetry.toml for clear, repo-local environments.
- Pre-commit ecosystem wired with quality, formatting, security, and typing hooks (Ruff lint/format, codespell, ripsecrets, Poetry checks, Pyright).
- Justfile with reproducible, idempotent tasks: setup, test with coverage, validate, package wheel, clean, typecheck, valgrind helpers.
- Pytest configured with coverage and test discovery patterns.
- Minimal package layout with importable module and unit test.
- Documentation scaffold in docs/.
- Sensible .gitignore and caches/artefacts cleanup.
- Post-generation hook bootstrapping git and writing a Next steps log.

## Improvements over "a single Python file"

- System dependency management
  - Spack environment in [spack.yaml](templates/simple-python-1/{{cookiecutter.project_name}}/spack.yaml) for reproducible Python runtime provisioning.
  - Automatic Spack installation to `~/.local/share/spack` if not present, using stable release branch.
  - Bootstrap script [scripts/spack-ensure.sh](templates/simple-python-1/{{cookiecutter.project_name}}/scripts/spack-ensure.sh) handles installation, environment setup, and activation.
- Packaging and metadata
  - Standard metadata in [pyproject.toml](templates/simple-python-1/{{cookiecutter.project_name}}/pyproject.toml) enabling wheel builds and distribution.
  - Poetry-core build backend and Poetry-managed dependency resolution with explicit Python version.
  - Project URLs and keywords for discoverability.
- Dependency management and environments
  - Locked dependency management via Poetry; dev and test groups separate runtime vs tooling scopes.
  - In-project virtual environment pinned by [poetry.toml](templates/simple-python-1/{{cookiecutter.project_name}}/poetry.toml) (`.venv` inside repo), avoiding "global venv drift".
- Code quality automation
  - Pre-commit pipeline in [.pre-commit-config.yaml](templates/simple-python-1/{{cookiecutter.project_name}}/.pre-commit-config.yaml) with:
    - Core pre-commit hooks (EOF, whitespace, JSON/TOML/YAML checks, merge/case conflicts, debug statements).
    - Secret scanning with ripsecrets (fast, local-only).
    - Ruff lint and format for consistent style and autofixes.
    - Poetry integrity check to prevent committing broken config.
    - Pyright static type checking aligned to the project’s .venv.
    - Codespell for docs/text typos.
    - Local hooks to run pytest under coverage and optional Valgrind (manual stage).
- Reproducible developer workflow
  - [justfile](templates/simple-python-1/{{cookiecutter.project_name}}/justfile) commands wrap common flows:
    - install-poetry, install-deps, install-hooks, setup.
    - test (coverage), validate (pre-commit on all files including untracked), typecheck (pyright).
    - package (wheel), clean (artefacts), update-pre-commit.
    - memory diagnostics: valgrind, debug-malloc-test; sanitizer guidance.
  - Strict bash flags for safety in task recipes.
- Testing and coverage
  - Pytest skeleton with discovery patterns defined in pyproject, making tests/pytest.ini empty by design.
  - Coverage run/report configured: source limited to package, branch coverage, missing lines shown.
- Source layout and importability
  - Proper package with __init__.py and a module, enabling “pip-installable” import semantics and unit test imports.
- Documentation readiness
  - A docs/ scaffold for future SSG adoption (mkdocs, sphinx) to avoid docs sprawl in README only.
- VCS hygiene
  - Comprehensive [.gitignore](templates/simple-python-1/{{cookiecutter.project_name}}/.gitignore) including caches, build outputs, IDE detritus, Valgrind artefacts.
- Post-generation guidance
  - Hook writes .cookiecutter_postgen.log with next steps and optionally initializes a git repo.
- Safety and platform considerations
  - Commands avoid sudo; prefer pipx or user-local installs where appropriate, and are CI-friendly.

## Feature manifest (files and capabilities)

- Cookiecutter context
  - [cookiecutter.json](templates/simple-python-1/cookiecutter.json): variables for project/package naming, description, author, email, python version. package_name auto-derives from project_name safely.
- Project metadata and tooling
  - [pyproject.toml](templates/simple-python-1/{{cookiecutter.project_name}}/pyproject.toml): poetry-core backend; [project] metadata; [tool.poetry] package inclusion; dev group (pre-commit, pyright); test group (pytest, coverage). Pyright venvPath/venv, pytest discovery, coverage run/report.
  - [poetry.toml](templates/simple-python-1/{{cookiecutter.project_name}}/poetry.toml): in-project virtualenv.
- Automation tasks
  - [justfile](templates/simple-python-1/{{cookiecutter.project_name}}/justfile): setup, test, validate, typecheck, package, clean, valgrind, debug-malloc-test, asan-tsan-info; helper recipes for pipx/poetry install and pre-commit installation; fd-based file listing to include untracked files.
- Pre-commit automation
  - [.pre-commit-config.yaml](templates/simple-python-1/{{cookiecutter.project_name}}/.pre-commit-config.yaml): curated hooks
    - pre-commit-hooks repo: end-of-file-fixer, trailing-whitespace, check-added-large-files, check-merge-conflict, check-case-conflict, check-json, check-toml, check-yaml, mixed-line-ending, debug-statements.
    - ripsecrets: secret scanning.
    - ruff-pre-commit: ruff (with --fix) and ruff-format.
    - poetry: poetry-check.
    - pyright-python: pyright.
    - codespell: docs/text spell checking.
    - local: pytest with coverage (always_run) and valgrind-pytests (manual stage).
- Testing
  - [tests/test-mock.py](templates/simple-python-1/{{cookiecutter.project_name}}/tests/test-mock.py): example unit test for the core function.
  - [tests/pytest.ini](templates/simple-python-1/{{cookiecutter.project_name}}/tests/pytest.ini): intentionally empty; config centralized in pyproject.
- Source package
  - [{{cookiecutter.package_name}}/__init__.py](templates/simple-python-1/{{cookiecutter.project_name}}/{{cookiecutter.package_name}}/__init__.py): exports the public API.
  - [{{cookiecutter.package_name}}/core.py](templates/simple-python-1/{{cookiecutter.project_name}}/{{cookiecutter.package_name}}/core.py): minimal example implementation.
- Docs
  - [docs/README.md](templates/simple-python-1/{{cookiecutter.project_name}}/docs/README.md): structure suggestions for future documentation tools.
- Git hygiene
  - [.gitignore](templates/simple-python-1/{{cookiecutter.project_name}}/.gitignore): excludes venvs, build artefacts, caches, IDE files, logs, Valgrind artefacts.
- Post-generation hook
  - [hooks/post_gen_project.py](templates/simple-python-1/hooks/post_gen_project.py): initializes git if needed; writes .cookiecutter_postgen.log with “Next steps”.
- Memory diagnostics
  - [scripts/valgrind-pytests.sh](templates/simple-python-1/{{cookiecutter.project_name}}/scripts/valgrind-pytests.sh): obtains CPython suppression file; runs pytest via project venv under Valgrind with error-exitcode; logs to .valgrind/.
- Spack integration
  - [spack.yaml](templates/simple-python-1/{{cookiecutter.project_name}}/spack.yaml): Spack environment manifest specifying Python version and concretizer settings.
  - [scripts/spack-ensure.sh](templates/simple-python-1/{{cookiecutter.project_name}}/scripts/spack-ensure.sh): Bootstrap script that installs Spack if missing, sets up the environment, and generates activation script.

## Quickstart (developer tasks)

- Initialize environment and hooks
  - Run: just setup
- Run the test suite with coverage
  - Run: just test
- Run all quality hooks on all files
  - Run: just validate
- Build a wheel into dist/
  - Run: just package
- Clean artefacts and caches
  - Run: just clean
- Type checking
  - Run: just typecheck
- Memory diagnostics
  - Run: just valgrind (or) just debug-malloc-test

## Post-generation behavior

- Creates .cookiecutter_postgen.log with “Next steps” including just targets.
- Initializes a git repository if .git is absent (idempotent).

## References (authoritative sources consulted on 2025-12-15)

- Spack documentation: https://spack.readthedocs.io/en/latest/
- Spack environments: https://spack.readthedocs.io/en/latest/environments.html
- Spack getting started: https://spack.readthedocs.io/en/latest/getting_started.html
- Poetry pre-commit hooks: https://python-poetry.org/docs/pre-commit-hooks
- pre-commit framework documentation: https://pre-commit.com/
- Ruff pre-commit hooks: https://github.com/astral-sh/ruff-pre-commit
- Pyright pre-commit hook (pyright-python): https://github.com/RobertCraigie/pyright-python
- ripsecrets secret scanner: https://github.com/sirwart/ripsecrets

## Reminder (project operator notes to keep in mind)

- Today is 15th of December 2025.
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
- If the task requires reading local files make sure to first list their location with either git ls-tree  --name-only -r $(git rev-parse --abbrev-ref HEAD) or fd command first.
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