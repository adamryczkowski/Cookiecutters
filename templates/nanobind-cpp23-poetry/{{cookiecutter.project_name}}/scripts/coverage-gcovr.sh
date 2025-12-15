#!/usr/bin/env bash
# Generate combined coverage from pytest exercising the nanobind C++ extension:
# - Builds the extension with GCC coverage flags via scikit-build-core (CMAKE_ARGS)
# - Runs pytest to produce .gcda/.gcno
# - Aggregates C++ line coverage using gcovr (XML, HTML, and text summary)
# Prereqs: poetry env, gcovr installed (just ensure-tools), GCC toolchain.

set -Eeuo pipefail

# Ensure we are in project root
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# Make sure gcovr is available
if ! command -v gcovr &>/dev/null; then
  echo "gcovr is not installed. Run: just ensure-tools" >&2
  exit 1
fi

# Clean prior coverage outputs
rm -rf coverage coverage-html build/coverage || true
mkdir -p coverage

# Build the extension in editable mode with coverage enabled in CMake subprojects
# Use environment CMAKE_ARGS to avoid complex quoting in CLI flags
export CMAKE_ARGS="-DENABLE_COVERAGE=ON"
poetry run pip install --no-build-isolation -Ceditable.rebuild=true -e .

# Run tests to generate coverage artifacts
poetry run pytest -q

# Try to find the scikit-build-core build dir to help gcovr locate artifacts
BUILD_DIR="$(find build -maxdepth 1 -type d -name '*-linux_*' -print -quit 2>/dev/null || true)"
if [[ -z "${BUILD_DIR}" ]]; then
  BUILD_DIR="build"
fi

# Aggregate C++ coverage (gcovr)
# - Root set to repo root (.)
# - Exclude Python tests, vendored deps, and test sources
# - Emit XML (for CI), HTML with details, and a text summary
gcovr \
  -r . \
  --exclude '(^|/)\.venv/' \
  --exclude '(^|/)tests/python/' \
  --exclude '(^|/)cpp/tests/' \
  --exclude '(^|/)build/.*/_deps/' \
  --exclude '(^|/)site-packages/' \
  --xml coverage/coverage.xml \
  --html-details coverage/index.html \
  --txt coverage/coverage.txt \
  --print-summary

echo
echo "C++ coverage summary (gcovr):"
cat coverage/coverage.txt
echo
echo "Artifacts:"
echo " - XML:    $(realpath coverage/coverage.xml)"
echo " - HTML:   $(realpath coverage/index.html)"
echo " - Text:   $(realpath coverage/coverage.txt)"