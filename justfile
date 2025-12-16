# justfile for managing Cookiecutter templates in this repo
# See: https://just.systems/man/en

set shell := ["bash", "-euo", "pipefail", "-c"]

# Default: show help
default: help

# Show available actions
help:
    #!/usr/bin/env bash
    just --list
    just list-templates

# Setup: ensure tools (pipx, cookiecutter, pre-commit) and install pre-commit hooks
setup: ensure-tools install-hooks

[private]
ensure-tools:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
    if ! command -v pipx >/dev/null 2>&1; then
      echo "pipx is not installed. Install pipx first. On Ubuntu 24.04: sudo apt update && sudo apt install -y pipx && pipx ensurepath" >&2
      exit 1
    fi
    if ! command -v cookiecutter >/dev/null 2>&1; then
      echo "Installing cookiecutter with pipx..."
      pipx install cookiecutter
    else
      cookiecutter --version || true
    fi
    # Ensure pre-commit is present (align with template behavior)
    command -v pre-commit >/dev/null 2>&1 || pipx install pre-commit

[private]
install-hooks: ensure-tools
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -d .git ]; then
      pre-commit install --install-hooks
    else
      echo "Not a git repository; skipping pre-commit hook install" >&2
    fi

# List installed and local templates
list-templates:
    #!/usr/bin/env bash
    echo "== Installed templates (cookiecutter) =="
    if ! command -v cookiecutter >/dev/null 2>&1; then
      echo "(cookiecutter not installed - run 'just setup' first)"
    elif ! command -v rg >/dev/null 2>&1; then
      # Fallback: try grep if rg is not available
      if cookiecutter --help 2>/dev/null | grep -q -- "--list-installed"; then
        cookiecutter --list-installed || true
      elif cookiecutter --help 2>/dev/null | grep -q -- "--list-templates"; then
        cookiecutter --list-templates || true
      else
        echo "(Your cookiecutter does not support listing installed templates.)"
      fi
    elif cookiecutter --help 2>/dev/null | rg -q -- "--list-installed"; then
      cookiecutter --list-installed || true
    elif cookiecutter --help 2>/dev/null | rg -q -- "--list-templates"; then
      cookiecutter --list-templates || true
    else
      echo "(Your cookiecutter does not support listing installed templates.)"
    fi
    echo
    echo "== Local templates in this repo =="
    if [ -d templates ]; then
      find templates -type f -name cookiecutter.json -printf "%h\n" | sed 's|^\./||' | sort || true
    else
      find . -maxdepth 2 -type f -name cookiecutter.json -printf "%h\n" | sed 's|^\./||' | sort || true
    fi

# Apply a template to a target path with interactive prompts for unspecified variables.

