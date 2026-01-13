#!/usr/bin/env bash
# Watch sources and rebuild HTML+PDF on changes for {{ cookiecutter.project_title }}
# Requires: fd (or find) and entr
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if ! command -v entr >/dev/null 2>&1; then
  echo "Error: 'entr' not found. Install it (e.g., on Ubuntu: sudo apt-get install entr) and retry." >&2
  exit 1
fi

# Prefer 'fd' if available, fallback to 'find'
if command -v fd >/dev/null 2>&1; then
  LIST_CMD=(fd -a -t f -e adoc -E build -E vendor -E .asciidoctor . "${ROOT_DIR}/docs")
else
  LIST_CMD=(find "${ROOT_DIR}/docs" -type f -name "*.adoc" ! -path "*/build/*" ! -path "*/vendor/*" ! -path "*/.asciidoctor/*")
fi

# Prepare file list for entr on stdin
FILES="$("${LIST_CMD[@]}" || true)"
if [ -z "${FILES}" ]; then
  echo "No .adoc files found under docs/. Creating docs/index.adoc if missing." >&2
  mkdir -p "${ROOT_DIR}/docs"
  touch "${ROOT_DIR}/docs/index.adoc"
  FILES="${ROOT_DIR}/docs/index.adoc"
fi

# Use a subshell to feed entr
# - Rebuild both formats on any change
# - Clear screen for readability
# shellcheck disable=SC2016 # Single quotes are intentional - ROOT_DIR is embedded via quote escaping
echo "${FILES}" | entr -r bash -c '
  set -euo pipefail
  cd "'"${ROOT_DIR}"'"
  clear || true
  echo "==> Change detected. Rebuilding HTML and PDF..."
  bash ./scripts/build-html.sh
  bash ./scripts/build-pdf.sh
  echo "==> Rebuild completed at $(date)"
'
