# {{ cookiecutter.project_name }}

Nanobind-based C++23 extension packaged for Python with scikit-build-core and managed via Poetry. Includes a standalone C++ library (_mylib_) with GoogleTest (via Conan 2), a nanobind module, toolchain provisioned via Spack (Python, GCC, LLVM, CMake, Ninja), and a developer-friendly justfile.

Key files:
- pyproject and packaging: [pyproject.toml](pyproject.toml:1)
- scikit-build-core entry and nanobind: [CMakeLists.txt](CMakeLists.txt:1)
- Core C++ library: [cpp/CMakeLists.txt](cpp/CMakeLists.txt:1), [cpp/include/mylib/mylib.hpp](cpp/include/mylib/mylib.hpp:1), [cpp/src/mylib.cpp](cpp/src/mylib.cpp:1)
- C++ tests (GTest): [cpp/tests/CMakeLists.txt](cpp/tests/CMakeLists.txt:1), [cpp/tests/test_mylib.cpp](cpp/tests/test_mylib.cpp:1)
- Python package and bindings: [src/{{ cookiecutter.package_name }}/__init__.py](src/{{ cookiecutter.package_name }}/__init__.py:1), [bindings/module.cpp](bindings/module.cpp:1), [tests/python/test_api.py](tests/python/test_api.py:1)
- Tooling: [spack.yaml](spack.yaml:1), [.pre-commit-config.yaml](.pre-commit-config.yaml:1), [justfile](justfile:1)
- Spack bootstrap: [scripts/spack-ensure.sh](scripts/spack-ensure.sh:1)
- Coverage helper: [scripts/coverage-gcovr.sh](scripts/coverage-gcovr.sh:1)

## Quickstart

1) Provision tools and dev environment (Spack + Poetry + pre-commit)
- just setup

2) Build editable Python extension (auto-rebuild on import)
- just build-bindings

3) Run tests and linters
- just test-py
- just lint-py
- just format-py

4) C++ workflows
- Debug: just cpp-test
- Release: just cpp-test-release
- Sanitizers: just cpp-test-asan

5) Coverage
- C++ + Python: just coverage-all
- Open HTML reports:
  - C++: coverage/index.html
  - Python: coverage-py/index.html

## Notes

- Spack: This project uses Spack to provision Python, GCC, LLVM (Clang), CMake, and Ninja. On first run, `just setup` will install Spack to `~/.local/share/spack` if not already present. The Spack environment is defined in [spack.yaml](spack.yaml:1).
- Stable ABI: wheels are configured for CPython 3.12 ABI by default in [pyproject.toml](pyproject.toml:31) and [CMakeLists.txt](CMakeLists.txt:40). You can disable Stable ABI by removing STABLE_ABI in [CMakeLists.txt](CMakeLists.txt:44) and adjusting `wheel.py-api` in [pyproject.toml](pyproject.toml:39).
- Conan 2: C++ tests use GoogleTest from Conan via [conanfile.txt](conanfile.txt:1). just recipes generate and consume the Conan toolchain.
- CLion integration:
  - Build editable: [scripts/coverage-gcovr.sh](scripts/coverage-gcovr.sh:1) shows how we pass CMAKE_ARGS safely. For debugging, optionally add:
    - scripts/clion-build-editable.sh
    - scripts/clion-run-python.sh
  - Or create a Custom Build Application:
    - Executable: poetry
    - Program args: run python -m pytest tests/python -q
    - Working dir: project root

## Commands reference (just)

- Setup and hygiene:
  - just setup, just validate, just clean
- Python:
  - just build-bindings, just test-py, just lint-py, just format-py
- C++:
  - just cpp-test, just cpp-test-release, just cpp-test-asan
- Coverage:
  - just coverage-cpp, just coverage-py, just coverage-all

## Upgrading Dependencies

The project provides recipes to upgrade various dependency categories. You can upgrade all dependencies at once or selectively upgrade specific categories.

### Upgrade all dependencies

To upgrade all project dependencies (Spack environment, Poetry packages, and pre-commit hooks):

```bash
just upgrade-dependencies
```

### Upgrade individual dependency categories

#### Spack dependencies

Re-concretizes and reinstalls the Spack environment to pick up updates within version constraints. This does not change pinned versions in `spack.yaml`; edit that file manually to upgrade major versions.

```bash
just upgrade-spack-dependencies
```

#### Poetry (pip) dependencies

Updates `pyproject.toml` dependencies to their latest compatible versions and regenerates the lock file:

```bash
just upgrade-pip-dependencies
```

> __Note:__ This upgrades dependencies within their version constraints. To upgrade to a new major version, edit `pyproject.toml` first.

#### Pre-commit hooks

Updates `.pre-commit-config.yaml` with the newest hook versions (pinned to commit hashes for reproducibility):

```bash
just upgrade-pre-commit-dependencies
```

> __Note:__ Upgrading pre-commit hooks may introduce new linting rules that require code changes. Run `just validate` after upgrading to check for any issues.

## Troubleshooting

- First-time Spack installation: The first `just setup` may take a while as Spack installs Python, compilers, and build tools. Subsequent runs are fast.
- First-time header squiggles in editors (nanobind/gtest) are normal before the first configure/build:
  - nanobind is fetched by CMake in [CMakeLists.txt](CMakeLists.txt:25).
  - gtest is provided by Conan after just cpp-configure-* runs.
- Coverage undefined symbols with GCC (e.g., __gcov_merge_add) are handled by linking `gcov` in [CMakeLists.txt](CMakeLists.txt:63) and propagating coverage flags to the extension.

## License

BSD-3-Clause
