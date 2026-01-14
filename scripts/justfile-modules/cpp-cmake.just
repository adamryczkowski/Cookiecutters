# C++/CMake project recipes
# This module provides recipes for CMake/Conan-based C++ projects

# Ensure C++ build tools are available
[private]
ensure-cpp-tools: install-pipx
    #!/usr/bin/env bash
    set -euo pipefail
    export PATH="$HOME/.local/bin:${PATH}"
    command -v conan >/dev/null 2>&1 || pipx install conan
    command -v prek >/dev/null 2>&1 || pipx install prek
    command -v gcovr >/dev/null 2>&1 || pipx install gcovr || true

# CMake configure with Conan toolchain; compiler: gcc|llvm, build_type: debug|release
[private]
cmake-configure build_type="debug" compiler="gcc":
    #!/usr/bin/env bash
    set -euo pipefail

    # Source Spack environment to get compilers in PATH
    if [ -f ".spack-activate.sh" ]; then
      # shellcheck disable=SC1091
      source .spack-activate.sh
    fi

    bt_raw="{{ build_type }}"
    comp="{{ compiler }}"
    # Normalize support for both positional and named arguments
    case "$bt_raw" in build_type=*) bt_raw="${bt_raw#build_type=}";; esac
    case "$comp" in compiler=*) comp="${comp#compiler=}";; esac
    bt="$(tr '[:lower:]' '[:upper:]' <<<"${bt_raw:0:1}")${bt_raw:1}"

    case "$comp" in
      gcc)
        CC="${CC:-gcc}"; CXX="${CXX:-g++}"
        ;;
      clang|llvm)
        CC="${CC:-clang}"; CXX="${CXX:-clang++}"
        ;;
      *)
        echo "Unsupported compiler: $comp (expected gcc or llvm/clang)" >&2; exit 1;;
    esac
    export CC CXX

    build_dir="build/${comp}/${bt}"
    mkdir -p "${build_dir}"

    export PATH="${HOME}/.local/bin:${PATH}"
    command -v conan >/dev/null 2>&1 || (echo "conan missing; run 'just setup'" >&2; exit 1)
    conan profile detect --force || true
    conan install . --output-folder="${build_dir}" --build=missing -s build_type="${bt}" -s compiler.cppstd=23 || {
      echo "Warning: conan install failed; proceeding without toolchain file" >&2
    }

    gen_opts=()
    if command -v ninja >/dev/null 2>&1; then gen_opts+=(-G "Ninja"); else gen_opts+=(-G "Unix Makefiles"); fi

    tc_opt=()
    # Locate Conan toolchain file produced by CMakeToolchain + cmake_layout
    if [ -f "${build_dir}/build/${bt}/generators/conan_toolchain.cmake" ]; then
      toolchain_file="${build_dir}/build/${bt}/generators/conan_toolchain.cmake"
    elif [ -f "${build_dir}/generators/conan_toolchain.cmake" ]; then
      toolchain_file="${build_dir}/generators/conan_toolchain.cmake"
    else
      toolchain_file="$(fd -a 'conan_toolchain.cmake' "${build_dir}" | head -n1 || true)"
    fi
    if [ -n "${toolchain_file:-}" ] && [ -f "${toolchain_file}" ]; then
      tc_opt+=(-DCMAKE_TOOLCHAIN_FILE="${toolchain_file}")
    else
      echo "Warning: conan toolchain file not found under ${build_dir}" >&2
    fi

    cmake -S . -B "${build_dir}" \
      "${gen_opts[@]}" \
      -DCMAKE_BUILD_TYPE="${bt}" \
      -DCMAKE_EXPORT_COMPILE_COMMANDS=ON \
      -DCMAKE_CXX_STANDARD=23 \
      -DCMAKE_C_COMPILER="${CC}" \
      -DCMAKE_CXX_COMPILER="${CXX}" \
      "${tc_opt[@]}"

    [ -f "${build_dir}/compile_commands.json" ] && ln -sf "${build_dir}/compile_commands.json" compile_commands.json

# Build a specific compiler/config (compiler: gcc|llvm, build_type: debug|release)
build-cpp compiler="gcc" build_type="debug": (cmake-configure build_type compiler)
    #!/usr/bin/env bash
    bt_raw="{{ build_type }}"
    bt="$(tr '[:lower:]' '[:upper:]' <<<"${bt_raw:0:1}")${bt_raw:1}"
    cmake --build "build/{{ compiler }}/${bt}" -j"$(nproc 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)"

# Run unit tests for a given tuple (uses ctest in the build dir)
test-one-cpp compiler="gcc" build_type="debug": (build-cpp compiler build_type)
    #!/usr/bin/env bash
    bt_raw="{{ build_type }}"
    bt="$(tr '[:lower:]' '[:upper:]' <<<"${bt_raw:0:1}")${bt_raw:1}"
    ctest --test-dir "build/{{ compiler }}/${bt}" --output-on-failure -j"$(nproc 2>/dev/null || echo 1)"

# Run formatting hooks for C++ projects
format-cpp: ensure-cpp-tools
    #!/usr/bin/env bash
    export PATH="${HOME}/.local/bin:${PATH}"

    run_fmt() {
      local hook_id="$1"
      local extra_args="${2:-}"
      echo "Running $hook_id..."
      local output
      output=$(prek run "$hook_id" --all-files $extra_args 2>&1) || true
      if echo "$output" | grep -q "No hook with id"; then
        return 0
      fi
      if echo "$output" | grep -qE "(Fixing|Fixed|files were modified)"; then
        echo "$output" | grep -E "^Fixing" | head -20 || true
      fi
    }

    echo "==> Running formatting hooks"
    run_fmt end-of-file-fixer
    run_fmt trailing-whitespace
    run_fmt mixed-line-ending
    run_fmt fix-byte-order-marker
    run_fmt yamlfix
    run_fmt shfmt
    run_fmt format-justfiles
    run_fmt cmake-format
    run_fmt clang-format
    run_fmt dockerfmt
    run_fmt codespell
    run_fmt typos
    run_fmt tidy-gitignore
    echo "==> Formatting complete"

# Validate via prek for C++ projects
validate-cpp: format-cpp
    #!/usr/bin/env bash
    export PATH="${HOME}/.local/bin:${PATH}"
    echo "==> Running all prek hooks"
    prek run --all-files

# Clean C++ build artifacts
clean-cpp:
    #!/usr/bin/env bash
    rm -rf build dist compile_commands.json 2>/dev/null || true
    find . -type d -name ".cache" -prune -exec rm -rf {} + 2>/dev/null || true
