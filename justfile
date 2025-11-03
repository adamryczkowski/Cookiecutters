# justfile for managing Cookiecutter templates in this repo
# See: https://just.systems/man/en

set shell := ["bash", "-euo", "pipefail", "-c"]

# Default: show help
default: help

# Show available actions
help:
    #!/usr/bin/env bash
    just --list

# Setup: ensure cookiecutter available via pipx
setup:
    #!/usr/bin/env bash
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

# List installed and local templates
list-templates:
    #!/usr/bin/env bash
    echo "== Installed templates (cookiecutter) =="
    if cookiecutter --help | rg -q -- "--list-installed"; then
      cookiecutter --list-installed || true
    elif cookiecutter --help | rg -q -- "--list-templates"; then
      cookiecutter --list-templates || true
    else
      echo "(Your cookiecutter does not support listing installed templates.)"
    fi
    echo
    echo "== Local templates in this repo =="
    find . -maxdepth 2 -type f -name cookiecutter.json -printf "%h\n" | sed 's|^\./||' | sort || true

# Apply a template to a target path with interactive prompts for unspecified variables.
# Usage: just apply-the-template TEMPLATE_NAME PROJECT_NAME PROJECT_PATH
apply-the-template template_name project_name project_path:
    #!/usr/bin/env bash
    set -euo pipefail
    # Values are provided by just via interpolation:
    tmpl="{{template_name}}"; name="{{project_name}}"; dest="{{project_path}}"
    if [ -z "$tmpl" ] || [ -z "$name" ] || [ -z "$dest" ]; then
      echo "Usage: just apply-the-template TEMPLATE_NAME PROJECT_NAME PROJECT_PATH" >&2
      exit 2
    fi
    just setup
    parent="$(dirname "$dest")"
    target_basename="$(basename "$dest")"
    mkdir -p "$parent"
    # Snapshot directories before generation
    before="$(find "$parent" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort)"
    # Generate project; cookiecutter will prompt for other values
    cookiecutter "$tmpl" -o "$parent" project_name="$name"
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
    echo "Created project at: $gen_dir. Run `just validate` inside the project to fix the formatting and check everything is OK."

# Test a template end-to-end using defaults, then run just setup/test/validate, and clean up.
# Usage: just test-the-template TEMPLATE_NAME
test-the-template template_name:
    #!/usr/bin/env bash
    set -euo pipefail
    tmpl="{{template_name}}"
    if [ -z "$tmpl" ]; then
      echo "Usage: just test-the-template TEMPLATE_NAME" >&2
      exit 2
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
    (cd "$projdir" && git add .)
    # Commit may fail if nothing to commit; ignore non-zero exit
    (cd "$projdir" && git commit -m "Initial commit" >/dev/null 2>&1 || true)
    (cd "$projdir" && just setup)
    (cd "$projdir" && just test)
    if (cd "$projdir" && just validate); then
      :
    else
      echo "Initial validate failed, retrying after fixer changes..." >&2
      (cd "$projdir" && just validate)
    fi
    echo "Template '$tmpl' passed setup, test, and validate."

# ------------------------------------------------------------------------------
# Pre-commit validation helpers and commands
# ------------------------------------------------------------------------------

## Private: core pre-commit runner with retry to account for fixers
_precommit_core cmd:
    #!/usr/bin/env bash
    set -euo pipefail
    if ! command -v pre-commit >/dev/null 2>&1; then
      echo "pre-commit is not installed. Install it, e.g.: pipx install pre-commit" >&2
      exit 1
    fi
    # Ensure environments exist to avoid first-run latency during validation
    pre-commit install --install-hooks >/dev/null 2>&1 || true

    # Run once; if fixers modify files and return non-zero, run again
    if bash -lc "{{cmd}}"; then
      :
    else
      echo "Initial pre-commit run failed, retrying after potential fixes..." >&2
      bash -lc "{{cmd}}"
    fi

## Validate all files with pre-commit (runs fixers and re-runs if needed)
validate:
    #!/usr/bin/env bash
    set -euo pipefail
    just _precommit_core cmd='pre-commit run --all-files'

## Validate only changed files with pre-commit (default: origin/HEAD..HEAD)
## Usage:
##   just validate-changes                 # compare origin/HEAD..HEAD
##   just validate-changes base=origin/main
##   just validate-changes base=origin/main head=HEAD
validate-changes base='origin/HEAD' head='HEAD':
    #!/usr/bin/env bash
    set -euo pipefail
    base_ref="{{base}}"
    head_ref="{{head}}"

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

    just _precommit_core cmd="pre-commit run --from-ref $base_ref --to-ref $head_ref"