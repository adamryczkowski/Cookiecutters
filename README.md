# Cookiecutter Framework Templates

This repository provides high-quality Cookiecutter framework templates with a consistent standard of project setup and shared `just` actions.

Key goals:
- Opinionated, reproducible developer experience across languages.
- First-class `just` tasks for setup, testing, validation, and packaging.
- Templates that bootstrap you into productive workflows immediately.

Repository root:
- [justfile](justfile:1) — orchestration for applying and testing templates
- [templates/simple-python-1](templates/simple-python-1:1) — Python project template
- [templates/simple-cpp23](templates/simple-cpp23:1) — Modern C++23 project template


## Available templates (as of 2025‑11‑03)

You can list templates with:
- [justfile](justfile:1) action: `just list-templates`
- Cookiecutter CLI listing: cookiecutter `-l/--list-installed` (older docs) or `--list-templates` (some builds)

Current local templates detected by `just list-templates`:
- [templates/simple-python-1](templates/simple-python-1:1)
- [templates/simple-cpp23](templates/simple-cpp23:1)

Descriptions:
- [simple-python-1](simple-python-1:1)
  - A simple, batteries-included Python application/library scaffold.
  - Features:
    - Poetry-based packaging & virtualenv
    - Pytest with coverage
    - Pre-commit (formatting, linting, typing, security)
    - A ready-to-use [justfile](templates/simple-python-1/{{cookiecutter.project_name}}/justfile:1) exposing `setup`, `test`, `validate`, `package`
  - Template variables (excerpt): `project_name`, `package_name`, `project_description`, `author_name` (see [cookiecutter.json](templates/simple-python-1/cookiecutter.json:1))

- [simple-cpp23](simple-cpp23:1)
  - A modern C++ project scaffold (CMake + Conan + GoogleTest + mise + just + pre-commit).
  - Features:
    - C++ standard set via template variable
    - CMake project with GoogleTest and Conan 2 integration
    - Coverage workflows for GCC/Clang (gcovr / llvm-cov)
    - A comprehensive [justfile](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:1) exposing `setup`, `build`, `test`, `validate`, `coverage-report`, `package`
  - Template variables (excerpt): `project_name`, `project_slug`, `project_description`, `author_*` (see [cookiecutter.json](templates/simple-cpp23/cookiecutter.json:1))


## Installing the `just` command line tool

On Ubuntu 24.04 (recommended):
- `sudo apt update && sudo apt install -y just` (reference: Just README and package tables)

Other options (from upstream docs):
- Rust (Cargo): `cargo install just`
- NPM (rust-just): `npm install -g rust-just`
- pipx (rust-just): `pipx install rust-just`
- Snap: `snap install --edge --classic just`
- See upstream for macOS, BSD, and other Linux distros.

Once installed, verify:
```
just --version
```

Tip:
- Most editors have Justfile syntax support. See upstream Just manual for details.


## `just` actions in this repository

The repository root [justfile](justfile:1) defines the following actions.

- setup
  - Ensures the Cookiecutter CLI is available via `pipx`. If `pipx` is missing, it prints a clear message explaining how to install it on Ubuntu 24.04 and exits.

  Example:
  ```
  just setup
  ```

- list-templates
  - Lists installed Cookiecutter templates (if your cookiecutter supports it) and lists local templates in this repository by scanning for `cookiecutter.json`.

  Example:
  ```
  just list-templates
  # Sample output
  # == Installed templates (cookiecutter) ==
  # Error: Cannot list installed templates. Folder does not exist: /home/adam/.cookiecutters/
  #
  # == Local templates in this repo ==
  # templates/simple-cpp23
  # templates/simple-python-1
  ```

- apply-the-template TEMPLATE_NAME PROJECT_NAME PROJECT_PATH
  - Applies a Cookiecutter template to a target path.
  - Required:
    - TEMPLATE_NAME — path or identifier of the template (e.g. `simple-python-1` or `./templates/simple-cpp23`)
    - PROJECT_NAME — value for `project_name`
    - PROJECT_PATH — final directory path you want (the action will rename/move the generated folder if needed)
  - Behavior:
    - Runs Cookiecutter interactively for any unspecified variables (interactive prompts).
    - Initializes an empty Git repository in the resulting project directory.

  Quick example:
  ```
  just apply-the-template simple-python-1 MyApp ./myapp
  ```

- test-the-template TEMPLATE_NAME
  - Validates a template end-to-end using a temporary directory:
    1) `cookiecutter` with `--no-input` (defaults)
    2) Inside the generated project: `just setup`
    3) Then `just test`
    4) Then `just validate`
    5) Cleans up the temporary directory

  Example:
  ```
  just test-the-template simple-python-1
  ```


## Example session for apply-the-template (step-by-step)

Scenario: Create a new Python project using [templates/simple-python-1](templates/simple-python-1:1), starting by creating your working directory.