# Usage: just apply-the-template TEMPLATE_NAME PROJECT_PATH
apply-the-template template_name project_path:
    #!/usr/bin/env bash
    set -euo pipefail
    # Ensure inner git operations (in generated projects) don't write into this repo's temporary index
    unset GIT_INDEX_FILE || true
    # Values are provided by just via interpolation:
    tmpl="{{ template_name }}"; dest="{{ project_path }}"
    if [ -z "$tmpl" ] || [ -z "$dest" ]; then
      echo "Usage: just apply-the-template TEMPLATE_NAME PROJECT_PATH" >&2
      exit 2
    fi

    # Resolve template path after move to ./templates:
    # - Accept full path (directory or containing cookiecutter.json)
    # - Or accept short name like 'simple-python-1' and map to 'templates/<name>'
    if [ -d "$tmpl" ] || [ -f "$tmpl/cookiecutter.json" ]; then
      :
    elif [ -d "templates/$tmpl" ] || [ -f "templates/$tmpl/cookiecutter.json" ]; then
      tmpl="templates/$tmpl"
    else
      candidates="$(find templates -mindepth 1 -maxdepth 2 -type f -name cookiecutter.json -printf '%h\n' 2>/dev/null | rg "/$tmpl$" || true)"
      if [ -z "$candidates" ]; then
        echo "Template '$tmpl' not found. Try one of:" >&2
        find templates -mindepth 1 -maxdepth 2 -type f -name cookiecutter.json -printf '  - %h\n' 2>/dev/null || true
        exit 5
      fi
      tmpl="$candidates"
    fi

    just setup

    # Template-specific pre-generation hooks
    # Template-specific pre-generation hooks
    # For simple-python-1: ask for Python version first, then offer Python environment selection
    # For simple-cpp23: ask for both GCC and LLVM versions (both required for matrix builds)
    python_path=""  # Will be written to .project-config for Python templates
    python_version=""
    gcc_version=""
    llvm_version=""
    cmake_version=""
    ninja_version=""
    use_spack=""

    if [[ "$tmpl" == *"simple-cpp23"* ]]; then
      echo ""
      echo "=== C++ Compiler Selection ==="
      echo "This template requires BOTH GCC and LLVM/Clang for matrix builds (gcc/llvm × Debug/Release)."
      echo "Minimum versions for C++23: GCC 14+, LLVM/Clang 18+"
      echo "Latest stable versions: GCC 15.2, LLVM 21.1"
      echo ""

      # Ask for GCC version
      read -r -p "Enter GCC version [default: 15, minimum: 14]: " gcc_version
      gcc_version="${gcc_version:-15}"

      # Validate GCC version (must meet minimum for C++23)
      if [[ "$gcc_version" -lt 14 ]]; then
        echo "Error: GCC version must be >= 14 for C++23 support. Got: $gcc_version" >&2
        exit 6
      fi

      # Ask for LLVM version
      read -r -p "Enter LLVM/Clang version [default: 21, minimum: 18]: " llvm_version
      llvm_version="${llvm_version:-21}"

      # Validate LLVM version (must meet minimum for C++23)
      if [[ "$llvm_version" -lt 18 ]]; then
        echo "Error: LLVM/Clang version must be >= 18 for C++23 support. Got: $llvm_version" >&2
        exit 6
      fi

      echo ""
      echo "=== Build Tools Selection ==="
      echo "Latest stable versions: CMake 4.2, Ninja 1.13"
      echo ""
      read -r -p "Enter CMake version [default: 4.2]: " cmake_version
      cmake_version="${cmake_version:-4.2}"

      read -r -p "Enter Ninja version [default: 1.13]: " ninja_version
      ninja_version="${ninja_version:-1.13}"

      echo ""
      echo "=== Toolchain Environment Selection ==="
      echo "The template will use Spack to install both compilers and build tools."
      echo "Spack will be installed automatically if not present."
      echo ""
      echo "Selected configuration:"
      echo "  - GCC $gcc_version"
      echo "  - LLVM/Clang $llvm_version"
      echo "  - CMake $cmake_version"
      echo "  - Ninja $ninja_version"
      echo ""
    elif [[ "$tmpl" == *"simple-python-1"* ]]; then
      echo ""
      echo "=== Python Version Selection ==="
      echo "Supported Python versions: 3.12, 3.13, 3.14 (minimum: 3.12)"
      echo ""
      read -r -p "Enter Python version [3.12]: " python_version
      python_version="${python_version:-3.12}"

      # Validate Python version (must be >= 3.12)
      major="${python_version%%.*}"
      minor="${python_version#*.}"
      minor="${minor%%.*}"
      if [[ "$major" -lt 3 ]] || { [[ "$major" -eq 3 ]] && [[ "$minor" -lt 12 ]]; }; then
        echo "Error: Python version must be >= 3.12. Got: $python_version" >&2
        exit 6
      fi

      echo ""
      echo "=== Python Environment Selection ==="
      python_result=$(./scripts/discover-python.sh "$python_version" interactive)

      # Parse the result (format: path:source)
      python_path="${python_result%:*}"
      python_source="${python_result##*:}"

      # Determine use_spack based on source
      # Note: python_path is set above from discover-python.sh result
      if [[ "$python_source" == "spack" ]] || [[ "$python_source" == "spack-install" ]]; then
        use_spack="true"
        if [[ "$python_source" == "spack-install" ]]; then
          echo ""
          echo "You selected to use Spack for Python $python_version. The generated project will"
          echo "automatically install Python via Spack when you run 'just setup'."
          echo ""
          # For spack-install, python_path will be set by spack-ensure.sh later
          python_path=""
        else
          echo ""
          echo "Selected Python: $python_path (Spack)"
          echo "The project will use this Spack Python for the virtualenv."
          echo ""
        fi
      else
        use_spack="false"
        echo ""
        echo "Selected Python: $python_path (${python_source})"
        echo "The project will use this Python for the virtualenv."
        echo ""
      fi
    fi

    parent="$(dirname "$dest")"
    target_basename="$(basename "$dest")"
    # Derive project name from destination basename (do not prompt for it)
    name="$target_basename"
    # Validate target path doesn't already exist to avoid overwriting
    if [ -e "$dest" ]; then
      echo "Target path already exists: $dest" >&2
      exit 4
    fi
    mkdir -p "$parent"
    # Prepare config file with defaults from git config (author info only)
    # Template-specific values are passed as command-line arguments to skip prompts
    git_name="$(git config --global user.name 2>/dev/null || true)"
    git_email="$(git config --global user.email 2>/dev/null || true)"
    tmpcfg="$(mktemp)"
    {
      echo "default_context:"
      if [ -n "$git_name" ]; then printf '  author_name: "%s"\n' "$git_name"; fi
      if [ -n "$git_email" ]; then printf '  author_email: "%s"\n' "$git_email"; fi
    } > "$tmpcfg"
    # Snapshot directories before generation
    before="$(find "$parent" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort)"
    # Build extra args array for template-specific values
    # These are passed as command-line arguments to skip prompts for values we already collected
    # Note: Version variables use underscore prefix to mark them as private (no cookiecutter prompts)
    extra_args=()
    if [[ "$tmpl" == *"simple-cpp23"* ]]; then
      extra_args+=("_gcc_version=$gcc_version")
      extra_args+=("_llvm_version=$llvm_version")
      extra_args+=("_cmake_version=$cmake_version")
      extra_args+=("_ninja_version=$ninja_version")
    fi
    if [[ "$tmpl" == *"simple-python-1"* ]]; then
      extra_args+=("_python_version=$python_version")
    fi
    # Generate project using config file for author defaults and extra args for template-specific values
    cookiecutter --config-file "$tmpcfg" "$tmpl" -o "$parent" project_name="$name" repo_name="$target_basename" "${extra_args[@]}"
    rm -f "$tmpcfg"
    # Compute newly created directory
    after="$(find "$parent" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort)"
    new_name="$(comm -13 <(printf '%s\n' "$before") <(printf '%s\n' "$after") | tail -n1 || true)"
    if [ -z "$new_name" ]; then
      echo "Could not detect generated directory under: $parent" >&2
      exit 3
    fi
    gen_dir="$parent/$new_name"
    # Move/rename if necessary
    if [ "$new_name" != "$target_basename" ]; then
      if [ -e "$dest" ] && [ "$(realpath "$dest")" != "$(realpath "$gen_dir")" ]; then
        echo "Target path already exists: $dest" >&2
        exit 4
      fi
      mv "$gen_dir" "$dest"
      gen_dir="$dest"
    else
      gen_dir="$dest"
    fi
    # Initialize empty git repository
    if [ ! -d "$gen_dir/.git" ]; then
      git -C "$gen_dir" init
    fi
    # Write project configuration file with machine-specific settings
    # This contains settings that shouldn't be in cookiecutter prompts (paths, use_spack, etc.)
    # Note: simple-cpp23 no longer needs .project-config - version variables are baked into
    # template files via cookiecutter private variables, and Spack is always required.
    if [[ "$tmpl" == *"simple-python-1"* ]]; then
      {
        echo "# Machine-specific project configuration"
        echo "# Generated by apply-the-template - add to .gitignore"
        echo "# Re-run 'just apply-the-template' or edit manually to change"
        if [ -n "${python_path:-}" ]; then
          echo "PYTHON_PATH=\"$python_path\""
        else
          echo "PYTHON_PATH=\"\""
        fi
        echo "USE_SPACK=\"${use_spack:-false}\""
      } > "$gen_dir/.project-config"
    fi
    # Stage all files so validation/pre-commit can see them
    git -C "$gen_dir" add -A
    echo "Created project at: $gen_dir."
    # Prompt first, then always run update-pre-commit and validate to make the project ready.
    if [ -t 0 ]; then
      # Ask both questions first to avoid waiting between prompts
      read -r -p "Run 'just update-pre-commit' inside '$gen_dir' now? [Y/n] " _ans_update || _ans_update="y"
      read -r -p "Run 'just validate' inside '$gen_dir' now? [Y/n] " _ans_validate || _ans_validate="y"

      # Act only after both answers are collected
      (cd "$gen_dir" && env -u PROMPT_COMMAND just setup)

      # Keep hooks fresh irrespective of the answers
      (cd "$gen_dir" && just update-pre-commit || true)

      # Always run validate, retry once if fixers changed files
      if (cd "$gen_dir" && env -u PROMPT_COMMAND just validate); then
        :
      else
        echo "Initial validate failed, retrying after fixer changes..." >&2
        (cd "$gen_dir" && env -u PROMPT_COMMAND just validate)
      fi
    else
      echo "Non-interactive shell detected; run inside the project:"
      echo "  (cd \"$gen_dir\" && just setup && just update-pre-commit && just validate)"
    fi

