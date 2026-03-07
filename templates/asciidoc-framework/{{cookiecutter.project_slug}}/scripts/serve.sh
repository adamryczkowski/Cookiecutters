#!/usr/bin/env bash
# Serve generated HTML locally for {{ cookiecutter.project_title }}
# - Scans DOCS_DIR (default: docs) for all .adoc files (non-recursive)
# - If single file: serves it directly
# - If multiple files: prompts user to select which one to serve
# - Serves from BUILD_DIR (default: docs/build) on http://127.0.0.1:8000
# - Fully offline preview
{% raw %}
set -euo pipefail

# ============================================================================
# Configurable paths (edit these in-code to customize)
# ============================================================================
DOCS_DIR="${DOCS_DIR:-docs}"
BUILD_DIR="${BUILD_DIR:-docs/build}"
PORT="${PORT:-8000}"
HOST="${HOST:-127.0.0.1}"

# ============================================================================
# Find all .adoc files in DOCS_DIR (non-recursive)
# ============================================================================
mapfile -t ADOC_FILES < <(find "$DOCS_DIR" -maxdepth 1 -name '*.adoc' -type f | sort)

if [ ${#ADOC_FILES[@]} -eq 0 ]; then
  echo "No .adoc files found in $DOCS_DIR" >&2
  exit 1
fi

# ============================================================================
# Select which file to serve
# ============================================================================
SELECTED_FILE=""

if [ ${#ADOC_FILES[@]} -eq 1 ]; then
  # Single file - use it directly
  SELECTED_FILE="${ADOC_FILES[0]}"
  echo "Found single .adoc file: $SELECTED_FILE"
else
  # Multiple files - prompt user to select
  echo "Found ${#ADOC_FILES[@]} .adoc files in $DOCS_DIR:"
  echo ""

  # Check if fzf is available for interactive selection
  if command -v fzf >/dev/null 2>&1; then
    echo "Select a file to serve (use arrow keys and Enter):"
    SELECTED_FILE=$(printf '%s\n' "${ADOC_FILES[@]}" | fzf --prompt="Select file to serve: " --height=10 --reverse)
  else
    # Fallback to numbered selection
    for i in "${!ADOC_FILES[@]}"; do
      echo "  $((i + 1)). ${ADOC_FILES[$i]}"
    done
    echo ""

    while true; do
      read -r -p "Enter the number of the file to serve (1-${#ADOC_FILES[@]}): " selection
      if [[ "$selection" =~ ^[0-9]+$ ]] && [ "$selection" -ge 1 ] && [ "$selection" -le "${#ADOC_FILES[@]}" ]; then
        SELECTED_FILE="${ADOC_FILES[$((selection - 1))]}"
        break
      else
        echo "Invalid selection. Please enter a number between 1 and ${#ADOC_FILES[@]}."
      fi
    done
  fi
fi

if [ -z "$SELECTED_FILE" ]; then
  echo "No file selected." >&2
  exit 1
fi

# ============================================================================
# Build the selected file if needed
# ============================================================================
base_name="$(basename "$SELECTED_FILE" .adoc)"
html_file="$BUILD_DIR/${base_name}.html"

if [ ! -f "$html_file" ]; then
  echo "HTML output not found at $html_file. Building HTML first..."
  # Build just this file by setting environment and calling build script
  # We use a temporary approach: build all files (simple) or could be optimized
  bash ./scripts/build-html.sh
fi

# Verify the file exists now
if [ ! -f "$html_file" ]; then
  echo "Error: Failed to build $html_file" >&2
  exit 1
fi

# ============================================================================
# Serve the HTML
# ============================================================================
cd "$BUILD_DIR"

echo ""
echo "Serving $base_name.html at http://${HOST}:${PORT}/${base_name}.html"
echo "Press Ctrl+C to stop the server."
echo ""

# Prefer Python's http.server (ubiquitous)
if command -v python3 >/dev/null 2>&1; then
  # Using exec so Ctrl-C stops the server cleanly
  exec python3 -m http.server "${PORT}" --bind "${HOST}"
fi

# Fallback: Ruby webrick if available
if command -v ruby >/dev/null 2>&1; then
  cat >_serve.rb <<'RUBY'
require 'webrick'
port = (ENV['PORT'] || '8000').to_i
root = Dir.pwd
server = WEBrick::HTTPServer.new(Port: port, DocumentRoot: root, BindAddress: ENV['HOST'] || '127.0.0.1')
trap('INT') { server.shutdown }
server.start
RUBY
  echo "Serving via Ruby WEBrick"
  HOST="${HOST}" PORT="${PORT}" exec ruby _serve.rb
fi

echo "No supported static server found (python3 or ruby). Please install Python 3."
exit 1
{% endraw %}