1) Make the project directory
```
mkdir -p ~/work/myapps
cd ~/work/myapps
```
- Creates a parent folder to hold your projects and navigates into it.

2) From the Cookiecutters repo (where [justfile](justfile:1) lives), apply the template
```
# In the Cookiecutters repository root:
just apply-the-template simple-python-1 MyAwesomeApp ./my_awesome_app
```
- TEMPLATE_NAME: `simple-python-1` selects the local template at [templates/simple-python-1](templates/simple-python-1:1).
- PROJECT_NAME: `MyAwesomeApp` is passed as `project_name`.
- PROJECT_PATH: `./my_awesome_app` is where the generated project directory will end up. If Cookiecutter creates a slightly different directory name, the action renames it for you.
- Cookiecutter will interactively prompt for any other variables you didn’t pass, using defaults where appropriate.

3) Initialize and inspect the result
```
cd ./my_awesome_app
git status
```
- You now have a new Git repository already initialized by the action.
- You’ll find a project-level [justfile](templates/simple-python-1/{{cookiecutter.project_name}}/justfile:1) with actions like `setup`, `test`, and `validate`.

4) Set up and run tests
```
just setup
just test
just validate
```
- `setup` provisions dependencies (e.g., Poetry, pre-commit) and installs hooks.
- `test` runs unit tests with coverage.
- `validate` runs the pre-commit suite across the codebase.


## Notes on Cookiecutter CLI and listing templates

Cookiecutter’s CLI exposes a listing option to show templates that have been fetched to your local cookiecutters cache:
- `cookiecutter -l` or `cookiecutter --list-installed`

Some distributions or forks also expose `--list-templates`. The root [justfile](justfile:1) checks available options at runtime and chooses the appropriate flag.


## Testing templates (Task 3)

Use:
```
# Python template
just test-the-template simple-python-1

# C++ template
just test-the-template simple-cpp23
```

This will generate each project in a temp directory with default values and run its standard lifecycle (`setup`, `test`, `validate`). The action prints success or a diagnostic error if any step fails.

Prerequisites for C++ template:
- A working toolchain for your platform (e.g., GCC or LLVM/Clang)
- CMake and Conan 2
- The project’s own `just setup` will attempt to provision what it can (e.g., `pipx` installs), but system compilers/build tools may need to be installed via your package manager.


## Formatting and whitespace

Pre-commit fixers in the generated projects may reformat files. Typical formatters:
- end-of-file-fixer, trim trailing whitespace
- ruff-format (Python)
- clang-format (C++)
- cmake-format / cmake-lint (CMake files)
- yamlfix / yamllint (YAML)
- format-justfiles (Justfile formatting)

Behavior and integration:
- The test harness in [justfile](justfile:1) runs `just validate`. On the first pass, fixers may modify files and return non-zero which is expected. The harness then re-runs validate to ensure a clean pass after modifications.
- Templates have been aligned to formatter defaults so subsequent diffs should be whitespace-only. Pay special attention to:
  - final newline at end-of-file
  - indentation and key ordering in YAML
  - CMake list alignment and spacing
  - consistent Just recipe indentation and blank lines

If you observe recurring formatter changes after generation, consider updating the template sources or the formatter configuration in the template to match the actual tool behavior in your environment.

## Sources used

Just manual and project:
- Just Programmer’s Manual (home): https://just.systems/man/en/
- Recipe Parameters: https://just.systems/man/en/recipe-parameters.html
- Functions: https://just.systems/man/en/functions.html
- GitHub - casey/just (README, install matrix): https://github.com/casey/just
- Linux Command Library — just man page: https://linuxcommandlibrary.com/man/just.1

Cookiecutter documentation:
- Cookiecutter documentation (stable): https://cookiecutter.readthedocs.io/en/stable/
- CLI Options (flags like `--no-input`, `-l/--list-installed`, etc.): https://cookiecutter.readthedocs.io/en/stable/cli_options.html
- User config & cookiecutters cache (~/.cookiecutters): https://cookiecutter.readthedocs.io/en/stable/advanced/user_config.html

pipx:
- Official docs (installation and usage): https://pipx.pypa.io/stable/

C++ template integration references:
- Conan 2 CMakeDeps: https://docs.conan.io/2/reference/tools/cmake/cmakedeps.html
- Conan 2 CMakeToolchain: https://docs.conan.io/2/reference/tools/cmake/cmaketoolchain.html
- Conan 2 cmake_layout: https://docs.conan.io/2/reference/tools/cmake/cmake_layout.html
- Conan 2 + CMake integration overview: https://docs.conan.io/2/integrations/cmake.html
- Clang source-based coverage: https://clang.llvm.org/docs/SourceBasedCodeCoverage.html
- gcovr user guide: https://gcovr.com/en/stable/

## License

See individual template licenses or headers inside generated projects.
