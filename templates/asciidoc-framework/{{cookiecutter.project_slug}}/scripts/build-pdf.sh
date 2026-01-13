#!/usr/bin/env bash
# Build PDF documentation for {{ cookiecutter.project_title }}
# - Uses offline diagrams via asciidoctor-diagram
# - Outputs to build/pdf
set -euo pipefail
# Avoid unbound PROMPT_COMMAND under -u in some environments
PROMPT_COMMAND="${PROMPT_COMMAND-}"

# Ensure output and cache directories exist
mkdir -p build/pdf .asciidoctor/diagram-cache docs/images

# Load machine-specific configuration if present (external tool paths)
RUBY_EXTERNAL_PREFIX=""
OPENJDK_EXTERNAL_PREFIX=""
GRAPHVIZ_EXTERNAL_PREFIX=""
PLANTUML_EXTERNAL_PREFIX=""
if [ -f ".project-config" ]; then
  # shellcheck disable=SC1091
  source ./.project-config
fi

# Activate Spack environment if available (for ruby/java/graphviz/plantuml)
if [ -f ".spack-activate.sh" ]; then
  # shellcheck disable=SC1091
  source ./.spack-activate.sh
fi

# Build PATH from external prefixes and Spack view
EXTRA_PATH=""
# Add external tool paths to PATH (external packages are not symlinked into Spack view)
if [ -n "$RUBY_EXTERNAL_PREFIX" ] && [ -d "$RUBY_EXTERNAL_PREFIX/bin" ]; then
  EXTRA_PATH="$RUBY_EXTERNAL_PREFIX/bin:$EXTRA_PATH"
fi
if [ -n "$OPENJDK_EXTERNAL_PREFIX" ] && [ -d "$OPENJDK_EXTERNAL_PREFIX/bin" ]; then
  EXTRA_PATH="$OPENJDK_EXTERNAL_PREFIX/bin:$EXTRA_PATH"
fi
if [ -n "$GRAPHVIZ_EXTERNAL_PREFIX" ] && [ -d "$GRAPHVIZ_EXTERNAL_PREFIX/bin" ]; then
  EXTRA_PATH="$GRAPHVIZ_EXTERNAL_PREFIX/bin:$EXTRA_PATH"
fi
if [ -n "$PLANTUML_EXTERNAL_PREFIX" ] && [ -d "$PLANTUML_EXTERNAL_PREFIX/bin" ]; then
  EXTRA_PATH="$PLANTUML_EXTERNAL_PREFIX/bin:$EXTRA_PATH"
fi
# Add Spack view to PATH (for non-external packages)
if [ -d ".spack-env/view/bin" ]; then
  EXTRA_PATH="$(pwd)/.spack-env/view/bin:$EXTRA_PATH"
fi
if [ -n "$EXTRA_PATH" ]; then
  export PATH="$EXTRA_PATH$PATH"
fi

# Also add user gem bindir to PATH (for bundler and other user-installed gems)
if command -v ruby >/dev/null 2>&1; then
  USER_GEM_BINDIR="$(ruby -e 'require %q[rubygems]; print Gem.user_dir' 2>/dev/null || true)/bin"
  if [ -n "${USER_GEM_BINDIR:-}" ] && [ -d "$USER_GEM_BINDIR" ]; then
    export PATH="$USER_GEM_BINDIR:$PATH"
  fi
fi

# Set LD_LIBRARY_PATH to include Spack view's lib directories
# This is needed for gems with native extensions that link against Spack-provided libraries
# (e.g., mathematical gem needs libjpeg from libjpeg-turbo)
if [ -d ".spack-env/view/lib" ]; then
  _spack_lib="$(pwd)/.spack-env/view/lib"
  export LD_LIBRARY_PATH="${_spack_lib}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
if [ -d ".spack-env/view/lib64" ]; then
  _spack_lib64="$(pwd)/.spack-env/view/lib64"
  export LD_LIBRARY_PATH="${_spack_lib64}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi

# Debug: Show which Ruby is being used
echo "Using Ruby: $(command -v ruby) ($(ruby --version))"

# Ensure we use bundler from the same Ruby that installed the gems
# This is critical because gems with native extensions are Ruby-version-specific
BUNDLE_CMD=""
if command -v ruby >/dev/null 2>&1; then
  # Try to find bundle in the same location as ruby
  RUBY_BIN_DIR="$(dirname "$(command -v ruby)")"
  if [[ -x "$RUBY_BIN_DIR/bundle" ]]; then
    BUNDLE_CMD="$RUBY_BIN_DIR/bundle"
  fi
fi

# Fallback to bundle in PATH if not found alongside ruby
if [[ -z "$BUNDLE_CMD" ]]; then
  if command -v bundle >/dev/null 2>&1; then
    BUNDLE_CMD="$(command -v bundle)"
  else
    echo "Error: bundler (bundle) not found. Run 'just setup' first." >&2
    exit 1
  fi
fi

echo "Using bundle: $BUNDLE_CMD"

# Verify asciidoctor-pdf is available in the bundle
if ! "$BUNDLE_CMD" exec asciidoctor-pdf --version >/dev/null 2>&1; then
  echo "Error: asciidoctor-pdf not found in bundle. Run 'just setup' first." >&2
  echo "Checking bundle contents..."
  "$BUNDLE_CMD" list | grep -i asciidoctor || true
  exit 1
fi

# Prefer external executables for diagram backends when available
PLANTUML="$(command -v plantuml || true)"
DOTBIN="$(command -v dot || true)"

# Build the command arguments array
# Note: We build the full command to avoid issues with empty arrays in bash
CMD_ARGS=(
  -r asciidoctor-diagram
{% if cookiecutter.enable_math == 'y' %}
  -r asciidoctor-mathematical
{% endif %}
  -B docs
  -D build/pdf
  -a pdf-theme=default-with-fallback-font
  -a icons=font
  -a source-highlighter=rouge
  -a sectnums
  -a experimental
  -a diagram-on-error=warn
  -a "diagram-cachedir=.asciidoctor/diagram-cache"
  -a imagesdir=images
{% if cookiecutter.enable_math == 'y' %}
  -a stem
  -a mathematical-format=svg
{% endif %}
)

# Add optional diagram backend paths
if [ -n "${PLANTUML:-}" ]; then
  CMD_ARGS+=(-a "plantuml-executable=${PLANTUML}")
  CMD_ARGS+=(-a "plantuml-exec-mode=executable")
fi
if [ -n "${DOTBIN:-}" ]; then
  CMD_ARGS+=(-a "graphvizdot=${DOTBIN}")
fi

# Add the input file
CMD_ARGS+=(docs/index.adoc)

# Debug: Show the command being run
echo "Running: $BUNDLE_CMD exec asciidoctor-pdf ${CMD_ARGS[*]}"

# Build PDF from docs/index.adoc with base dir set to docs
"$BUNDLE_CMD" exec asciidoctor-pdf "${CMD_ARGS[@]}"

echo "PDF built at build/pdf/index.pdf"
