# Pre-commit/prek hooks management recipes
# This module provides recipes for managing prek hooks

# Install prek if missing
[private]
install-prek: install-pipx
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v prek >/dev/null 2>&1; then
      exit 0
    fi
    pipx install prek

# Install prek hooks into .git/hooks
[private]
install-hooks-prek: install-prek
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -d .git ]; then
      prek install --install-hooks
    else
      echo "Not a git repository; skipping prek hook install" >&2
    fi

# Run formatting hooks (fixers that modify files)
[private]
format-prek: install-prek
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"

    # Helper function to run a formatter with clean output
    run_fmt() {
      local hook_id="$1"
      local extra_args="${2:-}"
      echo "Running $hook_id..."
      local output
      output=$(prek run "$hook_id" --all-files $extra_args 2>&1) || true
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
    run_fmt mixed-line-ending
    run_fmt fix-byte-order-marker
    run_fmt yamlfix
    run_fmt shfmt
    run_fmt taplo-format
    run_fmt format-justfiles
    run_fmt codespell
    run_fmt typos
    run_fmt tidy-gitignore
    echo "==> Formatting complete"

# Run all prek hooks on all files
[private]
validate-prek: install-prek
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
    echo "==> Running all prek hooks"
    prek run --all-files

# Upgrade prek hooks to their latest versions
upgrade-prek-dependencies: install-prek
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="${HOME}/.local/bin:${PATH}"
    # Use --freeze to pin to commit hashes and avoid mutable tag warnings
    prek auto-update --freeze

# Alias for upgrade-prek-dependencies (legacy name)
alias update-prek := upgrade-prek-dependencies

# Backward-compatible alias (required by template hooks)
alias update-pre-commit := upgrade-prek-dependencies
