# justfile for managing Cookiecutter templates in this repo
# See: https://just.systems/man/en

set shell := ["bash", "-euo", "pipefail", "-c"]

# Default: show help
default: help

# Show available actions
help:
    #!/usr/bin/env bash
    just --list
    echo
    echo "== Available templates =="
    just list-templates

# Setup: ensure tools (pipx, cookiecutter, prek) and install prek hooks
setup: ensure-tools install-hooks

# Spack installation directory

spack_dir := env_var("HOME") / ".local/share/spack"

[private]
ensure-tools: ensure-spack
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
    # Disable keyring to avoid hangs on systems with misconfigured keyring
    export POETRY_KEYRING_ENABLED=false

    # Warn about active Spack environments that could interfere
    if [ -n "${SPACK_ENV:-}" ]; then
      echo ""
      echo "⚠️  WARNING: A Spack environment is currently active: $SPACK_ENV"
      echo "   This may interfere with template generation."
      echo "   Consider running 'despacktivate' or 'spack env deactivate' first."
      echo ""
      read -r -p "Continue anyway? [y/N]: " response
      if [[ ! "$response" =~ ^[Yy]$ ]]; then
        echo "Aborted. Please deactivate the Spack environment and try again."
        exit 1
      fi
    fi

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
    # Ensure prek is present (align with template behavior)
    command -v prek >/dev/null 2>&1 || pipx install prek
    # Ensure poetry is present (needed for version-discovery)
    command -v poetry >/dev/null 2>&1 || pipx install poetry
    # Install version-discovery package
    # Fast-path: skip poetry install if the command already works
    # This avoids the slow poetry install no-op on every invocation
    if [ -d "version-discovery" ]; then
      if (cd version-discovery && poetry run spack-version-discovery --help >/dev/null 2>&1); then
        echo "✓ spack-version-discovery is already installed."
      else
        echo "Installing spack-version-discovery..."
        (cd version-discovery && poetry install --quiet)
        # Verify the command is available
        if ! (cd version-discovery && poetry run spack-version-discovery --help >/dev/null 2>&1); then
          echo "ERROR: spack-version-discovery command not available after poetry install" >&2
          echo "Try removing version-discovery/.venv and running 'just setup' again" >&2
          exit 1
        fi
      fi
    fi

    # Detect and report available package managers for version discovery
    # This helps users understand which sources will be available
    echo ""
    echo "=== Package Manager Detection ==="
    # spack
    SPACK_DIR="${HOME}/.local/share/spack"
    if [ -d "$SPACK_DIR" ] && [ -x "$SPACK_DIR/bin/spack" ]; then
      spack_version=$("$SPACK_DIR/bin/spack" --version 2>/dev/null || echo "unknown")
      echo "✓ spack: $spack_version"
    else
      echo "✗ spack: not found (will be installed during setup)"
    fi
    # mise
    if command -v mise >/dev/null 2>&1; then
      mise_version=$(mise --version 2>/dev/null | head -1 || echo "unknown")
      echo "✓ mise: $mise_version"
    else
      echo "✗ mise: not found"
    fi
    # pyenv
    if command -v pyenv >/dev/null 2>&1; then
      pyenv_version=$(pyenv --version 2>/dev/null | cut -d' ' -f2 || echo "unknown")
      echo "✓ pyenv: $pyenv_version"
    else
      echo "✗ pyenv: not found"
    fi
    # micromamba/mamba/conda
    # Note: micromamba --version outputs just the version number (e.g., "2.5.0")
    if command -v micromamba >/dev/null 2>&1; then
      micromamba_version=$(micromamba --version 2>/dev/null | head -1 || echo "unknown")
      echo "✓ micromamba: $micromamba_version"
    elif command -v mamba >/dev/null 2>&1; then
      mamba_version=$(mamba --version 2>/dev/null | head -1 || echo "unknown")
      echo "✓ mamba: $mamba_version"
    elif command -v conda >/dev/null 2>&1; then
      conda_version=$(conda --version 2>/dev/null | cut -d' ' -f2 || echo "unknown")
      echo "✓ conda: $conda_version"
    elif [ -x "${HOME}/.local/bin/micromamba" ]; then
      micromamba_version=$("${HOME}/.local/bin/micromamba" --version 2>/dev/null | head -1 || echo "unknown")
      echo "✓ micromamba: $micromamba_version (at ~/.local/bin/micromamba)"
    elif [ -x "${HOME}/.local/share/mamba/bin/micromamba" ]; then
      micromamba_version=$("${HOME}/.local/share/mamba/bin/micromamba" --version 2>/dev/null | head -1 || echo "unknown")
      echo "✓ micromamba: $micromamba_version (at ~/.local/share/mamba)"
    else
      echo "✗ mamba/micromamba/conda: not found"
    fi
    # vcpkg
    # Note: vcpkg version outputs date-based versions like "2025-12-16-44bb3ce..."
    # We extract the date part (YYYY-MM-DD) as the version
    if command -v vcpkg >/dev/null 2>&1; then
      vcpkg_version=$(vcpkg version 2>/dev/null | grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}' | head -1 || echo "unknown")
      echo "✓ vcpkg: $vcpkg_version"
    elif [ -x "${HOME}/.local/share/vcpkg/vcpkg" ]; then
      vcpkg_version=$("${HOME}/.local/share/vcpkg/vcpkg" version 2>/dev/null | grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}' | head -1 || echo "unknown")
      echo "✓ vcpkg: $vcpkg_version (at ~/.local/share/vcpkg)"
    else
      echo "✗ vcpkg: not found"
    fi
    echo ""

    # Ensure shellcheck is available for pre-commit hooks
    ./scripts/ensure-shellcheck.sh

    # Install root workspace venv with all sub-projects (optional - may fail if pylxd deps unavailable)
    # This provides CLIs like lxd-test, monorepo-builder, spack-version-discovery
    # Skip if SKIP_WORKSPACE_VENV is set (e.g., in LXD container tests)
    if [ "${SKIP_WORKSPACE_VENV:-}" != "1" ]; then
      just ensure-workspace-venv || echo "⚠ Workspace venv installation failed (optional - continuing)"
    fi

# Install the unified workspace venv with all sub-projects as editable dependencies
[private]
ensure-workspace-venv:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
    export POETRY_KEYRING_ENABLED=false

    # Check if root pyproject.toml exists
    if [ ! -f "pyproject.toml" ]; then
      echo "ERROR: Root pyproject.toml not found" >&2
      exit 1
    fi

    # Fast-path: skip if venv exists and all CLIs work
    # Poetry creates venv in cache directory, use poetry env info to find it
    VENV_PATH=$(poetry env info --path 2>/dev/null || true)
    if [ -n "$VENV_PATH" ] && [ -d "$VENV_PATH" ]; then
      VENV_BIN="$VENV_PATH/bin"
      if [ -x "$VENV_BIN/python" ]; then
        # Check if all CLIs are available
        if "$VENV_BIN/spack-version-discovery" --help >/dev/null 2>&1 && \
           "$VENV_BIN/monorepo-builder" --help >/dev/null 2>&1 && \
           "$VENV_BIN/lxd-test" --help >/dev/null 2>&1; then
          echo "✓ Workspace venv is already set up with all CLIs."
          echo ""
          echo "To activate: eval \$(poetry env activate)"
          echo "Or run: just activate"
          exit 0
        fi
      fi
    fi

    echo "Installing workspace venv with all sub-projects..."
    poetry install --quiet

    echo ""
    echo "✓ Workspace venv installed successfully!"
    echo ""
    echo "Available CLIs after activation:"
    echo "  - spack-version-discovery  (from version-discovery/)"
    echo "  - monorepo-builder         (from scripts/monorepo-builder/)"
    echo "  - lxd-test                 (from tests/lxd/)"
    echo ""
    echo "To activate: eval \$(poetry env activate)"
    echo "Or run: just activate"

# Show command to activate the workspace venv (provides all CLIs)
activate:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
    VENV_PATH=$(poetry env info --path 2>/dev/null || true)
    if [ -z "$VENV_PATH" ] || [ ! -d "$VENV_PATH" ]; then
      echo "Workspace venv not found. Run 'just setup' first." >&2
      exit 1
    fi
    echo ""
    echo "Run this command to activate the workspace venv:"
    echo ""
    echo "  eval \$(poetry env activate)"
    echo ""
    echo "After activation, these CLIs will be available:"
    echo "  - spack-version-discovery"
    echo "  - monorepo-builder"
    echo "  - lxd-test"
    echo ""