# Test a template end-to-end using defaults, then run just setup/test/validate, and clean up.

# Usage: just test-the-template TEMPLATE_NAME
test-the-template template_name:
    #!/usr/bin/env bash
    set -euo pipefail
    # Ensure inner git operations (in generated projects) don't write into this repo's temporary index
    unset GIT_INDEX_FILE || true
    tmpl="{{ template_name }}"
    if [ -z "$tmpl" ]; then
      echo "Usage: just test-the-template TEMPLATE_NAME" >&2
      exit 2
    fi

    if [ -d "$tmpl" ] || [ -f "$tmpl/cookiecutter.json" ]; then
      :
    elif [ -d "templates/$tmpl" ] || [ -f "templates/$tmpl/cookiecutter.json" ]; then
      tmpl="templates/$tmpl"
    else
      candidates="$(find templates -mindepth 1 -maxdepth 2 -type f -name cookiecutter.json -printf '%h\n' 2>/dev/null | rg "/$tmpl$" || true)"
      if [ -z "$candidates" ]; then
        echo "Template '$tmpl' not found. Try one of:" >&2
        find templates -mindepth 1 -maxdepth 2 -type f -name cookiecutter.json -printf '  - %h\n' 2>/dev/null || true
        exit 5
      fi
      tmpl="$candidates"
    fi

    just setup
    tmp="$(mktemp -d)"
    cleanup() { rm -rf "$tmp"; }
    trap cleanup EXIT
    echo "Generating into temp dir: $tmp"
    cookiecutter "$tmpl" --no-input -o "$tmp"
    projdir="$(find "$tmp" -mindepth 1 -maxdepth 1 -type d | head -n1 || true)"
    if [ -z "$projdir" ]; then
      echo "Failed to locate generated project directory under $tmp" >&2
      exit 3
    fi
    echo "Project dir: $projdir"
    if [ ! -f "$projdir/justfile" ]; then
      echo "No justfile found in generated project. Skipping setup/test/validate." >&2
      exit 4
    fi
    # Initialize a temporary git repository so pre-commit can run inside validate
    (cd "$projdir" && git init)
    (cd "$projdir" && git config user.email "tester@example.com")
    (cd "$projdir" && git config user.name "Template Tester")
    if [ ! -f "$projdir/.gitignore" ]; then
      printf "%s\n" "build/" "dist/" ".cache/" "compile_commands.json" > "$projdir/.gitignore"
    fi
    # Stage all files so validate/pre-commit can operate on a complete tree
    (cd "$projdir" && git add -A)
    # Preemptively trust mise config files to avoid interactive prompts in CI/pre-commit
    if command -v mise >/dev/null 2>&1; then (cd "$projdir" && mise trust -a || true); fi
    (cd "$projdir" && env -u PROMPT_COMMAND just setup)
    (cd "$projdir" && just test)
    if (cd "$projdir" && env -u PROMPT_COMMAND just validate); then
      :
    else
      echo "Initial validate failed, retrying after fixer changes..." >&2
      (cd "$projdir" && env -u PROMPT_COMMAND just validate)
    fi

    # Enforce package/test-package contract:
    # If the template exposes 'just package', then it must also expose and pass 'just test-package'.
    recipes="$(cd "$projdir" && just --summary | tr -d '\r' || true)"
    if printf '%s\n' "$recipes" | rg -x 'package' >/dev/null; then
      if ! printf '%s\n' "$recipes" | rg -x 'test-package' >/dev/null; then
        echo "Template exposes 'just package' but is missing required 'just test-package'." >&2
        exit 7
      fi
      echo "Running 'just test-package' because 'package' is present..."
      (cd "$projdir" && just test-package)
    fi

    echo "Template '$tmpl' passed setup, test, validate, and package/test-package checks."

