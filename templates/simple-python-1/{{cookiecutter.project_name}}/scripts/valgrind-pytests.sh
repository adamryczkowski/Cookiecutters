{% raw %}
#!/usr/bin/env bash
set -euo pipefail

# valgrind-pytests.sh - Run pytest under Valgrind Memcheck for this Poetry project.
# This script:
#  - Ensures valgrind is available
#  - Retrieves CPython's official suppression file (cached locally)
#  - Runs pytest under valgrind against Poetry's virtualenv Python
#  - Fails on memcheck errors using --error-exitcode
#
# References:
#  - CPython README.valgrind: https://github.com/python/cpython/blob/main/Misc/README.valgrind
#  - CPython suppressions: https://github.com/python/cpython/blob/main/Misc/valgrind-python.supp
#  - Python env var PYTHONMALLOC: https://docs.python.org/3/using/cmdline.html#envvar-PYTHONMALLOC
#  - Valgrind manual: https://valgrind.org/docs/manual/manual.html

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." >/dev/null 2>&1 && pwd)"
tools_dir="${project_root}/.tools"
supp="${tools_dir}/valgrind-python.supp"
log_dir="${project_root}/.valgrind"
mkdir -p "${tools_dir}" "${log_dir}"

if ! command -v valgrind >/dev/null 2>&1; then
  echo "valgrind not found. Install it, e.g., sudo apt install -y valgrind" >&2
  exit 127
fi

# Ensure Poetry is available and environment is installed
if ! command -v poetry >/dev/null 2>&1; then
  echo "poetry not found on PATH. Run 'just install-poetry' or install Poetry." >&2
  exit 127
fi

# Fetch suppression file if missing or empty
if [ ! -s "${supp}" ]; then
  echo "Fetching CPython valgrind suppressions into ${supp} ..."
  url="https://github.com/python/cpython/raw/refs/heads/main/Misc/valgrind-python.supp"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "${url}" -o "${supp}"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "${supp}" "${url}"
  else
    echo "Neither curl nor wget is available. Please download ${url} to ${supp}" >&2
    exit 127
  fi
fi

# Determine the interpreter used by Poetry
venv_py="$(poetry run python - <<'PY'
import sys; print(sys.executable)
PY
)"
if [ -z "${venv_py}" ] || [ ! -x "${venv_py}" ]; then
  echo "Failed to discover Poetry's venv Python executable." >&2
  exit 2
fi

# Prepare pytest arguments
pytest_args=("$@")
if [ "${#pytest_args[@]}" -eq 0 ]; then
  pytest_args=(-q)
fi

# Use libc malloc to make Valgrind more effective (see README.valgrind)
export PYTHONMALLOC=malloc
# Prevent interactive prompts
export PIP_DISABLE_PIP_VERSION_CHECK=1

ts="$(date +%Y%m%d-%H%M%S)"
log_file="${log_dir}/pytest-memcheck-${ts}.log"

echo "Running Valgrind Memcheck on: ${venv_py} -m pytest ${pytest_args[*]}"
echo "Log: ${log_file}"

set +e
valgrind \
  --tool=memcheck \
  --leak-check=full \
  --show-leak-kinds=all \
  --errors-for-leak-kinds=definite \
  --error-exitcode=99 \
  --track-origins=yes \
  --suppressions="${supp}" \
  "${venv_py}" -m pytest "${pytest_args[@]}" 2>&1 | tee "${log_file}"
status="${PIPESTATUS[0]}"
set -e

if [ "${status}" -eq 99 ]; then
  echo "Valgrind detected memory errors. See ${log_file}" >&2
  exit 99
fi

if [ "${status}" -ne 0 ]; then
  echo "pytest exited with status ${status}. See ${log_file}" >&2
  exit "${status}"
fi

echo "Valgrind run completed successfully. Report: ${log_file}"
{% endraw %}