# Ensure Spack is installed to ~/.local/share/spack
[private]
ensure-spack:
    #!/usr/bin/env bash
    set -euo pipefail
    SPACK_DIR="{{ spack_dir }}"

    # Pre-check: Verify Python has working ctypes (required by Spack)
    if ! python3 -c 'import ctypes' 2>/dev/null; then
      echo ""
      echo "ERROR: Python's ctypes module is broken on this system." >&2
      echo "" >&2
      echo "This is typically caused by mixed Python packages from different sources" >&2
      echo "(e.g., Ubuntu official repos + deadsnakes PPA)." >&2
      echo "" >&2
      echo "To fix, try one of these commands:" >&2
      echo "  sudo apt install --reinstall python3 python3-minimal libpython3-stdlib" >&2
      echo "  # or for Python 3.12 specifically:" >&2
      echo "  sudo apt install --reinstall python3.12 python3.12-minimal libpython3.12-minimal libpython3.12-stdlib" >&2
      echo "" >&2
      echo "Spack requires a working Python installation to function." >&2
      exit 1
    fi

    if [ -d "$SPACK_DIR" ] && [ -x "$SPACK_DIR/bin/spack" ]; then
      echo "Spack is already installed at $SPACK_DIR"
    else
      echo "Installing Spack to $SPACK_DIR..."
      mkdir -p "$(dirname "$SPACK_DIR")"
      git clone -c feature.manyFiles=true --depth=2 https://github.com/spack/spack.git "$SPACK_DIR"
      echo ""
      echo "Spack installed successfully!"
      "$SPACK_DIR/bin/spack" --version
      echo ""
      echo "To use Spack in your shell, add the following to your ~/.bashrc:"
      echo "  . $SPACK_DIR/share/spack/setup-env.sh"
      echo ""
    fi

# Clean up Spack disk usage by pushing packages to cache, running garbage collection, and cleaning temp files
spack-cleanup *args:
    #!/usr/bin/env bash
    set -euo pipefail
    SPACK_DIR="{{ spack_dir }}"

    if [ ! -d "$SPACK_DIR" ]; then
      echo "Spack is not installed at $SPACK_DIR"
      echo "Run 'just setup' first to install Spack."
      exit 1
    fi

    # Source Spack environment
    . "$SPACK_DIR/share/spack/setup-env.sh"

    # Run the cleanup script
    ./scripts/spack-cleanup.sh {{ args }}

# Completely remove Spack and all its downloaded/built artifacts
spack-purge:
    #!/usr/bin/env bash
    set -euo pipefail
    SPACK_DIR="{{ spack_dir }}"

    echo "=== Spack Purge ==="
    echo ""
    echo "This will COMPLETELY REMOVE Spack and all installed packages."
    echo ""
    echo "The following directories will be deleted:"
    echo "  - $SPACK_DIR (Spack installation)"
    if [ -d "$HOME/.spack" ]; then
      echo "  - $HOME/.spack (Spack user configuration and caches)"
    fi
    echo ""
    echo "WARNING: This action is IRREVERSIBLE!"
    echo "All Spack-installed packages will need to be rebuilt from scratch."
    echo ""
    read -r -p "Are you sure you want to continue? [y/N]: " response
    if [[ ! "$response" =~ ^[Yy]$ ]]; then
      echo "Aborted."
      exit 0
    fi

    # Second confirmation for safety
    echo ""
    read -r -p "Type 'PURGE' to confirm deletion: " confirm
    if [[ "$confirm" != "PURGE" ]]; then
      echo "Confirmation failed. Aborted."
      exit 0
    fi

    echo ""
    echo "Removing Spack..."

    # Remove Spack installation directory
    if [ -d "$SPACK_DIR" ]; then
      echo "Removing $SPACK_DIR..."
      rm -rf "$SPACK_DIR"
      echo "  Done."
    else
      echo "Spack installation not found at $SPACK_DIR"
    fi

    # Remove Spack user configuration and caches
    if [ -d "$HOME/.spack" ]; then
      echo "Removing $HOME/.spack..."
      rm -rf "$HOME/.spack"
      echo "  Done."
    fi

    echo ""
    echo "=== Spack Purge Complete ==="
    echo ""
    echo "Spack and all its artifacts have been removed."
    echo "Run 'just setup' to reinstall Spack."

[private]
install-hooks: ensure-tools
    #!/usr/bin/env bash
    set -euo pipefail
    # Trust mise.toml if mise is available (prevents errors during npm install reshim)
    if command -v mise >/dev/null 2>&1 && [ -f mise.toml ]; then
      mise trust mise.toml 2>/dev/null || true
    fi
    if [ -d .git ]; then
      prek install --install-hooks
    else
      echo "Not a git repository; skipping prek hook install" >&2
    fi