# ------------------------------------------------------------------------------
# Pre-commit validation helpers and commands
# ------------------------------------------------------------------------------

# Bootstrap pre-commit availability and environments
[private]
_precommit_bootstrap:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
    if ! command -v pre-commit >/dev/null 2>&1; then
      echo "pre-commit is not installed. Run 'just setup' first (installs via pipx)." >&2
      exit 1
    fi
    # Ensure environments exist to avoid first-run latency during validation
    pre-commit install --install-hooks >/dev/null 2>&1 || true

# Run pre-commit on all files with retry (to account for fixers)
[private]
_precommit_all: _precommit_bootstrap
    #!/usr/bin/env bash
    set -euo pipefail
    if pre-commit run --all-files; then
      :
    else
      echo "Initial pre-commit run failed, retrying after potential fixes..." >&2
      pre-commit run --all-files
    fi

# Run pre-commit on a ref range with retry
[private]
_precommit_range base_ref head_ref: _precommit_bootstrap
    #!/usr/bin/env bash
    set -euo pipefail
    if pre-commit run --from-ref "{{ base_ref }}" --to-ref "{{ head_ref }}"; then
      :
    else
      echo "Initial pre-commit run (range) failed, retrying after potential fixes..." >&2
      pre-commit run --from-ref "{{ base_ref }}" --to-ref "{{ head_ref }}"
    fi

