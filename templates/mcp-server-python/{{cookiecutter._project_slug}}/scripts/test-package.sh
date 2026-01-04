#!/usr/bin/env bash
# Test package installation and basic functionality
# This script builds the wheel, installs it in a clean venv, and runs smoke tests.

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

echo "==> Building wheel..."
poetry build -f wheel

WHEEL_FILE=$(ls -1t dist/*.whl 2>/dev/null | head -1)
if [ -z "$WHEEL_FILE" ]; then
  echo "ERROR: No wheel file found in dist/"
  exit 1
fi
echo "Built: $WHEEL_FILE"

# Create temporary venv for testing
TEST_VENV=$(mktemp -d)/test-venv
echo "==> Creating test venv at $TEST_VENV..."
python3 -m venv "$TEST_VENV"
source "$TEST_VENV/bin/activate"

echo "==> Installing wheel..."
pip install --quiet "$WHEEL_FILE"

echo "==> Testing import..."
python -c "from {{ cookiecutter.package_name }} import __version__; print(f'Version: {__version__}')"

echo "==> Testing CLI..."
{{ cookiecutter._project_slug }} --version
{{ cookiecutter._project_slug }} info

echo "==> Cleaning up..."
deactivate
rm -rf "$(dirname "$TEST_VENV")"

echo ""
echo "✓ Package test passed!"
