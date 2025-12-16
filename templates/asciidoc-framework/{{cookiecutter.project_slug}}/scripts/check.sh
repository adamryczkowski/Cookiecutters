#!/usr/bin/env bash
# Comprehensive check for {{ cookiecutter.project_title }}
# - Lints sources (pre-commit if configured; otherwise typos/codespell best-effort)
# - Builds HTML and PDF to ensure outputs are healthy
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

# 1) Lint
if [ -f ".pre-commit-config.yaml" ] && command -v pre-commit >/dev/null 2>&1; then
  echo "==> Running pre-commit hooks..."
  pre-commit run --all-files --hook-stage pre-commit
else
  echo "==> Running basic lint (best-effort)..."
  bash ./scripts/lint.sh
fi

# 2) Build outputs (HTML + PDF)
echo "==> Building HTML..."
bash ./scripts/build-html.sh

echo "==> Building PDF..."
bash ./scripts/build-pdf.sh

echo "==> Check completed successfully."