# # Validate all files with pre-commit (runs fixers and re-runs if needed)
validate:
    #!/usr/bin/env bash
    set -euo pipefail
    just _precommit_all

# Update pre-commit hook revisions to latest for this repository
update-pre-commit:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
    pre-commit autoupdate

## Validate only changed files with pre-commit (default: origin/HEAD..HEAD)
## Usage:
##   just validate-changes                 # compare origin/HEAD..HEAD
##   just validate-changes base=origin/main

# #   just validate-changes base=origin/main head=HEAD
validate-changes base='origin/HEAD' head='HEAD':
    #!/usr/bin/env bash
    set -euo pipefail
    base_ref="{{ base }}"
    head_ref="{{ head }}"

    # Fallbacks if origin/HEAD is missing (e.g., no upstream configured)
    if ! git rev-parse --verify --quiet "$base_ref" >/dev/null; then
      if git rev-parse --verify --quiet origin/main >/dev/null; then
        base_ref="origin/main"
      elif git rev-parse --verify --quiet origin/master >/dev/null; then
        base_ref="origin/master"
      else
        echo "Base ref '$base_ref' not found; falling back to HEAD~1" >&2
        base_ref="HEAD~1"
      fi
    fi

    # Delegate to private range runner
    just _precommit_range base_ref="$base_ref" head_ref="$head_ref"
