#!/usr/bin/env bash
# Lint script for {{ cookiecutter.project_title }}
# - Runs typos/codespell if available
# - Runs basic pre-commit hooks if configured
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

# Prefer running via pre-commit if config exists and tool is available
if [ -f ".pre-commit-config.yaml" ] && command -v pre-commit >/dev/null 2>&1; then
  echo "Running pre-commit hooks..."
  pre-commit run --all-files --hook-stage pre-commit
  exit 0
fi

# Fallback: try typos or codespell directly (best-effort)
ran_any=0

if command -v typos >/dev/null 2>&1; then
  echo "Running typos..."
  typos --format brief || true
  ran_any=1
fi

if command -v codespell >/dev/null 2>&1; then
  echo "Running codespell..."
  if [ -f "codespell_exceptions.txt" ]; then
    codespell -I codespell_exceptions.txt || true
  else
    codespell || true
  fi
  ran_any=1
fi

if [ "${ran_any}" -eq 0 ]; then
  echo "No lint tools available (pre-commit/typos/codespell). Install pre-commit or typos/codespell to enable linting."
fi