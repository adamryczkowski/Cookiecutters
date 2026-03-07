#!/usr/bin/env bash
# Setup script for {{ cookiecutter.project_title }} (AsciiDoc docs)
# - Installs tool dependencies
# - Ensures Bundler is present
# - Configures Bundler to install gems into vendor/bundle
# - Installs Gemfile dependencies
set -euo pipefail
# Avoid unbound PROMPT_COMMAND under -u in some environments
PROMPT_COMMAND="${PROMPT_COMMAND-}"
{% if cookiecutter._need_spack == 'y' %}
# Bootstrap Spack and install tools if spack.yaml exists
if [ -f "spack.yaml" ]; then
  bash ./scripts/spack-ensure.sh
  if [ -f ".spack-activate.sh" ]; then
    # shellcheck disable=SC1091
    source ./.spack-activate.sh
  fi
fi

# Ensure Spack view is on PATH
if [ -d ".spack-env/view/bin" ]; then
  _spack_bin="$(pwd)/.spack-env/view/bin"
  export PATH="${_spack_bin}:$PATH"
fi
{% endif %}
{% if cookiecutter._need_mise == 'y' %}
# Activate mise environment for Ruby
if [ -f "mise.toml" ] && command -v mise >/dev/null 2>&1; then
  eval "$(mise activate bash)"
fi
{% endif %}
# Check Ruby availability
if ! command -v ruby >/dev/null 2>&1; then
  echo "Error: Ruby is not available. Install Ruby and ensure it is on PATH." >&2
  exit 1
fi

echo "Using Ruby: $(ruby --version)"

# Verify Java is available (needed for PlantUML)
if command -v java >/dev/null 2>&1; then
  echo "Using Java: $(java -version 2>&1 | head -1)"
else
  echo "Warning: Java not found. PlantUML diagrams may not work." >&2
fi

# Verify Graphviz dot is available
if command -v dot >/dev/null 2>&1; then
  echo "Using Graphviz: $(dot -V 2>&1)"
else
  echo "Warning: Graphviz 'dot' not found. Graphviz diagrams may not work." >&2
fi

# Ensure Bundler is installed
if ! command -v bundle >/dev/null 2>&1; then
  echo "Installing bundler gem..."
  if ! gem install --user-install bundler; then
    gem install bundler
  fi
  # Ensure Gem.bindir is on PATH for this shell
  if command -v ruby >/dev/null 2>&1; then
    BINDIR="$(ruby -e 'require %q[rubygems]; print Gem.bindir' 2>/dev/null || true)"
    [ -n "${BINDIR:-}" ] && export PATH="${BINDIR}:${PATH}"
  fi
fi

# Configure Bundler to use a project-local path
bundle config set --local path 'vendor/bundle'

# Install Gemfile dependencies
bundle install

echo "Setup complete. You can now run:"
echo "  just build        # builds PDF (default) and HTML"
echo "  just serve        # serves build/html locally"
