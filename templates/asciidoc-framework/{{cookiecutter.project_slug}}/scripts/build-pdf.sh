#!/usr/bin/env bash
# Build PDF documentation for {{ cookiecutter.project_title }}
# - Uses offline diagrams via asciidoctor-diagram
# - Outputs to build/pdf
set -euo pipefail
# Avoid unbound PROMPT_COMMAND under -u in some environments
PROMPT_COMMAND="${PROMPT_COMMAND-}"

# Ensure output and cache directories exist
mkdir -p build/pdf .asciidoctor/diagram-cache

# Activate Spack environment if available (for ruby/java/graphviz/plantuml)
if [ -f ".spack-activate.sh" ]; then
  # shellcheck disable=SC1091
  source ./.spack-activate.sh
fi

# Ensure Spack view is on PATH
if [ -d ".spack-env/view/bin" ]; then
  export PATH="$(pwd)/.spack-env/view/bin:$PATH"
fi

# Verify required tools
if ! command -v bundle >/dev/null 2>&1; then
  echo "Error: bundler (bundle) not found. Run 'just setup' first." >&2
  exit 1
fi

# Prefer external executables for diagram backends when available
PLANTUML="$(command -v plantuml || true)"
DOTBIN="$(command -v dot || true)"
EXTRA_OPTS=()
if [ -n "${PLANTUML:-}" ]; then
  EXTRA_OPTS+=(-a "plantuml-executable=${PLANTUML}")
  EXTRA_OPTS+=(-a "plantuml-exec-mode=executable")
fi
if [ -n "${DOTBIN:-}" ]; then
  EXTRA_OPTS+=(-a "graphvizdot=${DOTBIN}")
fi

# Build PDF from docs/index.adoc with base dir set to docs
bundle exec asciidoctor-pdf \
  -r asciidoctor-diagram \
  -B docs \
  -D build/pdf \
  -a pdf-theme=default-with-fallback-font \
  -a icons=font \
  -a source-highlighter=rouge \
  -a sectnums \
  -a experimental \
  -a diagram-on-error=warn \
  -a "diagram-cachedir=.asciidoctor/diagram-cache" \
  "${EXTRA_OPTS[@]}" \
  docs/index.adoc

echo "PDF built at build/pdf/index.pdf"