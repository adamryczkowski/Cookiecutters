# TEMPLATE_FEATURES: nanobind-cpp23-poetry

Date: 2025-12-16

This document enumerates what the nanobind-cpp23-poetry Cookiecutter template provides and how it aligns with conventions established by the C++ and Python templates in this repo.

## What this template provides at a glance

- Python package with a nanobind-backed C++23 extension built via scikit-build-core.
- Dual-entry development:
  - Standalone C++ library with GoogleTest and Conan 2.
  - Python package managed by Poetry 2.x (dev/test tooling, venv).
- Reproducible toolchain provisioning via Spack (Python, GCC, LLVM/Clang, CMake, Ninja, cppcheck, valgrind).
- justfile with common workflows: build, test, coverage (C++ and Python), lint/type-check, CLion helpers.
- Pre-commit pipeline for both C++ and Python sources.
- Cookiecutter variables to control project/package naming, Python version, and compiler/build tool versions.

## Generated project layout (key files)

- Metadata and packaging:
  - [pyproject.toml](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/pyproject.toml:1) — scikit-build-core backend, Poetry metadata, pytest/ruff/pyright config.
  - [CMakeLists.txt](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/CMakeLists.txt:1) — scikit-build entry, FetchContent(nanobind), adds cpp subproject, builds module.
  - [spack.yaml](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/spack.yaml:1) — Spack environment manifest (Python, GCC, LLVM, CMake, Ninja, cppcheck, valgrind).
  - [.pre-commit-config.yaml](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/.pre-commit-config.yaml:1) — hygiene hooks.

- Python package and bindings:
  - [src/{{cookiecutter.package_name}}/__init__.py](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/src/{{cookiecutter.package_name}}/__init__.py:1) — imports C++ extension, exposes API, version.
  - [bindings/module.cpp](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/bindings/module.cpp:1) — nanobind module binding the core C++ library target.

- C++ project:
  - [cpp/CMakeLists.txt](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/cpp/CMakeLists.txt:1) — C++23, warnings-as-errors, sanitizer toggles, coverage toggles, CTest; skips tests under SKBUILD.
  - [cpp/include/mylib/mylib.hpp](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/cpp/include/mylib/mylib.hpp:1), [cpp/src/mylib.cpp](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/cpp/src/mylib.cpp:1) — example API.
  - [cpp/tests/CMakeLists.txt](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/cpp/tests/CMakeLists.txt:1), [cpp/tests/test_mylib.cpp](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/cpp/tests/test_mylib.cpp:1) — GTest setup and sample tests.
  - [conanfile.txt](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/conanfile.txt:1) — Conan 2 manifest (GTest, CMakeDeps/Toolchain, cmake_layout).

- Tests and coverage:
  - [tests/python/test_api.py](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/tests/python/test_api.py:1) — Python API tests.
  - [scripts/coverage-gcovr.sh](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/scripts/coverage-gcovr.sh:1) — GCC/gcovr coverage aggregation for C++ after pytest run.

- Automation and documentation:
  - [justfile](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/justfile:1) — build/test/lint/coverage/CLion helper flows.
  - [scripts/spack-ensure.sh](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/scripts/spack-ensure.sh:1) — Spack bootstrap script (installs Spack if needed, provisions environment).
  - [README.md](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/README.md:1) — quickstart and troubleshooting.
  - [.gitignore](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/.gitignore:1) — ignores for Python/C++ build artefacts, caches, Spack env, and IDE files.

## Parity with existing templates

- C++ parity with simple-cpp23
  - Language and flags: C++23 standard, no extensions, warnings-as-errors in [cpp/CMakeLists.txt](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/cpp/CMakeLists.txt:8).
  - Sanitizers: ASan/UBSan/TSan/MSan toggles in [cpp/CMakeLists.txt](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/cpp/CMakeLists.txt:28).
  - Coverage toggles: Clang and GCC paths in [cpp/CMakeLists.txt](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/cpp/CMakeLists.txt:16).
  - Testing: GTest via Conan and gtest_discover_tests in [cpp/tests/CMakeLists.txt](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/cpp/tests/CMakeLists.txt:23).
  - Tooling: pre-commit hooks include clang-format, cppcheck, cmake-format, yamllint, etc. in [.pre-commit-config.yaml](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/.pre-commit-config.yaml:1).

- Python parity with simple-python-1
  - Poetry-managed project, dev/test groups in [pyproject.toml](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/pyproject.toml:47).
  - Ruff lint/format and Pyright configuration in [pyproject.toml](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/pyproject.toml:69).
  - Pytest config (minversion, testpaths) in [pyproject.toml](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/pyproject.toml:89).
  - Pre-commit hooks for Python quality in [.pre-commit-config.yaml](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/.pre-commit-config.yaml:1).

## Cookiecutter variables

- Defined in [cookiecutter.json](templates/nanobind-cpp23-poetry/cookiecutter.json:1)
  - project_name — human-readable project name (used for project directory).
  - package_name — importable Python package name derived from project_name.
  - project_description — brief description (flows into metadata).
  - author_name, author_email — metadata and README.
  - _python_version — default 3.12; affects spack.yaml and Poetry configuration (private, not prompted).
  - _gcc_version — default 15; minimum GCC version for C++23 support (private, not prompted).
  - _llvm_version — default 21; minimum LLVM/Clang version for C++23 support (private, not prompted).
  - _cmake_version — default 4.2; minimum CMake version (private, not prompted).
  - _ninja_version — default 1.13; minimum Ninja version (private, not prompted).

## Developer workflows (just)

- Setup and provisioning
  - setup: provisions Spack environment (Python, GCC, LLVM, CMake, Ninja), installs Poetry deps, and pre-commit hooks.
  - ensure-spack: runs spack-ensure.sh to bootstrap Spack and install packages.
  - ensure-tools: idempotent pipx installs for conan, pre-commit, gcovr.

- C++:
  - cpp-configure-debug / cpp-build-debug / cpp-test.
  - cpp-configure-release / cpp-build-release / cpp-test-release.
  - cpp-configure-asan / cpp-build-asan / cpp-test-asan.

- Python:
  - build-bindings: editable install with scikit-build-core and nanobind.
  - test-py, lint-py, format-py.

- Coverage:
  - coverage-cpp: runs [scripts/coverage-gcovr.sh](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/scripts/coverage-gcovr.sh:1).
  - coverage-py and coverage-all.

See [justfile](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/justfile:1) for details.

## Notes and decisions

- nanobind fetch strategy: FetchContent with configurable GIT_TAG in [CMakeLists.txt](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/CMakeLists.txt:27). Pinning to a stable tag is recommended; update NANOBIND_GIT_TAG post verification.
- Stable ABI: configured for CPython 3.12 wheels in [pyproject.toml](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/pyproject.toml:39) and used in [CMakeLists.txt](templates/nanobind-cpp23-poetry/{{cookiecutter.project_name}}/CMakeLists.txt:44).
- SKBUILD detection: the C++ cpp/ tests are skipped when building through scikit-build-core to avoid requiring GTest during wheel builds.

## Quickstart (operator)

- Provision tools and environment (Spack + Poetry + pre-commit)
  - just setup
- Build editable extension and run tests
  - just build-bindings
  - just test-py
- C++ tests and sanitizers
  - just cpp-test
  - just cpp-test-asan
- Coverage
  - just coverage-all

## TODO for maintainers

- Research and pin a stable nanobind GIT_TAG (Dec 2025) based on upstream releases.
- Consider adding CI with cibuildwheel/GitHub Actions after local stabilization.
