{%- raw -%}#!/usr/bin/env bash
set -euo pipefail

# test-package.sh - Build artifact smoke test for DEB installation
# Invoked by `just test-package`. Expects .deb under dist/.
#
# What it verifies:
# - DEB package was produced by CPack (via `just package`)
# - Package filename embeds the CMake project VERSION
# - Package metadata Version matches project VERSION (ignoring debian revision)
# - Files install into a clean staged root (dpkg-deb -x)
# - Installed CLI runs and produces expected output
# - CLI can be executed via PATH when staged prefix/bin is prepended
#
# References:
# - Just manual: https://just.systems/man/en/
# - CPack DEB generator: https://cmake.org/cmake/help/latest/cpack_gen/deb.html
# - CMake GNUInstallDirs: https://cmake.org/cmake/help/latest/module/GNUInstallDirs.html
# - Mise + Docker cookbook (optional clean container workflow): https://mise.jdx.dev/mise-cookbook/docker.html

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
project_root="${script_dir%/scripts}"
cd "${project_root}"

# Activate mise to use pinned toolchain/shims without modifying the system
if command -v mise >/dev/null 2>&1; then
  eval "$(mise activate bash)"
fi
export PATH="${HOME}/.local/bin:${PATH}"

# Ensure a package exists (the just recipe should have built it)
shopt -s nullglob
debs=(dist/*.deb)
if [ "${#debs[@]}" -eq 0 ]; then
  echo "No package found in dist/. Run 'just package' first." >&2
  exit 1
fi
deb="$(
  find dist -maxdepth 1 -type f -name '*.deb' -printf '%T@ %p\n' \
  | sort -nr | head -n1 | cut -d' ' -f2-
)"
base="$(basename "$deb")"

# Extract expected version from CMakeLists.txt (project(... VERSION X.Y.Z ...))
expected_version="$(awk '
  $0 ~ /project\(/, $0 ~ /\)/ {
    for (i=1; i<=NF; i++) {
      if ($i == "VERSION") { print $(i+1); exit }
    }
  }' CMakeLists.txt)"
if [ -z "${expected_version}" ]; then
  echo "Failed to extract VERSION from CMakeLists.txt" >&2
  exit 2
fi

# Verify filename includes the version (allow optional debian revision separator)
if [[ "$base" != *"_${expected_version}_"* && "$base" != *"_${expected_version}-"* ]]; then
  echo "Package filename does not include expected version ${expected_version}: ${base}" >&2
  exit 3
fi

# Verify DEB metadata Version matches expected (ignore debian revision suffix)
deb_version="$(dpkg-deb --field "$deb" Version || true)"
if [ -z "${deb_version}" ]; then
  echo "Failed to read Version field from ${base}" >&2
  exit 4
fi
deb_version_base="${deb_version%%-*}"
if [ "${deb_version_base}" != "${expected_version}" ]; then
  echo "Version mismatch: DEB=${deb_version} (base=${deb_version_base}) != PROJECT=${expected_version}" >&2
  exit 5
fi

# Extract into a clean temporary root (simulates install into empty prefix)
root="$(mktemp -d)"
trap 'rm -rf "$root"' EXIT
dpkg-deb -x "$deb" "$root"

# Determine installed executable name from first add_executable(...) in CMakeLists.txt
exe_name="$(sed -n 's/.*add_executable([[:space:]]*\([^ )]*\).*/\1/p' CMakeLists.txt | head -n1)"
if [ -z "${exe_name}" ]; then
  echo "Failed to detect executable name from CMakeLists.txt" >&2
  exit 6
fi

bin_path="${root}/usr/local/bin/${exe_name}"
if [ ! -x "${bin_path}" ]; then
  echo "Installed binary not found or not executable: ${bin_path}" >&2
  echo "Contents under extracted root:" >&2
  find "${root}" -maxdepth 3 -type f -printf '%p\n' >&2 || true
  exit 7
fi

# Run the binary from the staged prefix and validate basic output
out="$("${bin_path}")"
echo "${out}"
grep -q 'Sum(2,3)=5' <<<"${out}" || { echo "Output missing Sum(2,3)=5" >&2; exit 8; }
grep -q 'Hello, World!' <<<"${out}" || { echo "Output missing Hello, World!" >&2; exit 9; }

# Also verify running via PATH from the staged prefix works
PATH="${root}/usr/local/bin:${PATH}" "${exe_name}" >/dev/null 2>&1 || { echo "Running via PATH failed" >&2; exit 10; }

echo "test-package: success"
{% endraw %}