# List available templates in this repo
list-templates:
    #!/usr/bin/env bash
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

    # Check if target folder exists and is not empty
    if [ -d "$dest" ] && [ -n "$(ls -A "$dest" 2>/dev/null)" ]; then
      echo "ERROR: Target folder '$dest' is not empty." >&2
      echo "The target folder must be empty or non-existent to apply a template." >&2
      echo "Please remove the contents or choose a different destination path." >&2
      exit 3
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
    # For simple-python-1: ask for Python version first, then offer Python environment selection
    # For simple-cpp23: ask for both GCC and LLVM versions (both required for matrix builds)
    # For slidev-presentation: ask for Node.js version
    python_path=""  # Will be written to .project-config for Python templates
    python_version=""
    gcc_version=""
    llvm_version=""
    cmake_version=""
    ninja_version=""
    node_version=""
    node_path=""
    protoc_version=""
    protoc_source=""
    rust_version=""
    use_spack=""

    if [[ "$tmpl" == *"simple-cpp23"* ]]; then
      echo ""
      echo "=== C++23 Build Environment Selection ==="
      echo "This template requires BOTH GCC and LLVM/Clang for matrix builds (gcc/llvm × Debug/Release)."
      echo ""

      # Helper function to parse version discovery result (path:source:version)
      parse_result() {
        local result="$1"
        echo "${result%%:*}"  # path
      }
      parse_source() {
        local result="$1"
        local rest="${result#*:}"
        echo "${rest%%:*}"  # source
      }
      parse_version() {
        local result="$1"
        echo "${result##*:}"  # version
      }

      # GCC Selection
      echo ""
      echo "=== GCC Compiler Selection ==="
      echo "Minimum version for C++23: GCC 14+"
      echo ""

      gcc_result_file=$(mktemp)
      trap "rm -f '$gcc_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select gcc -c ">=14") | tail -1 > "$gcc_result_file"
      gcc_result=$(cat "$gcc_result_file")
      rm -f "$gcc_result_file"

      if [[ -z "$gcc_result" ]] || [[ "$gcc_result" == *"Cancelled"* ]]; then
        echo "GCC selection cancelled." >&2
        exit 6
      fi

      gcc_path=$(parse_result "$gcc_result")
      gcc_source=$(parse_source "$gcc_result")
      gcc_version=$(parse_version "$gcc_result")

      if [[ "$gcc_source" == "spack-install" ]]; then
        echo ""
        echo "GCC $gcc_version will be installed via Spack."
      else
        echo ""
        echo "Selected GCC: $gcc_version ($gcc_source)"
        [[ -n "$gcc_path" ]] && echo "Path: $gcc_path"
      fi

      # LLVM/Clang Selection
      echo ""
      echo "=== LLVM/Clang Compiler Selection ==="
      echo "Minimum version for C++23: LLVM/Clang 18+"
      echo ""

      llvm_result_file=$(mktemp)
      trap "rm -f '$llvm_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select llvm -c ">=18") | tail -1 > "$llvm_result_file"
      llvm_result=$(cat "$llvm_result_file")
      rm -f "$llvm_result_file"

      if [[ -z "$llvm_result" ]] || [[ "$llvm_result" == *"Cancelled"* ]]; then
        echo "LLVM selection cancelled." >&2
        exit 6
      fi

      llvm_path=$(parse_result "$llvm_result")
      llvm_source=$(parse_source "$llvm_result")
      llvm_version=$(parse_version "$llvm_result")

      if [[ "$llvm_source" == "spack-install" ]]; then
        echo ""
        echo "LLVM/Clang $llvm_version will be installed via Spack."
      else
        echo ""
        echo "Selected LLVM/Clang: $llvm_version ($llvm_source)"
        [[ -n "$llvm_path" ]] && echo "Path: $llvm_path"
      fi

      # CMake Selection
      echo ""
      echo "=== CMake Selection ==="
      echo ""

      cmake_result_file=$(mktemp)
      trap "rm -f '$cmake_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select cmake -c ">=3.28") | tail -1 > "$cmake_result_file"
      cmake_result=$(cat "$cmake_result_file")
      rm -f "$cmake_result_file"

      if [[ -z "$cmake_result" ]] || [[ "$cmake_result" == *"Cancelled"* ]]; then
        echo "CMake selection cancelled." >&2
        exit 6
      fi

      cmake_path=$(parse_result "$cmake_result")
      cmake_source=$(parse_source "$cmake_result")
      cmake_version=$(parse_version "$cmake_result")

      if [[ "$cmake_source" == "spack-install" ]]; then
        echo ""
        echo "CMake $cmake_version will be installed via Spack."
      else
        echo ""
        echo "Selected CMake: $cmake_version ($cmake_source)"
        [[ -n "$cmake_path" ]] && echo "Path: $cmake_path"
      fi

      # Ninja Selection
      echo ""
      echo "=== Ninja Selection ==="
      echo ""

      ninja_result_file=$(mktemp)
      trap "rm -f '$ninja_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select ninja -c ">=1.11") | tail -1 > "$ninja_result_file"
      ninja_result=$(cat "$ninja_result_file")
      rm -f "$ninja_result_file"

      if [[ -z "$ninja_result" ]] || [[ "$ninja_result" == *"Cancelled"* ]]; then
        echo "Ninja selection cancelled." >&2
        exit 6
      fi

      ninja_path=$(parse_result "$ninja_result")
      ninja_source=$(parse_source "$ninja_result")
      ninja_version=$(parse_version "$ninja_result")

      if [[ "$ninja_source" == "spack-install" ]]; then
        echo ""
        echo "Ninja $ninja_version will be installed via Spack."
      else
        echo ""
        echo "Selected Ninja: $ninja_version ($ninja_source)"
        [[ -n "$ninja_path" ]] && echo "Path: $ninja_path"
      fi

      echo ""
      echo "=== Configuration Summary ==="
      echo "The template will use Spack to manage compilers and build tools."
      echo "Spack will be installed automatically if not present."
      echo ""
      echo "Selected configuration:"
      echo "  - GCC $gcc_version (source: $gcc_source)"
      echo "  - LLVM/Clang $llvm_version (source: $llvm_source)"
      echo "  - CMake $cmake_version (source: $cmake_source)"
      echo "  - Ninja $ninja_version (source: $ninja_source)"
      echo ""
    elif [[ "$tmpl" == *"nanobind-cpp23-poetry"* ]]; then
      # This template needs BOTH Python and C++ compilers/build tools
      echo ""
      echo "=== Nanobind C++23 Poetry Build Environment Selection ==="
      echo "This template requires Python, GCC, LLVM/Clang, CMake, and Ninja."
      echo ""

      # Helper function to parse version discovery result (path:source:version)
      parse_result() {
        local result="$1"
        echo "${result%%:*}"  # path
      }
      parse_source() {
        local result="$1"
        local rest="${result#*:}"
        echo "${rest%%:*}"  # source
      }
      parse_version() {
        local result="$1"
        echo "${result##*:}"  # version
      }

      # Python Selection
      echo ""
      echo "=== Python Selection ==="
      echo "Minimum version: Python 3.12+"
      echo ""

      python_result_file=$(mktemp)
      trap "rm -f '$python_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select python -c ">=3.12") | tail -1 > "$python_result_file"
      python_result=$(cat "$python_result_file")
      rm -f "$python_result_file"

      if [[ -z "$python_result" ]] || [[ "$python_result" == *"Cancelled"* ]]; then
        echo "Python selection cancelled." >&2
        exit 6
      fi

      python_path=$(parse_result "$python_result")
      python_source=$(parse_source "$python_result")
      python_version=$(parse_version "$python_result")

      # Determine use_spack based on source
      if [[ "$python_source" == "spack_installed" ]] || [[ "$python_source" == "spack-install" ]]; then
        use_spack="true"
        if [[ "$python_source" == "spack-install" ]]; then
          echo ""
          echo "Python $python_version will be installed via Spack."
        else
          echo ""
          echo "Selected Python: $python_version (spack_installed)"
          [[ -n "$python_path" ]] && echo "Path: $python_path"
        fi
      else
        use_spack="false"
        echo ""
        echo "Selected Python: $python_version ($python_source)"
        [[ -n "$python_path" ]] && echo "Path: $python_path"
      fi

      # GCC Selection
      echo ""
      echo "=== GCC Compiler Selection ==="
      echo "Minimum version for C++23: GCC 14+"
      echo ""

      gcc_result_file=$(mktemp)
      trap "rm -f '$gcc_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select gcc -c ">=14") | tail -1 > "$gcc_result_file"
      gcc_result=$(cat "$gcc_result_file")
      rm -f "$gcc_result_file"

      if [[ -z "$gcc_result" ]] || [[ "$gcc_result" == *"Cancelled"* ]]; then
        echo "GCC selection cancelled." >&2
        exit 6
      fi

      gcc_path=$(parse_result "$gcc_result")
      gcc_source=$(parse_source "$gcc_result")
      gcc_version=$(parse_version "$gcc_result")

      if [[ "$gcc_source" == "spack-install" ]]; then
        echo ""
        echo "GCC $gcc_version will be installed via Spack."
      else
        echo ""
        echo "Selected GCC: $gcc_version ($gcc_source)"
        [[ -n "$gcc_path" ]] && echo "Path: $gcc_path"
      fi

      # LLVM/Clang Selection
      echo ""
      echo "=== LLVM/Clang Compiler Selection ==="
      echo "Minimum version for C++23: LLVM/Clang 18+"
      echo ""

      llvm_result_file=$(mktemp)
      trap "rm -f '$llvm_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select llvm -c ">=18") | tail -1 > "$llvm_result_file"
      llvm_result=$(cat "$llvm_result_file")
      rm -f "$llvm_result_file"

      if [[ -z "$llvm_result" ]] || [[ "$llvm_result" == *"Cancelled"* ]]; then
        echo "LLVM selection cancelled." >&2
        exit 6
      fi

      llvm_path=$(parse_result "$llvm_result")
      llvm_source=$(parse_source "$llvm_result")
      llvm_version=$(parse_version "$llvm_result")

      if [[ "$llvm_source" == "spack-install" ]]; then
        echo ""
        echo "LLVM/Clang $llvm_version will be installed via Spack."
      else
        echo ""
        echo "Selected LLVM/Clang: $llvm_version ($llvm_source)"
        [[ -n "$llvm_path" ]] && echo "Path: $llvm_path"
      fi

      # CMake Selection
      echo ""
      echo "=== CMake Selection ==="
      echo ""

      cmake_result_file=$(mktemp)
      trap "rm -f '$cmake_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select cmake -c ">=3.28") | tail -1 > "$cmake_result_file"
      cmake_result=$(cat "$cmake_result_file")
      rm -f "$cmake_result_file"

      if [[ -z "$cmake_result" ]] || [[ "$cmake_result" == *"Cancelled"* ]]; then
        echo "CMake selection cancelled." >&2
        exit 6
      fi

      cmake_path=$(parse_result "$cmake_result")
      cmake_source=$(parse_source "$cmake_result")
      cmake_version=$(parse_version "$cmake_result")

      if [[ "$cmake_source" == "spack-install" ]]; then
        echo ""
        echo "CMake $cmake_version will be installed via Spack."
      else
        echo ""
        echo "Selected CMake: $cmake_version ($cmake_source)"
        [[ -n "$cmake_path" ]] && echo "Path: $cmake_path"
      fi

      # Ninja Selection
      echo ""
      echo "=== Ninja Selection ==="
      echo ""

      ninja_result_file=$(mktemp)
      trap "rm -f '$ninja_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select ninja -c ">=1.11") | tail -1 > "$ninja_result_file"
      ninja_result=$(cat "$ninja_result_file")
      rm -f "$ninja_result_file"

      if [[ -z "$ninja_result" ]] || [[ "$ninja_result" == *"Cancelled"* ]]; then
        echo "Ninja selection cancelled." >&2
        exit 6
      fi

      ninja_path=$(parse_result "$ninja_result")
      ninja_source=$(parse_source "$ninja_result")
      ninja_version=$(parse_version "$ninja_result")

      if [[ "$ninja_source" == "spack-install" ]]; then
        echo ""
        echo "Ninja $ninja_version will be installed via Spack."
      else
        echo ""
        echo "Selected Ninja: $ninja_version ($ninja_source)"
        [[ -n "$ninja_path" ]] && echo "Path: $ninja_path"
      fi

      echo ""
      echo "=== Configuration Summary ==="
      echo "The template will use Spack to manage Python, compilers, and build tools."
      echo "Spack will be installed automatically if not present."
      echo ""
      echo "Selected configuration:"
      echo "  - Python $python_version (source: $python_source)"
      echo "  - GCC $gcc_version (source: $gcc_source)"
      echo "  - LLVM/Clang $llvm_version (source: $llvm_source)"
      echo "  - CMake $cmake_version (source: $cmake_source)"
      echo "  - Ninja $ninja_version (source: $ninja_source)"
      echo ""
    elif [[ "$tmpl" == *"simple-python-1"* ]]; then
      echo ""
      echo "=== Python Environment Selection ==="
      echo ""

      # Use the version discovery CLI to select Python interactively
      # The CLI outputs the result to stdout in format: path:source:version
      # We use a temp file to capture the result while keeping the terminal interactive
      python_result_file=$(mktemp)
      trap "rm -f '$python_result_file'" EXIT

      # Run the select command interactively (stdin/stderr connected to terminal)
      # and capture only the final line (the result) to the temp file
      (cd version-discovery && poetry run spack-version-discovery select python -c ">=3.12") | tail -1 > "$python_result_file"

      python_result=$(cat "$python_result_file")
      rm -f "$python_result_file"

      if [[ -z "$python_result" ]] || [[ "$python_result" == *"Cancelled"* ]]; then
        echo "Python selection cancelled." >&2
        exit 6
      fi

      # Parse the result (format: path:source:version)
      python_path="${python_result%%:*}"
      rest="${python_result#*:}"
      python_source="${rest%%:*}"
      python_version="${rest##*:}"

      # Determine use_spack based on source
      if [[ "$python_source" == "spack_installed" ]] || [[ "$python_source" == "spack-install" ]]; then
        use_spack="true"
        if [[ "$python_source" == "spack-install" ]]; then
          echo ""
          echo "You selected to install Python $python_version via Spack. The generated project will"
          echo "automatically install Python via Spack when you run 'just setup'."
          echo ""
          # For spack-install, python_path will be set by spack-ensure.sh later
          python_path=""
        else
          echo ""
          echo "Selected Python: $python_version from Spack"
          echo "Path: $python_path"
          echo "The project will use this Spack Python for the virtualenv."
          echo ""
        fi
      else
        use_spack="false"
        echo ""
        echo "Selected Python: $python_version (${python_source})"
        echo "Path: $python_path"
        echo "The project will use this Python for the virtualenv."
        echo ""
      fi
    elif [[ "$tmpl" == *"mcp-server-python"* ]]; then
      echo ""
      echo "=== Python Environment Selection ==="
      echo ""

      # Use the version discovery CLI to select Python interactively
      # The CLI outputs the result to stdout in format: path:source:version
      # We use a temp file to capture the result while keeping the terminal interactive
      python_result_file=$(mktemp)
      trap "rm -f '$python_result_file'" EXIT

      # Run the select command interactively (stdin/stderr connected to terminal)
      # and capture only the final line (the result) to the temp file
      (cd version-discovery && poetry run spack-version-discovery select python -c ">=3.12") | tail -1 > "$python_result_file"

      python_result=$(cat "$python_result_file")
      rm -f "$python_result_file"

      if [[ -z "$python_result" ]] || [[ "$python_result" == *"Cancelled"* ]]; then
        echo "Python selection cancelled." >&2
        exit 6
      fi

      # Parse the result (format: path:source:version)
      python_path="${python_result%%:*}"
      rest="${python_result#*:}"
      python_source="${rest%%:*}"
      python_version="${rest##*:}"

      # Determine use_spack based on source
      if [[ "$python_source" == "spack_installed" ]] || [[ "$python_source" == "spack-install" ]]; then
        use_spack="true"
        if [[ "$python_source" == "spack-install" ]]; then
          echo ""
          echo "You selected to install Python $python_version via Spack. The generated project will"
          echo "automatically install Python via Spack when you run 'just setup'."
          echo ""
          # For spack-install, python_path will be set by spack-ensure.sh later
          python_path=""
        else
          echo ""
          echo "Selected Python: $python_version from Spack"
          echo "Path: $python_path"
          echo "The project will use this Spack Python for the virtualenv."
          echo ""
        fi
      else
        use_spack="false"
        echo ""
        echo "Selected Python: $python_version (${python_source})"
        echo "Path: $python_path"
        echo "The project will use this Python for the virtualenv."
        echo ""
      fi
    elif [[ "$tmpl" == *"complex-python-1"* ]]; then
      echo ""
      echo "=== Python Environment Selection ==="
      echo ""

      # Use the version discovery CLI to select Python interactively
      # The CLI outputs the result to stdout in format: path:source:version
      # We use a temp file to capture the result while keeping the terminal interactive
      python_result_file=$(mktemp)
      trap "rm -f '$python_result_file'" EXIT

      # Run the select command interactively (stdin/stderr connected to terminal)
      # and capture only the final line (the result) to the temp file
      (cd version-discovery && poetry run spack-version-discovery select python -c ">=3.12") | tail -1 > "$python_result_file"

      python_result=$(cat "$python_result_file")
      rm -f "$python_result_file"

      if [[ -z "$python_result" ]] || [[ "$python_result" == *"Cancelled"* ]]; then
        echo "Python selection cancelled." >&2
        exit 6
      fi

      # Parse the result (format: path:source:version)
      python_path="${python_result%%:*}"
      rest="${python_result#*:}"
      python_source="${rest%%:*}"
      python_version="${rest##*:}"

      # Determine use_spack based on source
      if [[ "$python_source" == "spack_installed" ]] || [[ "$python_source" == "spack-install" ]]; then
        use_spack="true"
        if [[ "$python_source" == "spack-install" ]]; then
          echo ""
          echo "You selected to install Python $python_version via Spack. The generated project will"
          echo "automatically install Python via Spack when you run 'just setup'."
          echo ""
          # For spack-install, python_path will be set by spack-ensure.sh later
          python_path=""
        else
          echo ""
          echo "Selected Python: $python_version from Spack"
          echo "Path: $python_path"
          echo "The project will use this Spack Python for the virtualenv."
          echo ""
        fi
      else
        use_spack="false"
        echo ""
        echo "Selected Python: $python_version (${python_source})"
        echo "Path: $python_path"
        echo "The project will use this Python for the virtualenv."
        echo ""
      fi
    elif [[ "$tmpl" == *"streamlit-component"* ]]; then
      echo ""
      echo "=== Streamlit Component Environment Selection ==="
      echo "This template requires Python (for Streamlit) and Node.js (for the frontend)."
      echo ""

      # Helper function to parse version discovery result (path:source:version)
      parse_result() {
        local result="$1"
        echo "${result%%:*}"  # path
      }
      parse_source() {
        local result="$1"
        local rest="${result#*:}"
        echo "${rest%%:*}"  # source
      }
      parse_version() {
        local result="$1"
        echo "${result##*:}"  # version
      }

      # Python Selection
      echo ""
      echo "=== Python Selection ==="
      echo "Minimum version: Python 3.10+ (Streamlit 1.53.0 requirement)"
      echo ""

      python_result_file=$(mktemp)
      trap "rm -f '$python_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select python -c ">=3.10") | tail -1 > "$python_result_file"
      python_result=$(cat "$python_result_file")
      rm -f "$python_result_file"

      if [[ -z "$python_result" ]] || [[ "$python_result" == *"Cancelled"* ]]; then
        echo "Python selection cancelled." >&2
        exit 6
      fi

      python_path=$(parse_result "$python_result")
      python_source=$(parse_source "$python_result")
      python_version=$(parse_version "$python_result")

      # Determine use_spack based on source
      if [[ "$python_source" == "spack_installed" ]] || [[ "$python_source" == "spack-install" ]]; then
        use_spack="true"
        if [[ "$python_source" == "spack-install" ]]; then
          echo ""
          echo "Python $python_version will be installed via Spack."
        else
          echo ""
          echo "Selected Python: $python_version (spack_installed)"
          [[ -n "$python_path" ]] && echo "Path: $python_path"
        fi
      else
        use_spack="false"
        echo ""
        echo "Selected Python: $python_version ($python_source)"
        [[ -n "$python_path" ]] && echo "Path: $python_path"
      fi

      # Node.js Selection
      echo ""
      echo "=== Node.js Selection ==="
      echo "Minimum version: Node.js 20+"
      echo ""

      node_result_file=$(mktemp)
      trap "rm -f '$node_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select node-js -c ">=20") | tail -1 > "$node_result_file"
      node_result=$(cat "$node_result_file")
      rm -f "$node_result_file"

      if [[ -z "$node_result" ]] || [[ "$node_result" == *"Cancelled"* ]]; then
        echo "Node.js selection cancelled." >&2
        exit 6
      fi

      node_path=$(parse_result "$node_result")
      node_source=$(parse_source "$node_result")
      node_version=$(parse_version "$node_result")

      echo ""
      echo "Selected Node.js: $node_version ($node_source)"
      [[ -n "$node_path" ]] && echo "Path: $node_path"

      # Protoc Selection (required for custom component build)
      echo ""
      echo "=== Protoc Selection ==="
      echo "Minimum version: Protoc 25+"
      echo ""

      protoc_result_file=$(mktemp)
      trap "rm -f '$protoc_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select protoc -c ">=25") | tail -1 > "$protoc_result_file"
      protoc_result=$(cat "$protoc_result_file")
      rm -f "$protoc_result_file"

      if [[ -z "$protoc_result" ]] || [[ "$protoc_result" == *"Cancelled"* ]]; then
        echo "Protoc selection cancelled." >&2
        exit 6
      fi

      protoc_path=$(parse_result "$protoc_result")
      protoc_source=$(parse_source "$protoc_result")
      protoc_version=$(parse_version "$protoc_result")

      echo ""
      echo "Selected Protoc: $protoc_version ($protoc_source)"
      [[ -n "$protoc_path" ]] && echo "Path: $protoc_path"

      # Streamlit version - hardcoded since it's a Python package (not a system tool)
      # Version 1.53.0 released Jan 14, 2026 - requires Python >=3.10
      streamlit_version="1.53.0"

      echo ""
      echo "=== Configuration Summary ==="
      echo "Selected configuration:"
      echo "  - Python $python_version (source: $python_source)"
      echo "  - Node.js $node_version (source: $node_source)"
      echo "  - Protoc $protoc_version (source: $protoc_source)"
      echo "  - Streamlit $streamlit_version (released Jan 14, 2026)"
      echo ""
    elif [[ "$tmpl" == *"slidev-presentation"* ]]; then
      echo ""
      echo "=== Node.js Version Selection ==="
      echo "Supported Node.js versions: 18+ (LTS versions: 18, 20, 22, 24)"
      echo ""

      # Use the version discovery CLI to select Node.js interactively
      # The CLI outputs the result to stdout in format: path:source:version
      # We use a temp file to capture the result while keeping the terminal interactive
      node_result_file=$(mktemp)
      trap "rm -f '$node_result_file'" EXIT

      # Run the select command interactively (stdin/stderr connected to terminal)
      # and capture only the final line (the result) to the temp file
      (cd version-discovery && poetry run spack-version-discovery select node-js -c ">=18") | tail -1 > "$node_result_file"

      node_result=$(cat "$node_result_file")
      rm -f "$node_result_file"

      if [[ -z "$node_result" ]] || [[ "$node_result" == *"Cancelled"* ]]; then
        echo "Node.js selection cancelled." >&2
        exit 6
      fi

      # Parse the result (format: path:source:version)
      node_path="${node_result%%:*}"
      rest="${node_result#*:}"
      node_source="${rest%%:*}"
      node_version="${rest##*:}"

      # Determine use_spack based on source
      if [[ "$node_source" == "spack_installed" ]] || [[ "$node_source" == "spack-install" ]]; then
        use_spack="true"
        if [[ "$node_source" == "spack-install" ]]; then
          echo ""
          echo "You selected to install Node.js $node_version via Spack. The generated project will"
          echo "automatically install Node.js via Spack when you run 'just setup'."
          echo ""
          # For spack-install, node_path will be set by spack-ensure.sh later
          node_path=""
        else
          echo ""
          echo "Selected Node.js: $node_version from Spack"
          echo "Path: $node_path"
          echo "The project will use this Spack Node.js."
          echo ""
        fi
      else
        use_spack="false"
        echo ""
        echo "Selected Node.js: $node_version (${node_source})"
        echo "Path: $node_path"
        echo "The project will use this Node.js installation."
        echo ""
      fi

      echo ""
      echo "=== Configuration Summary ==="
      echo "The template will use Spack to manage Node.js."
      echo "Spack will be installed automatically if not present."
      echo ""
      echo "Selected configuration:"
      echo "  - Node.js $node_version (source: $node_source)"
      echo ""
    elif [[ "$tmpl" == *"asciidoc-framework"* ]]; then
      echo ""
      echo "=== AsciiDoc Tool Version Selection ==="
      echo "The asciidoc-framework template requires Ruby, OpenJDK, Graphviz, and PlantUML."
      echo "These will be managed via Spack."
      echo ""

      # Ruby version selection
      echo "--- Ruby Version ---"
      ruby_result_file=$(mktemp)
      trap "rm -f '$ruby_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select ruby -c ">=3.0") | tail -1 > "$ruby_result_file"
      ruby_result=$(cat "$ruby_result_file")
      rm -f "$ruby_result_file"

      if [[ -z "$ruby_result" ]] || [[ "$ruby_result" == *"Cancelled"* ]]; then
        echo "Ruby selection cancelled." >&2
        exit 6
      fi

      ruby_path="${ruby_result%%:*}"
      rest="${ruby_result#*:}"
      ruby_source="${rest%%:*}"
      ruby_version="${rest##*:}"
      ruby_full_version="$ruby_version"
      ruby_external_prefix=""

      # If user selected a system Ruby, register it as an external package in Spack
      if [[ "$ruby_source" == "system_path" ]] || [[ "$ruby_source" == "mise" ]]; then
        # Extract prefix from path (e.g., /path/to/ruby/bin/ruby -> /path/to/ruby)
        if [[ -n "$ruby_path" ]]; then
          ruby_external_prefix=$(dirname "$(dirname "$ruby_path")")
          echo "Using system Ruby $ruby_version from $ruby_external_prefix"
        fi
      fi

      echo ""
      echo "--- OpenJDK Version ---"
      openjdk_result_file=$(mktemp)
      trap "rm -f '$openjdk_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select openjdk -c ">=11") | tail -1 > "$openjdk_result_file"
      openjdk_result=$(cat "$openjdk_result_file")
      rm -f "$openjdk_result_file"

      if [[ -z "$openjdk_result" ]] || [[ "$openjdk_result" == *"Cancelled"* ]]; then
        echo "OpenJDK selection cancelled." >&2
        exit 6
      fi

      openjdk_path="${openjdk_result%%:*}"
      rest="${openjdk_result#*:}"
      openjdk_source="${rest%%:*}"
      openjdk_version="${rest##*:}"
      openjdk_full_version="$openjdk_version"
      openjdk_external_prefix=""

      # If user selected a system OpenJDK, register it as an external package in Spack
      if [[ "$openjdk_source" == "system_path" ]] || [[ "$openjdk_source" == "mise" ]]; then
        if [[ -n "$openjdk_path" ]]; then
          openjdk_external_prefix=$(dirname "$(dirname "$openjdk_path")")
          echo "Using system OpenJDK $openjdk_version from $openjdk_external_prefix"
        fi
      elif [[ "$openjdk_source" == "spack_installed" ]]; then
        # Already installed in Spack - get the prefix
        openjdk_external_prefix=$(dirname "$(dirname "$openjdk_path")")
        echo "Using Spack-installed OpenJDK $openjdk_version from $openjdk_external_prefix"
      fi

      echo ""
      echo "--- Graphviz Version ---"
      graphviz_result_file=$(mktemp)
      trap "rm -f '$graphviz_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select graphviz -c ">=2.0") | tail -1 > "$graphviz_result_file"
      graphviz_result=$(cat "$graphviz_result_file")
      rm -f "$graphviz_result_file"

      if [[ -z "$graphviz_result" ]] || [[ "$graphviz_result" == *"Cancelled"* ]]; then
        echo "Graphviz selection cancelled." >&2
        exit 6
      fi

      graphviz_path="${graphviz_result%%:*}"
      rest="${graphviz_result#*:}"
      graphviz_source="${rest%%:*}"
      graphviz_version="${rest##*:}"
      graphviz_full_version="$graphviz_version"
      graphviz_external_prefix=""

      # If user selected a system Graphviz, register it as an external package in Spack
      if [[ "$graphviz_source" == "system_path" ]] || [[ "$graphviz_source" == "mise" ]]; then
        if [[ -n "$graphviz_path" ]]; then
          graphviz_external_prefix=$(dirname "$(dirname "$graphviz_path")")
          echo "Using system Graphviz $graphviz_version from $graphviz_external_prefix"
        fi
      elif [[ "$graphviz_source" == "spack_installed" ]]; then
        graphviz_external_prefix=$(dirname "$(dirname "$graphviz_path")")
        echo "Using Spack-installed Graphviz $graphviz_version from $graphviz_external_prefix"
      fi

      # PlantUML: auto-select the latest version (typically only one available)
      echo ""
      echo "--- PlantUML Version ---"
      echo "Auto-selecting latest PlantUML version..."
      plantuml_result_file=$(mktemp)
      trap "rm -f '$plantuml_result_file'" EXIT
      # Use check command to get the best matching version without interactive prompt
      (cd version-discovery && poetry run spack-version-discovery check plantuml -c ">=1.0" 2>&1) | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1 > "$plantuml_result_file" || true
      plantuml_version=$(cat "$plantuml_result_file")
      rm -f "$plantuml_result_file"

      if [[ -z "$plantuml_version" ]]; then
        # Fallback: use a known good version
        plantuml_version="1.2025.1"
        echo "Using default PlantUML version: $plantuml_version"
      else
        echo "Selected PlantUML: $plantuml_version"
      fi
      plantuml_full_version="$plantuml_version"
      plantuml_external_prefix=""
      # PlantUML is typically installed via Spack, no external detection for now

      echo ""
      echo "=== Configuration Summary ==="
      echo "The template will use Spack to manage AsciiDoc tools."
      echo "External tools will be registered with Spack (no rebuild)."
      echo ""
      echo "Selected configuration:"
      if [[ -n "$ruby_external_prefix" ]]; then
        echo "  - Ruby $ruby_full_version (external: $ruby_external_prefix)"
      else
        echo "  - Ruby $ruby_full_version (will be installed via Spack)"
      fi
      if [[ -n "$openjdk_external_prefix" ]]; then
        echo "  - OpenJDK $openjdk_full_version (external: $openjdk_external_prefix)"
      else
        echo "  - OpenJDK $openjdk_full_version (will be installed via Spack)"
      fi
      if [[ -n "$graphviz_external_prefix" ]]; then
        echo "  - Graphviz $graphviz_full_version (external: $graphviz_external_prefix)"
      else
        echo "  - Graphviz $graphviz_full_version (will be installed via Spack)"
      fi
      if [[ -n "$plantuml_external_prefix" ]]; then
        echo "  - PlantUML $plantuml_full_version (external: $plantuml_external_prefix)"
      else
        echo "  - PlantUML $plantuml_full_version (will be installed via Spack)"
      fi
      echo ""
    elif [[ "$tmpl" == *"simple-rust"* ]]; then
      echo ""
      echo "=== Rust Toolchain Selection ==="
      echo "Minimum version: Rust 1.85+ (for Rust Edition 2024)"
      echo ""

      # Helper function to parse version discovery result (path:source:version)
      parse_result() {
        local result="$1"
        echo "${result%%:*}"  # path
      }
      parse_source() {
        local result="$1"
        local rest="${result#*:}"
        echo "${rest%%:*}"  # source
      }
      parse_version() {
        local result="$1"
        echo "${result##*:}"  # version
      }

      # Rust Selection
      rust_result_file=$(mktemp)
      trap "rm -f '$rust_result_file'" EXIT
      (cd version-discovery && poetry run spack-version-discovery select rust -c ">=1.85") | tail -1 > "$rust_result_file"
      rust_result=$(cat "$rust_result_file")
      rm -f "$rust_result_file"

      if [[ -z "$rust_result" ]] || [[ "$rust_result" == *"Cancelled"* ]]; then
        echo "Rust selection cancelled." >&2
        exit 6
      fi

      rust_path=$(parse_result "$rust_result")
      rust_source=$(parse_source "$rust_result")
      rust_version=$(parse_version "$rust_result")

      # Determine use_spack based on source
      if [[ "$rust_source" == "spack_installed" ]] || [[ "$rust_source" == "spack-install" ]]; then
        use_spack="true"
        if [[ "$rust_source" == "spack-install" ]]; then
          echo ""
          echo "Rust $rust_version will be installed via Spack."
        else
          echo ""
          echo "Selected Rust: $rust_version (spack_installed)"
          [[ -n "$rust_path" ]] && echo "Path: $rust_path"
        fi
      else
        use_spack="false"
        echo ""
        echo "Selected Rust: $rust_version ($rust_source)"
        [[ -n "$rust_path" ]] && echo "Path: $rust_path"
      fi

      echo ""
      echo "=== Configuration Summary ==="
      echo "Selected configuration:"
      echo "  - Rust $rust_version (source: $rust_source)"
      echo ""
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
    # Resolve parent to real path to handle symlinks correctly
    parent="$(realpath "$parent")"
    dest="$parent/$target_basename"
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
      extra_args+=("_project_slug=$target_basename")
      extra_args+=("_python_version=$python_version")
      # Infer _use_mamba from version resolution source (mamba or mamba_remote)
      if [[ "$python_source" == "mamba" ]] || [[ "$python_source" == "mamba_remote" ]]; then
        extra_args+=("_use_mamba=y")
      fi
    fi
    if [[ "$tmpl" == *"complex-python-1"* ]]; then
      extra_args+=("_python_version=$python_version")
    fi
    if [[ "$tmpl" == *"mcp-server-python"* ]]; then
      extra_args+=("_project_slug=$target_basename")
      extra_args+=("_python_version=$python_version")
      # Infer _use_mamba from version resolution source (mamba or mamba_remote)
      if [[ "$python_source" == "mamba" ]] || [[ "$python_source" == "mamba_remote" ]]; then
        extra_args+=("_use_mamba=y")
      fi
    fi
    if [[ "$tmpl" == *"streamlit-component"* ]]; then
      extra_args+=("_project_slug=$target_basename")
      extra_args+=("_python_version=$python_version")
      extra_args+=("_node_version=$node_version")
      extra_args+=("_protoc_version=$protoc_version")
      extra_args+=("_streamlit_version=$streamlit_version")
      # Infer _use_mamba from version resolution source (mamba or mamba_remote)
      if [[ "$python_source" == "mamba" ]] || [[ "$python_source" == "mamba_remote" ]]; then
        extra_args+=("_use_mamba=y")
      fi
      # Infer _use_mise from version resolution source (mise or mise_remote)
      # Note: protoc is also managed by mise, so check both node and protoc sources
      if [[ "$node_source" == "mise" ]] || [[ "$node_source" == "mise_remote" ]] || \
         [[ "$protoc_source" == "mise" ]] || [[ "$protoc_source" == "mise_remote" ]]; then
        extra_args+=("_use_mise=y")
      fi
    fi
    if [[ "$tmpl" == *"nanobind-cpp23-poetry"* ]]; then
      extra_args+=("_python_version=$python_version")
      extra_args+=("_gcc_version=$gcc_version")
      extra_args+=("_llvm_version=$llvm_version")
      extra_args+=("_cmake_version=$cmake_version")
      extra_args+=("_ninja_version=$ninja_version")
    fi
    if [[ "$tmpl" == *"slidev-presentation"* ]]; then
      extra_args+=("_node_version=$node_version")
    fi
    if [[ "$tmpl" == *"simple-rust"* ]]; then
      extra_args+=("_rust_version=$rust_version")
      extra_args+=("_use_spack=${use_spack:-true}")
    fi
    if [[ "$tmpl" == *"asciidoc-framework"* ]]; then
      extra_args+=("_ruby_version=$ruby_full_version")
      extra_args+=("_ruby_external_prefix=$ruby_external_prefix")
      extra_args+=("_openjdk_version=$openjdk_full_version")
      extra_args+=("_openjdk_external_prefix=$openjdk_external_prefix")
      extra_args+=("_graphviz_version=$graphviz_full_version")
      extra_args+=("_graphviz_external_prefix=$graphviz_external_prefix")
      extra_args+=("_plantuml_version=$plantuml_full_version")
      extra_args+=("_plantuml_external_prefix=$plantuml_external_prefix")
    fi
    # Generate project using config file for author defaults and extra args for template-specific values
    # Set COOKIECUTTER_REPO_ROOT so hooks can find shared-scripts
    COOKIECUTTER_REPO_ROOT="$(pwd)" cookiecutter --config-file "$tmpcfg" "$tmpl" -o "$parent" project_name="$name" repo_name="$target_basename" "${extra_args[@]}"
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
    if [[ "$tmpl" == *"simple-python-1"* ]] || [[ "$tmpl" == *"nanobind-cpp23-poetry"* ]] || [[ "$tmpl" == *"complex-python-1"* ]] || [[ "$tmpl" == *"mcp-server-python"* ]] || [[ "$tmpl" == *"streamlit-component"* ]]; then
      # Determine if mamba should be used based on selected source (mamba or mamba_remote)
      use_mamba="false"
      if [[ "${python_source:-}" == "mamba" ]] || [[ "${python_source:-}" == "mamba_remote" ]]; then
        use_mamba="true"
      fi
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
        echo "USE_MAMBA=\"${use_mamba}\""
      } > "$gen_dir/.project-config"
    fi
    if [[ "$tmpl" == *"slidev-presentation"* ]]; then
      {
        echo "# Machine-specific project configuration"
        echo "# Generated by apply-the-template - add to .gitignore"
        echo "# Re-run 'just apply-the-template' or edit manually to change"
        if [ -n "${node_path:-}" ]; then
          echo "NODE_PATH=\"$node_path\""
        else
          echo "NODE_PATH=\"\""
        fi
        echo "USE_SPACK=\"${use_spack:-false}\""
      } > "$gen_dir/.project-config"
    fi
    # Stage all files so validation/prek can see them
    git -C "$gen_dir" add -A
    echo "Created project at: $gen_dir."
    # Prompt first, then always run update-prek and validate to make the project ready.
    if [ -t 0 ]; then
      # Ask both questions first to avoid waiting between prompts
      read -r -p "Run 'just update-prek' inside '$gen_dir' now? [Y/n] " _ans_update || _ans_update="y"
      read -r -p "Run 'just validate' inside '$gen_dir' now? [Y/n] " _ans_validate || _ans_validate="y"

      # Run update-prek BEFORE setup if user said yes
      # This ensures prek hooks are installed with the latest versions,
      # avoiding two separate hook initializations (old versions, then new versions)
      case "${_ans_update:-y}" in
        [Yy]|[Yy][Ee][Ss]|"")
          echo "Updating prek hook versions before setup..."
          (cd "$gen_dir" && prek auto-update || true)
          ;;
      esac

      # Now run setup (which will install hooks with the updated versions)
      (cd "$gen_dir" && env -u PROMPT_COMMAND just setup)

      # Run validate only if user said yes (no retry - fail immediately if hooks fail)
      case "${_ans_validate:-y}" in
        [Yy]|[Yy][Ee][Ss]|"")
          (cd "$gen_dir" && env -u PROMPT_COMMAND just validate)
          ;;
      esac
    else
      echo "Non-interactive shell detected; run inside the project:"
      echo "  (cd \"$gen_dir\" && prek auto-update && just setup && just validate)"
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

    # Auto-select tool versions for Spack-based templates
    extra_context=""
    if [ -x "scripts/auto-select-versions.sh" ]; then
      versions=$(./scripts/auto-select-versions.sh "$tmpl" 2>/dev/null || true)
      if [ -n "$versions" ]; then
        extra_context="$versions"
        echo "Auto-selected versions: $extra_context"
      fi
    fi

    # shellcheck disable=SC2086
    # Set COOKIECUTTER_REPO_ROOT so hooks can find shared-scripts
    # Set PYTHONPATH so hooks can import cookiecutter_hooks
    COOKIECUTTER_REPO_ROOT="$(pwd)" PYTHONPATH="$(pwd)/scripts/cookiecutter-hooks:${PYTHONPATH:-}" cookiecutter "$tmpl" --no-input -o "$tmp" $extra_context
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
    # Initialize a temporary git repository so prek can run inside validate
    (cd "$projdir" && git init)
    (cd "$projdir" && git config user.email "tester@example.com")
    (cd "$projdir" && git config user.name "Template Tester")
    if [ ! -f "$projdir/.gitignore" ]; then
      printf "%s\n" "build/" "dist/" ".cache/" "compile_commands.json" > "$projdir/.gitignore"
    fi
    # Stage all files so validate/prek can operate on a complete tree
    (cd "$projdir" && git add -A)
    # Preemptively trust mise config files to avoid interactive prompts in CI/prek
    if command -v mise >/dev/null 2>&1; then (cd "$projdir" && mise trust -a || true); fi
    # Generate .project-config for Python templates when using Spack
    # This is needed because test-the-template bypasses apply-the-template which normally creates this file
    if [[ "$tmpl" == *"simple-python-1"* ]] || [[ "$tmpl" == *"nanobind-cpp23-poetry"* ]] || [[ "$tmpl" == *"complex-python-1"* ]] || [[ "$tmpl" == *"mcp-server-python"* ]] || [[ "$tmpl" == *"streamlit-component"* ]]; then
      # Check if _use_spack=true was in the extra_context
      if [[ "$extra_context" == *"_use_spack=true"* ]]; then
        {
          echo "# Machine-specific project configuration"
          echo "# Generated by test-the-template for testing"
          echo "PYTHON_PATH=\"\""
          echo "USE_SPACK=\"true\""
        } > "$projdir/.project-config"
        echo "Generated .project-config with USE_SPACK=true"
      fi
    fi
    # Run prek auto-update before setup to ensure hooks are installed with latest versions
    (cd "$projdir" && prek auto-update || true)
    (cd "$projdir" && env -u PROMPT_COMMAND just setup)
    (cd "$projdir" && just test)
    # Run validate once - fail immediately if hooks fail (no retry)
    (cd "$projdir" && env -u PROMPT_COMMAND just validate)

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
# Monorepo Builder commands
# ------------------------------------------------------------------------------

