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

# Resolve to absolute paths so -B and -D don't interact unexpectedly
# (relative -D is resolved from -B, causing path doubling like docs/docs/build/)
ABS_DOCS_DIR="$(cd "$DOCS_DIR" && pwd)"
ABS_BUILD_DIR="$(cd "$BUILD_DIR" && pwd)"

# Copy static images (plots, manually placed) into build output
# so both static image:: refs and generated diagrams live under $BUILD_DIR/images/
if [ -d "$ABS_DOCS_DIR/images" ]; then
  cp -a "$ABS_DOCS_DIR/images/." "$ABS_BUILD_DIR/images/"
fi

# Load machine-specific configuration if present (external tool paths)
RUBY_EXTERNAL_PREFIX=""
OPENJDK_EXTERNAL_PREFIX=""
GRAPHVIZ_EXTERNAL_PREFIX=""
PLANTUML_EXTERNAL_PREFIX=""
TEXLIVE_EXTERNAL_PREFIX=""
PDF2SVG_EXTERNAL_PREFIX=""
if [ -f ".project-config" ]; then
  # shellcheck disable=SC1091
  source ./.project-config
fi

# __MISE_START__
# Activate mise environment for Ruby
if [ -f "mise.toml" ] && command -v mise >/dev/null 2>&1; then
  eval "$(mise activate bash)"
fi
# __MISE_END__

# __SPACK_START__
# Activate Spack environment if available
if [ -f ".spack-activate.sh" ]; then
  # shellcheck disable=SC1091
  source ./.spack-activate.sh
fi
# __SPACK_END__

# Build PATH from external prefixes
EXTRA_PATH=""
# Add external tool paths to PATH
for _pfx in "$RUBY_EXTERNAL_PREFIX" "$OPENJDK_EXTERNAL_PREFIX" "$GRAPHVIZ_EXTERNAL_PREFIX" \
            "$PLANTUML_EXTERNAL_PREFIX" "$TEXLIVE_EXTERNAL_PREFIX" "$PDF2SVG_EXTERNAL_PREFIX"; do
  if [ -n "$_pfx" ] && [ -d "$_pfx/bin" ]; then
    EXTRA_PATH="$_pfx/bin:$EXTRA_PATH"
  fi
done
# __SPACK_START__
# Add Spack view to PATH (for non-external packages)
if [ -d ".spack-env/view/bin" ]; then
  EXTRA_PATH="$(pwd)/.spack-env/view/bin:$EXTRA_PATH"
fi
# __SPACK_END__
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

# __SPACK_START__
# Set LD_LIBRARY_PATH to include Spack view's lib directories
if [ -d ".spack-env/view/lib" ]; then
  _spack_lib="$(pwd)/.spack-env/view/lib"
  export LD_LIBRARY_PATH="${_spack_lib}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
if [ -d ".spack-env/view/lib64" ]; then
  _spack_lib64="$(pwd)/.spack-env/view/lib64"
  export LD_LIBRARY_PATH="${_spack_lib64}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
# __SPACK_END__

# Add Brew lib to LD_LIBRARY_PATH for native extensions
# (mathematical gem links against brew's pango, cairo, etc.)
# Derive brew prefix from any Cellar-based external prefix.
_brew_prefix=""
for _pfx in "$RUBY_EXTERNAL_PREFIX" "$OPENJDK_EXTERNAL_PREFIX" "$GRAPHVIZ_EXTERNAL_PREFIX" \
            "$PLANTUML_EXTERNAL_PREFIX" "$TEXLIVE_EXTERNAL_PREFIX" "$PDF2SVG_EXTERNAL_PREFIX"; do
  if [[ "$_pfx" == */Cellar/* ]]; then
    _brew_prefix="${_pfx%%/Cellar/*}"
    break
  fi
done
# Fallback: detect brew prefix from USE_BREW flag or brew command
if [ -z "$_brew_prefix" ] && [[ "${USE_BREW:-}" == "true" ]]; then
  if command -v brew >/dev/null 2>&1; then
    _brew_prefix="$(brew --prefix)"
  else
    for _bp in /home/linuxbrew/.linuxbrew /opt/homebrew /usr/local; do
      if [ -x "$_bp/bin/brew" ]; then
        _brew_prefix="$_bp"
        break
      fi
    done
  fi
fi
if [ -n "$_brew_prefix" ] && [ -d "$_brew_prefix/lib" ]; then
  export PATH="$_brew_prefix/bin:$PATH"
  export LD_LIBRARY_PATH="${_brew_prefix}/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi

# Re-add Ruby external prefix to PATH AFTER brew prefix.
# This ensures that the mise-installed Ruby takes priority over Homebrew's ruby,
# matching the behaviour of bundle-install which also adds RUBY_EXTERNAL_PREFIX
# last (i.e. first in PATH).  Both scripts must use the SAME Ruby because native
# extensions are compiled into a version-specific directory
# (e.g. extensions/x86_64-linux/4.0.0-static/ for mise vs 4.0.0/ for brew) and
# a mismatch causes "missing extensions" errors from Bundler.
if [ -n "$RUBY_EXTERNAL_PREFIX" ] && [ -d "$RUBY_EXTERNAL_PREFIX/bin" ]; then
  export PATH="$RUBY_EXTERNAL_PREFIX/bin:$PATH"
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
PDFLATEX="$(command -v pdflatex || true)"
PDF2SVG="$(command -v pdf2svg || true)"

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
{% if cookiecutter._enable_math == 'y' %}
    -r asciidoctor-mathematical
{% endif %}
{% raw %}
    -B "$ABS_DOCS_DIR"
    -D "$ABS_BUILD_DIR"
    -o "${base_name}.html"
    -a icons=font
    -a source-highlighter=rouge
    -a toc=left
    -a sectnums
    -a experimental
    -a imagesoutdir="$ABS_BUILD_DIR/images"
    -a "diagram-cachedir=.asciidoctor/diagram-cache"
    -a diagram-on-error=warn
{% endraw %}
{% if cookiecutter._enable_math == 'y' %}
    -a stem
    -a mathematical-format=svg
{% endif %}
{% if cookiecutter._enable_tikz == 'y' %}
    -a tikz-format=svg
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
  if [ -n "${PDFLATEX:-}" ]; then
    CMD_ARGS+=(-a "pdflatex=${PDFLATEX}")
  fi
  if [ -n "${PDF2SVG:-}" ]; then
    CMD_ARGS+=(-a "pdf2svg=${PDF2SVG}")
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

