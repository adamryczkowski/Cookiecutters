#!/usr/bin/env bash
# Validate AsciiDoc files using asciidoctor
# Used by pre-commit hook; sets up PATH from .project-config
set -euo pipefail

# Load machine-specific configuration if present
RUBY_EXTERNAL_PREFIX=""
USE_BREW="${USE_BREW:-}"
if [ -f ".project-config" ]; then
  # shellcheck disable=SC1091
  source ./.project-config
fi

# Add Ruby external prefix to PATH
if [ -n "$RUBY_EXTERNAL_PREFIX" ] && [ -d "$RUBY_EXTERNAL_PREFIX/bin" ]; then
  export PATH="$RUBY_EXTERNAL_PREFIX/bin:$PATH"
fi

# Detect and add brew prefix to PATH
_brew_prefix=""
if [ -n "$RUBY_EXTERNAL_PREFIX" ] && [[ "$RUBY_EXTERNAL_PREFIX" == */Cellar/* ]]; then
  _brew_prefix="${RUBY_EXTERNAL_PREFIX%%/Cellar/*}"
elif [[ "${USE_BREW:-}" == "true" ]]; then
  for _bp in /home/linuxbrew/.linuxbrew /opt/homebrew /usr/local; do
    if [ -x "$_bp/bin/brew" ]; then
      _brew_prefix="$_bp"
      break
    fi
  done
fi
if [ -n "$_brew_prefix" ] && [ -d "$_brew_prefix/bin" ]; then
  export PATH="$_brew_prefix/bin:$PATH"
fi

# Add user gem bindir to PATH
if command -v ruby >/dev/null 2>&1; then
  USER_GEM_BINDIR="$(ruby -e 'require %q[rubygems]; print Gem.user_dir' 2>/dev/null || true)/bin"
  if [ -n "${USER_GEM_BINDIR:-}" ] && [ -d "$USER_GEM_BINDIR" ]; then
    export PATH="$USER_GEM_BINDIR:$PATH"
  fi
fi

# Run asciidoctor via bundler if available, otherwise directly
if command -v bundle >/dev/null 2>&1 && [ -f Gemfile ]; then
  bundle exec asciidoctor -o /dev/null "$@"
else
  asciidoctor -o /dev/null "$@"
fi