# Ensure monorepo-builder dependencies are installed
[private]
_monorepo_builder_setup:
    #!/usr/bin/env bash
    set -euo pipefail
    export POETRY_KEYRING_ENABLED=false
    if [ ! -d "scripts/monorepo-builder/.venv" ]; then
      echo "Installing monorepo-builder dependencies..."
      (cd scripts/monorepo-builder && poetry install --quiet)
    fi

# Create a new monorepo from multiple cookiecutter templates
create-monorepo *args: _monorepo_builder_setup
    #!/usr/bin/env bash
    set -euo pipefail
    cd scripts/monorepo-builder
    poetry run monorepo-builder create {{ args }}

# List templates available for monorepo creation
list-monorepo-templates *args: _monorepo_builder_setup
    #!/usr/bin/env bash
    set -euo pipefail
    cd scripts/monorepo-builder
    poetry run monorepo-builder list-templates {{ args }}

# ------------------------------------------------------------------------------
# Prek validation helpers and commands
# ------------------------------------------------------------------------------

# Bootstrap prek availability and environments
[private]
_prek_bootstrap:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
    if ! command -v prek >/dev/null 2>&1; then
      echo "prek is not installed. Run 'just setup' first (installs via pipx)." >&2
      exit 1
    fi
    # Trust mise.toml if mise is available (prevents errors during npm install reshim)
    if command -v mise >/dev/null 2>&1 && [ -f mise.toml ]; then
      mise trust mise.toml 2>/dev/null || true
    fi
    # Ensure environments exist to avoid first-run latency during validation
    prek install --install-hooks >/dev/null 2>&1 || true

