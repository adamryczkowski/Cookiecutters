#!/usr/bin/env bash
# Build HTML documentation for {{ cookiecutter.project_title }}
# - Scans DOCS_DIR (default: docs) for all .adoc files (non-recursive)
# - Outputs to BUILD_DIR (default: docs/build) with .html extension
# - Uses offline diagrams via asciidoctor-diagram
{% raw %}
set -euo pipefail
# Avoid unbound PROMPT_COMMAND under -u in some environments
PROMPT_COMMAND="${PROMPT_COMMAND-}"

# ============================================================================
# Configurable paths (edit these in-code to customize)
# ============================================================================
DOCS_DIR="${DOCS_DIR:-docs}"
BUILD_DIR="${BUILD_DIR:-docs/build}"

# ============================================================================
# Environment setup
# ============================================================================

# Ensure output and cache directories exist
mkdir -p "$BUILD_DIR" "$BUILD_DIR/images" .asciidoctor/diagram-cache

# Load machine-specific configuration if present (external tool paths)
OPENJDK_EXTERNAL_PREFIX=""
GRAPHVIZ_EXTERNAL_PREFIX=""
PLANTUML_EXTERNAL_PREFIX=""
if [ -f ".project-config" ]; then
  # shellcheck disable=SC1091
  source ./.project-config
fi

# Activate mise environment for Ruby (mise has proper OpenSSL support)
if [ -f "mise.toml" ] && command -v mise >/dev/null 2>&1; then
  eval "$(mise activate bash)"
fi

# Activate Spack environment if available (for java/graphviz/plantuml)
if [ -f ".spack-activate.sh" ]; then
  # shellcheck disable=SC1091
  source ./.spack-activate.sh
fi

# Build PATH from external prefixes and Spack view
# NOTE: Ruby is managed by mise (activated above), not Spack externals
EXTRA_PATH=""
# Add external tool paths to PATH (external packages are not symlinked into Spack view)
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

# Prefer external executables for diagram backends when available
PLANTUML="$(command -v plantuml || true)"
DOTBIN="$(command -v dot || true)"

# ============================================================================
# Find all .adoc files in DOCS_DIR (non-recursive)
# ============================================================================
mapfile -t ADOC_FILES < <(find "$DOCS_DIR" -maxdepth 1 -name '*.adoc' -type f | sort)

if [ ${#ADOC_FILES[@]} -eq 0 ]; then
  echo "No .adoc files found in $DOCS_DIR" >&2
  exit 1
fi

echo "Found ${#ADOC_FILES[@]} .adoc file(s) in $DOCS_DIR"

# ============================================================================
# Build each .adoc file
# ============================================================================
for adoc_file in "${ADOC_FILES[@]}"; do
  # Get the base name without extension
  base_name="$(basename "$adoc_file" .adoc)"
  output_file="$BUILD_DIR/${base_name}.html"

  echo "Building: $adoc_file -> $output_file"

  # Build the command arguments array
  CMD_ARGS=(
    -r asciidoctor-diagram
{% endraw %}
{% if cookiecutter.enable_math == 'y' %}
    -r asciidoctor-mathematical
{% endif %}
{% raw %}
    -B "$DOCS_DIR"
    -D "$BUILD_DIR"
    -o "${base_name}.html"
    -a icons=font
    -a source-highlighter=rouge
    -a toc=left
    -a sectnums
    -a experimental
    -a imagesoutdir="$BUILD_DIR/images"
    -a "diagram-cachedir=.asciidoctor/diagram-cache"
    -a diagram-on-error=warn
{% endraw %}
{% if cookiecutter.enable_math == 'y' %}
    -a stem
    -a mathematical-format=svg
{% endif %}
{% raw %}
  )

  # Add optional diagram backend paths
  if [ -n "${PLANTUML:-}" ]; then
    CMD_ARGS+=(-a "plantuml-executable=${PLANTUML}")
    CMD_ARGS+=(-a "plantuml-exec-mode=executable")
  fi
  if [ -n "${DOTBIN:-}" ]; then
    CMD_ARGS+=(-a "graphvizdot=${DOTBIN}")
  fi

  # Add the input file (full path, -B only affects include resolution)
  CMD_ARGS+=("$adoc_file")

  # Build HTML
  "$BUNDLE_CMD" exec asciidoctor "${CMD_ARGS[@]}"

  echo "  -> Built: $output_file"
done

echo ""
echo "HTML build complete. Output in $BUILD_DIR/"
{% endraw %}
