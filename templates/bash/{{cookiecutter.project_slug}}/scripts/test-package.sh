#!/usr/bin/env bash
# Test that the package works correctly
# This script verifies the basic functionality of the project

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "=== Testing {{ cookiecutter.project_name }} ==="

# Test 1: Check that the main script exists and is executable
echo -n "Test 1: Main script exists and is executable... "
if [[ -x "${PROJECT_ROOT}/bin/{{ cookiecutter.project_slug }}" ]]; then
  echo "PASS"
else
  echo "FAIL"
  exit 1
fi

# Test 2: Check that the library file exists
echo -n "Test 2: Library file exists... "
if [[ -f "${PROJECT_ROOT}/lib/common.sh" ]]; then
  echo "PASS"
else
  echo "FAIL"
  exit 1
fi

# Test 3: Run the main script
echo -n "Test 3: Main script runs successfully... "
if "${PROJECT_ROOT}/bin/{{ cookiecutter.project_slug }}" >/dev/null 2>&1; then
  echo "PASS"
else
  echo "FAIL"
  exit 1
fi

# Test 4: Check help output
echo -n "Test 4: Help output works... "
if "${PROJECT_ROOT}/bin/{{ cookiecutter.project_slug }}" --help | grep -q "Usage:"; then
  echo "PASS"
else
  echo "FAIL"
  exit 1
fi

# Test 5: Check version output
echo -n "Test 5: Version output works... "
if "${PROJECT_ROOT}/bin/{{ cookiecutter.project_slug }}" version | grep -q "version"; then
  echo "PASS"
else
  echo "FAIL"
  exit 1
fi

# Test 6: Run bats tests if available
echo -n "Test 6: Bats tests... "
if command -v bats >/dev/null 2>&1; then
  if bats "${PROJECT_ROOT}/tests/"*.bats; then
    echo "PASS"
  else
    echo "FAIL"
    exit 1
  fi
else
  echo "SKIP (bats not installed)"
fi

echo ""
echo "=== All tests passed! ==="