# Run formatting hooks (fixers that modify files)

# Shows a line before each formatter and reports only if files were modified.
format: _prek_bootstrap
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"

    # Helper function to run a formatter with clean output
    run_fmt() {
      local hook_id="$1"
      echo "Running $hook_id..."
      local output
      output=$(prek run "$hook_id" --all-files 2>&1) || true
      # Check if hook exists
      if echo "$output" | grep -q "No hook with id"; then
        return 0
      fi
      # Show files that were modified
      if echo "$output" | grep -qE "(Fixing|Fixed|files were modified)"; then
        echo "$output" | grep -E "^Fixing" | head -20 || true
      fi
    }

    echo "==> Running formatting hooks"
    run_fmt end-of-file-fixer
    run_fmt trailing-whitespace
    run_fmt yamlfix
    run_fmt format-justfiles
    echo "==> Formatting complete"

# Validate all files with prek (runs format first, then all hooks once)
validate: format
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
    prek run --all-files

# Update prek hook revisions to latest for this repository
update-prek:
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
    prek auto-update

## Validate only changed files with prek (default: origin/HEAD..HEAD)
## Usage:
##   just validate-changes                 # compare origin/HEAD..HEAD
##   just validate-changes base=origin/main

# #   just validate-changes base=origin/main head=HEAD
validate-changes base='origin/HEAD' head='HEAD': format
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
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

    # Run prek on the changed files (once, after format)
    prek run --from-ref "$base_ref" --to-ref "$head_ref"

