# {{ cookiecutter.project_name }}

{{ cookiecutter.project_description }}

This template scaffolds a modern C++ project with:
- CMake build system
- Conan 2 dependency management (GoogleTest as test-require)
- Spack for reproducible toolchain provisioning (compilers, CMake, Ninja)
- just task runner with a CI-like matrix (gcc/clang × Debug/Release)
- Pre-commit hooks (formatting, CMake lint/format, matrix check)
- Coverage workflows (llvm-cov for clang, gcovr for gcc)
- Example library, CLI, and unit tests (GoogleTest)

## Layout

- [CMakeLists.txt](CMakeLists.txt:1) — top-level build
- [include/{{cookiecutter.project_slug}}/my_lib.hpp](include/{{cookiecutter.project_slug}}/my_lib.hpp:1) — public headers
- [src/my_lib.cpp](src/my_lib.cpp:1), [src/main.cpp](src/main.cpp:1) — library and CLI
- [tests/](tests/CMakeLists.txt:1) — GoogleTest setup and sample test [test-mock.cpp](tests/test-mock.cpp:1)
- [conanfile.txt](conanfile.txt:1) — Conan 2 manifest (GTest as test requirement)
- [justfile](justfile:1) — tasks: setup, build, test, validate, coverage-report, package, clean, valgrind
- [spack.yaml](spack.yaml:1) — Spack environment manifest for toolchain
- [.pre-commit-config.yaml](.pre-commit-config.yaml:1) — hooks

## Prerequisites

- Git
- A C++ compiler: GCC 14+ or LLVM/Clang 18+ (for C++23 support)
- Python with pipx
- Ninja (optional; the build uses it if present)
- Spack (optional; will be installed automatically by `just setup` if not present)

You can provision tools via:
- [just setup](justfile:1) — installs Spack environment with compiler and build tools

## Quick start

1) Initialize tools and hooks

```bash
just setup
```

2) Configure and build (examples)

```bash
# GCC Debug
just build compiler=gcc build_type=debug

# Clang Release
just build compiler=llvm build_type=release
```

3) Run tests

```bash
# All matrix combos (gcc/clang × Debug/Release)
just test

# One combo
just test-one compiler=gcc build_type=debug
```

4) Generate coverage report (HTML)

```bash
# Auto-detects compiler coverage tooling (llvm-cov or gcovr)
just coverage-report
```

5) Validate (pre-commit hooks + matrix sanity)

```bash
just validate
```

6) Package (.deb via CPack into ./dist)

```bash
just package
```

7) Clean artifacts

```bash
just clean
```

## Conan and CMake

This template uses Conan 2 with the CMakeDeps/CMakeToolchain generators. The [justfile](justfile:1) recipes call:

- conan profile detect
- conan install . —output-folder=build/<compiler>/<type> —build=missing
- cmake -DCMAKE_TOOLCHAIN_FILE=... (when present)

GoogleTest is declared in [conanfile.txt](conanfile.txt:1) under [test_requires]. CMake locates it via:

- [tests/CMakeLists.txt](tests/CMakeLists.txt:1)
- find_package(GTest CONFIG REQUIRED)
- gtest_discover_tests(...)

Note: editors may show a missing header error for <gtest/gtest.h> until `conan install` and CMake configure are performed to provide the toolchain/prefix paths.

## Compilers and matrix

The matrix assumes:
- GCC: CC=gcc, CXX=g++
- LLVM/Clang: CC=clang, CXX=clang++

The recipes normalize build types to Debug/Release and place build trees under:

```
build/<compiler>/<BuildType>
```

Examples:
- build/gcc/Debug
- build/llvm/Release

## Coverage

- Clang: `-fprofile-instr-generate -fcoverage-mapping` with llvm-profdata/llvm-cov
- GCC: `--coverage` with gcovr

Output: `build/coverage/<compiler>/coverage-html/index.html`

References:
- Clang source-based coverage: https://clang.llvm.org/docs/SourceBasedCodeCoverage.html
- gcovr: https://gcovr.com/en/stable/

## Pre-commit

Configured in [.pre-commit-config.yaml](.pre-commit-config.yaml:1):

- clang-format
- cmake-format / cmake-lint
- ripsecrets
- local build matrix check via [just check-built-matrix](justfile:1)

Install hooks:

```bash
just setup
# or individually:
pre-commit install --install-hooks
```

Run hooks on all files:

```bash
pre-commit run --all-files
```

## IDE tips

- After the first successful CMake configure, a compile_commands.json symlink is placed in the repo root for code intelligence.
- If the editor still cannot find includes, ensure `conan install` and CMake configure ran for your active build tree.

## Packaging

CPack is enabled in [CMakeLists.txt](CMakeLists.txt:46). Use:

```bash
just package
```

Artifacts are moved to `./dist`.

## Sanitizers

This template includes ready-to-use dynamic analysis via compiler sanitizers and Valgrind:

- AddressSanitizer + UndefinedBehaviorSanitizer (ASan + UBSan): fast checks for memory errors and undefined behavior.
- ThreadSanitizer (TSan): detects data races in multithreaded code.
- MemorySanitizer (MSan): detects uses of uninitialized memory. Requires all code and dependencies to be instrumented; use manually.
- Valgrind memcheck: comprehensive memory checking without compiler instrumentation.

Run with just:

```bash
# AddressSanitizer + UndefinedBehaviorSanitizer
just asan-ubsan

# ThreadSanitizer (mutually exclusive with ASan/MSan)
just tsan

# MemorySanitizer (requires instrumented dependencies; may fail with prebuilt gtest)
just msan

# Valgrind memcheck (sanitizers disabled)
just valgrind
```

Pre-commit policy:
- A pre-push hook runs the sanitizer suite via `just asan-ubsan`.
- `tsan`, `msan`, and `valgrind` hooks are available as manual pre-commit hooks and can be invoked explicitly.

## Upgrading Dependencies

The project provides recipes to upgrade various dependency categories. You can upgrade all dependencies at once or selectively upgrade specific categories.

### Upgrade all dependencies

To upgrade all project dependencies (Spack environment and pre-commit hooks):

```bash
just upgrade-dependencies
```

### Upgrade individual dependency categories

#### Spack dependencies

Re-concretizes and reinstalls the Spack environment to pick up updates within version constraints. This does not change pinned versions in `spack.yaml`; edit that file manually to upgrade major versions.

```bash
just upgrade-spack-dependencies
```

#### Pre-commit hooks

Updates `.pre-commit-config.yaml` with the newest hook versions (pinned to commit hashes for reproducibility):

```bash
just upgrade-pre-commit-dependencies
```

> **Note:** Upgrading pre-commit hooks may introduce new linting rules that require code changes. Run `just validate` after upgrading to check for any issues.

## License

MIT (see project root).
