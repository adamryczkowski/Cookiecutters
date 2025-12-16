#!/usr/bin/env bash
# Setup script for {{ cookiecutter.project_title }} (AsciiDoc docs)
# - Activates mise toolchain if available
# - Ensures Bundler is present
# - Configures Bundler to install gems into vendor/bundle
# - Installs Gemfile dependencies
set -euo pipefail
# Avoid unbound PROMPT_COMMAND under -u in some environments
PROMPT_COMMAND="${PROMPT_COMMAND-}"

# Activate mise if present
if command -v mise >/dev/null 2>&1; then
  eval "$(mise activate bash)"
  # Trust local mise config to avoid interactive prompt/errors
  mise trust -y . || true
  # Attempt to install declared tools
  mise plugins install -a || true
  # Ensure diagram backends are present explicitly (fast-fail if plugin exists)
  mise install plantuml graphviz || true
  # Install remaining pinned tools from mise.toml
  mise install || true
else
  echo "Warning: 'mise' not found on PATH. Ensure Ruby and optional tools (Java, Graphviz, PlantUML) are installed." >&2
fi

# Use mise exec to ensure ruby/gem/bundle come from the activated toolchain
MISE_EXEC="mise exec --"

# Check Ruby availability
if ! command -v ruby >/dev/null 2>&1; then
  echo "Error: Ruby is not available. Install via mise (recommended) or your OS, then re-run." >&2
  exit 1
fi

# Ensure Bundler is installed (via mise ruby)
if ! ${MISE_EXEC} bundle -v >/dev/null 2>&1; then
  echo "Installing bundler gem (user-local) into mise ruby..."
  if ! ${MISE_EXEC} gem install --user-install bundler; then
    ${MISE_EXEC} gem install bundler
  fi
  # Ensure Gem.bindir for mise ruby is on PATH so `bundle` is found
  BINDIR="$(${MISE_EXEC} ruby -e 'require %q[rubygems]; print Gem.bindir' 2>/dev/null || true)"
  [ -n "${BINDIR:-}" ] && export PATH="${BINDIR}:${PATH}"
fi

# Configure Bundler to use a project-local path
${MISE_EXEC} bundle config set --local path 'vendor/bundle'

# Install Gemfile dependencies
${MISE_EXEC} bundle install

echo "Setup complete. You can now run:"
echo "  just build        # builds PDF (default) and HTML"
echo "  just serve        # serves build/html locally"