# ------------------------------------------------------------------------------
# Package Manager Installation Actions
# ------------------------------------------------------------------------------
# These actions install/upgrade/uninstall various package managers to the user's
# home directory (~/.local/share/<tool-name>). Each tool creates a bash
# integration file in ~/.bashrc.d/ for shell integration.
#
# To enable these integrations, add the following to your ~/.bashrc:
#
#   # Source all files in ~/.bashrc.d
#   if [ -d "$HOME/.bashrc.d" ]; then
#       for f in "$HOME/.bashrc.d"/*.bash; do
#           [ -r "$f" ] && . "$f"
#       done
#   fi
# ------------------------------------------------------------------------------

# Install Spack package manager to ~/.local/share/spack
install-spack:
    ./scripts/install-spack.sh

# Upgrade Spack to the latest version
upgrade-spack:
    ./scripts/upgrade-spack.sh

# Uninstall Spack (only if installed via install-spack)
uninstall-spack:
    ./scripts/uninstall-spack.sh

# Install Mamba (via micromamba) to ~/.local/share/mamba
install-mamba:
    ./scripts/install-mamba.sh

# Upgrade Mamba to the latest version
upgrade-mamba:
    ./scripts/upgrade-mamba.sh

# Uninstall Mamba (only if installed via install-mamba)
uninstall-mamba:
    ./scripts/uninstall-mamba.sh

# Install mise (mise-en-place) to ~/.local/bin/mise with data in ~/.local/share/mise
install-mise:
    ./scripts/install-mise.sh

# Upgrade mise to the latest version
upgrade-mise:
    ./scripts/upgrade-mise.sh

# Uninstall mise (only if installed via install-mise)
uninstall-mise:
    ./scripts/uninstall-mise.sh

# Install vcpkg C/C++ package manager to ~/.local/share/vcpkg
install-vcpkg:
    ./scripts/install-vcpkg.sh

# Upgrade vcpkg to the latest version
upgrade-vcpkg:
    ./scripts/upgrade-vcpkg.sh

# Uninstall vcpkg (only if installed via install-vcpkg)
uninstall-vcpkg:
    ./scripts/uninstall-vcpkg.sh

# ------------------------------------------------------------------------------
# LXD Container Testing
# ------------------------------------------------------------------------------
# These actions run template tests inside isolated LXD containers running
# vanilla Ubuntu 24.04 LTS. This ensures templates work on a clean system.
#
# Prerequisites:
#   - LXD installed and configured (sudo snap install lxd && sudo lxd init --auto)
#   - User in lxd group (sudo adduser $USER lxd && newgrp lxd)
#   - Ubuntu 24.04 image available (lxc image copy ubuntu:24.04 local: --alias ubuntu-2404)
#
# Environment variables for remote LXD:
#   LXD_ENDPOINT - Remote LXD HTTPS endpoint (e.g., https://host:8443)
#   LXD_CERT     - Path to client certificate (default: ~/.config/lxc/client.crt)
#   LXD_KEY      - Path to client key (default: ~/.config/lxc/client.key)
#   LXD_KEEP_CONTAINERS - Set to 1 to keep containers after test for debugging
# ------------------------------------------------------------------------------

# Ensure LXD test dependencies are installed
[private]
_lxd_test_setup:
    #!/usr/bin/env bash
    set -euo pipefail
    export POETRY_KEYRING_ENABLED=false
    if [ ! -d "tests/lxd/.venv" ]; then
      echo "Installing LXD test dependencies..."
      (cd tests/lxd && poetry install)
    fi

# Test a single template in an LXD container (Playbook A: full template test)
# Parameters:
#   template_name: Name of the template to test (e.g., simple-python-1)
#   image: Container image (default: ubuntu:24.04)

# host: LXD host endpoint (default: local, or set to https://host:8443 for remote)
test-template-in-container template_name image="ubuntu:24.04" host="local": _lxd_test_setup
    #!/usr/bin/env bash
    set -euo pipefail
    export LXD_IMAGE="{{ image }}"
    if [ "{{ host }}" != "local" ]; then
      export LXD_ENDPOINT="{{ host }}"
    fi
    cd tests/lxd
    poetry run pytest test_full_template.py -k "{{ template_name }}" -v

# Test an initialized template in an LXD container (Playbook B)
# Parameters:
#   template_name: Name of the template to test (e.g., simple-python-1)
#   image: Container image (default: ubuntu:24.04)

# host: LXD host endpoint (default: local, or set to https://host:8443 for remote)
test-initialized-in-container template_name image="ubuntu:24.04" host="local": _lxd_test_setup
    #!/usr/bin/env bash
    set -euo pipefail
    export LXD_IMAGE="{{ image }}"
    if [ "{{ host }}" != "local" ]; then
      export LXD_ENDPOINT="{{ host }}"
    fi
    cd tests/lxd
    poetry run pytest test_initialized_template.py -k "{{ template_name }}" -v

# Test all templates in LXD containers (both playbooks)
# Parameters:
#   image: Container image (default: ubuntu:24.04)

# host: LXD host endpoint (default: local, or set to https://host:8443 for remote)
test-all-in-containers image="ubuntu:24.04" host="local": _lxd_test_setup
    #!/usr/bin/env bash
    set -euo pipefail
    export LXD_IMAGE="{{ image }}"
    if [ "{{ host }}" != "local" ]; then
      export LXD_ENDPOINT="{{ host }}"
    fi
    cd tests/lxd
    poetry run pytest -v

# Test all templates in LXD containers in parallel
# Parameters:
#   jobs: Number of parallel jobs (default: 4)
#   image: Container image (default: ubuntu:24.04)

# host: LXD host endpoint (default: local, or set to https://host:8443 for remote)
test-all-in-containers-parallel jobs="4" image="ubuntu:24.04" host="local": _lxd_test_setup
    #!/usr/bin/env bash
    set -euo pipefail
    export LXD_IMAGE="{{ image }}"
    if [ "{{ host }}" != "local" ]; then
      export LXD_ENDPOINT="{{ host }}"
    fi
    cd tests/lxd
    poetry run pytest -v -n {{ jobs }}

# ------------------------------------------------------------------------------
# Remote LXD Testing via SSH
# ------------------------------------------------------------------------------
# These actions run template tests on a remote host via SSH. The source code is
# synced to the remote host, and tests run using the remote host's local LXD.
#
# This is the recommended approach for remote testing because:
#   - Uses existing SSH access (no LXD network configuration needed)
#   - No port 8443 or certificate setup required
#   - Works through firewalls (only SSH port 22 needed)
#
# Prerequisites on remote host:
#   - LXD installed and configured
#   - just command runner installed (apt install just)
#   - SSH access configured (key-based authentication recommended)
# ------------------------------------------------------------------------------
# Test a single template on a remote LXD host via SSH (Playbook A: full template test)
# Parameters:
#   template_name: Name of the template to test (e.g., simple-python-1)
#   ssh_host: SSH destination (e.g., adam@192.168.42.106)

# image: Container image (default: ubuntu:24.04)
test-template-remote template_name ssh_host image="ubuntu:24.04":
    ./scripts/lxd-test-remote.sh "{{ ssh_host }}" full "{{ template_name }}" "{{ image }}"

# Test an initialized template on a remote LXD host via SSH (Playbook B)
# Parameters:
#   template_name: Name of the template to test (e.g., simple-python-1)
#   ssh_host: SSH destination (e.g., adam@192.168.42.106)

# image: Container image (default: ubuntu:24.04)
test-initialized-remote template_name ssh_host image="ubuntu:24.04":
    ./scripts/lxd-test-remote.sh "{{ ssh_host }}" initialized "{{ template_name }}" "{{ image }}"
