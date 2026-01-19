# simple-cpp23 Template: Features and Improvements

This document enumerates what the simple-cpp23 Cookiecutter template adds over a bare-minimal CMake project that only builds a single executable without tests, tooling, or packaging. It also lists each feature with pointers to files and recipes.

Baseline assumed for comparison: a repository that only contains a top-level [CMakeLists.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:1) with a single add_executable and no other configuration.

Improvements over a minimal CMake-only project

Build system and toolchain hardening
- Enforces a modern language standard: C++23 in [CMakeLists.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:8) and [CMakeLists.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:9).
- Disables compiler extensions for portability in [CMakeLists.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:11).
- Treats warnings as errors project-wide via [CMAKE_COMPILE_WARNING_AS_ERROR](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:13) to keep code quality high.
- Provides an optional coverage instrumentation toggle [ENABLE_COVERAGE](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:17) with per-compiler flags for Clang [lines 19-21](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:19) and GCC [lines 22-24](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:22).
- Separates code into a reusable static library target [my_lib](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:29) and a CLI executable [{{cookiecutter.project_slug}}](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:34), encouraging modular design and testability.
- Installs the CLI via GNUInstallDirs in [CMakeLists.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:39) and configures packaging using CPack [lines 49-61](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:49).

Reproducible dev environment and dependencies
- Spack-based toolchain provisioning in [spack.yaml](templates/simple-cpp23/{{cookiecutter.project_slug}}/spack.yaml:1) for reproducible compiler (GCC or LLVM), CMake, and Ninja installation.
- Bootstrap script [scripts/spack-ensure.sh](templates/simple-cpp23/{{cookiecutter.project_slug}}/scripts/spack-ensure.sh:1) handles Spack installation, environment setup, and activation.
- Conan 2 integration with [CMakeDeps] and [CMakeToolchain] generators declared in [conanfile.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/conanfile.txt:7), using cmake_layout [line 11](templates/simple-cpp23/{{cookiecutter.project_slug}}/conanfile.txt:11).
- GoogleTest is provided as a test requirement in [conanfile.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/conanfile.txt:4).
- Bootstrapping helper [ensure-tools](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:260) installs conan, pre-commit, and gcovr via pipx if missing.

Testing, coverage, and quality gates
- Turnkey test setup using GoogleTest in [tests/CMakeLists.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/tests/CMakeLists.txt:1) with [gtest_discover_tests](templates/simple-cpp23/{{cookiecutter.project_slug}}/tests/CMakeLists.txt:24).
- Example unit tests in [tests/test-mock.cpp](templates/simple-cpp23/{{cookiecutter.project_slug}}/tests/test-mock.cpp:1) covering [app::add()](templates/simple-cpp23/{{cookiecutter.project_slug}}/include/{{cookiecutter.project_slug}}/my_lib.hpp:8) and [app::Greeter::greet()](templates/simple-cpp23/{{cookiecutter.project_slug}}/include/{{cookiecutter.project_slug}}/my_lib.hpp:14).
- Coverage automation: [coverage-report](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:86) produces HTML reports with llvm-cov for clang or gcovr for GCC; [coverage-check](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:168) enforces a minimum threshold.
- Additional analysis tools: valgrind run via [valgrind](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:70); Include-What-You-Use via [iwyu](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:215).
- Pre-commit hooks for consistent quality in [.pre-commit-config.yaml](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:1):
  - C/C++: clang-format [line 138](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:138), cppcheck [line 146](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:146), clang-tidy (manual) [line 165](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:165).
  - CMake: cmake-format [line 126](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:126), cmake-lint [line 131](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:131).
  - Security/hygiene: ripsecrets [line 29](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:29), codespell/typos for docs [lines 44-65](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:44).
  - YAML, shell, Dockerfile, gitignore upkeep: yamlfix [line 90](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:90), yamllint [line 95](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:95), beautysh [line 107](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:107), shell-lint [line 110](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:110), dockerfmt [line 79](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:79), tidy-gitignore [line 116](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:116).
  - Project-specific: build matrix verification [line 173](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:173), IWYU (manual) [line 179](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:179), coverage threshold (manual) [line 185](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:185).

Developer workflow automation with just
- Single entrypoint [justfile](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:1) exposes lifecycle tasks and help [line 11](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:11).
- Environment and hooks: [setup](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:19), [install-hooks](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:277), [ensure-tools](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:260).
- Build matrix: [build](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:22), [build-dev](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:29), [build-release](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:30), [build-matrix](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:51).
- Testing: [test-one](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:33), [test](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:40), [check-built-matrix](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:54).
- Analysis and coverage: [valgrind](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:70), [iwyu](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:215), [coverage-report](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:86), [coverage-check](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:168).
- Sanitizer runs: [asan-ubsan](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile), [tsan](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile), [msan](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile); pre-commit pre-push [asan-ubsan hook](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml), manual hooks for [tsan](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml), [msan](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml), and [valgrind](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml).
- Packaging and hygiene: [package](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:237), [clean](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:249).
- Configures CMake builds with Conan toolchain and exports compile_commands.json symlink via [cmake-configure](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:288) to improve IDE support.

Project structure, examples, and DX
- Public header: [include/{{cookiecutter.project_slug}}/my_lib.hpp](templates/simple-cpp23/{{cookiecutter.project_slug}}/include/{{cookiecutter.project_slug}}/my_lib.hpp:1) declares [app::add()](templates/simple-cpp23/{{cookiecutter.project_slug}}/include/{{cookiecutter.project_slug}}/my_lib.hpp:8) and the [app::Greeter](templates/simple-cpp23/{{cookiecutter.project_slug}}/include/{{cookiecutter.project_slug}}/my_lib.hpp:11) class.
- Implementations in [src/my_lib.cpp](templates/simple-cpp23/{{cookiecutter.project_slug}}/src/my_lib.cpp:1) and CLI entrypoint in [src/main.cpp](templates/simple-cpp23/{{cookiecutter.project_slug}}/src/main.cpp:1).
- Tests configured in [tests/CMakeLists.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/tests/CMakeLists.txt:1) with sample test in [tests/test-mock.cpp](templates/simple-cpp23/{{cookiecutter.project_slug}}/tests/test-mock.cpp:1).
- Comprehensive [.gitignore](templates/simple-cpp23/{{cookiecutter.project_slug}}/.gitignore:1) tailored for CMake, Ninja, Conan, coverage artifacts, and IDE caches.
- Developer-facing [README.md](templates/simple-cpp23/{{cookiecutter.project_slug}}/README.md:1) provides quick start, matrix, coverage, and packaging instructions.

Packaging and distribution
- CPack configuration embedded in [CMakeLists.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:101) packages binaries into DEB with metadata sourced from Cookiecutter variables.
- [package](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:248) recipe builds Release and moves .deb artifacts to ./dist for consumption.

Feature manifest

- Build configuration
  - C++23 standard and features: [CMakeLists.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:8), [target_compile_features()](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:31), [target_compile_features()](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:35).
  - Warnings-as-errors: [CMAKE_COMPILE_WARNING_AS_ERROR](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:13).
  - No compiler extensions: [CMAKE_CXX_EXTENSIONS OFF](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:11).
  - Optional coverage flags: [ENABLE_COVERAGE](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:17), Clang flags [lines 19-21](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:19), GCC flags [lines 22-24](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:22).
- Targets
  - Library: [add_library(my_lib STATIC ...)](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:29) with public includes [target_include_directories](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:30).
  - CLI: [add_executable({{cookiecutter.project_slug}} ...)](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:34) linked against my_lib [target_link_libraries](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:36).
  - Install rule: [install(TARGETS ...)](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:39).
- Testing
  - Enable testing and add subdirectory: [include(CTest)](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:43), [add_subdirectory(tests)](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:46).
  - GoogleTest discovery: [tests/CMakeLists.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/tests/CMakeLists.txt:24), [find_package(GTest CONFIG REQUIRED)](templates/simple-cpp23/{{cookiecutter.project_slug}}/tests/CMakeLists.txt:6).
- Dependency management
  - Conan 2 manifest and generators: [conanfile.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/conanfile.txt:1), [CMakeDeps/CMakeToolchain](templates/simple-cpp23/{{cookiecutter.project_slug}}/conanfile.txt:7), [cmake_layout](templates/simple-cpp23/{{cookiecutter.project_slug}}/conanfile.txt:11).
  - Test requirement GTest: [gtest/1.15.0](templates/simple-cpp23/{{cookiecutter.project_slug}}/conanfile.txt:4).
- Reproducible toolchain
  - Spack environment manifest: [spack.yaml](templates/simple-cpp23/{{cookiecutter.project_slug}}/spack.yaml:1) with compiler (GCC or LLVM), CMake, and Ninja specs.
  - Bootstrap script: [scripts/spack-ensure.sh](templates/simple-cpp23/{{cookiecutter.project_slug}}/scripts/spack-ensure.sh:1) for Spack installation and environment setup.
  - Bootstrap utility: [ensure-tools](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:260).
- Automation
  - Build/test recipes: [justfile](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:22), [justfile](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:33), [justfile](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:40), [justfile](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:51).
  - Coverage and thresholds: [justfile](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:86), [justfile](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:168).
  - Analysis tooling: [iwyu](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:215), [valgrind](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:70).
  - Packaging flow: [package](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:237) and CPack settings [CMakeLists.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:49).
- Code quality and hygiene
  - Pre-commit hooks config: [.pre-commit-config.yaml](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:1) including clang-format, cppcheck, clang-tidy, cmake-format, cmake-lint, ripsecrets, codespell/typos, yamlfix/yamllint, beautysh, shell-lint, dockerfmt, tidy-gitignore, and project checks.
  - Formatting/lint staging: hooks run on appropriate stages; some are manual (clang-tidy, IWYU, coverage threshold) to avoid friction during normal commits.
- Developer documentation
  - Template usage and guidance: [README.md](templates/simple-cpp23/{{cookiecutter.project_slug}}/README.md:1).
- VCS and workspace hygiene
  - Comprehensive ignores for build systems, package artifacts, coverage outputs, and IDE caches in [.gitignore](templates/simple-cpp23/{{cookiecutter.project_slug}}/.gitignore:1).

Project layout overview
- Root CMake: [CMakeLists.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/CMakeLists.txt:1)
- Library headers: [include/{{cookiecutter.project_slug}}/](templates/simple-cpp23/{{cookiecutter.project_slug}}/include/{{cookiecutter.project_slug}}:1)
- Sources: [src/](templates/simple-cpp23/{{cookiecutter.project_slug}}/src:1)
- Tests: [tests/](templates/simple-cpp23/{{cookiecutter.project_slug}}/tests:1)
- Conan manifest: [conanfile.txt](templates/simple-cpp23/{{cookiecutter.project_slug}}/conanfile.txt:1)
- Task runner recipes: [justfile](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:1)
- Spack environment: [spack.yaml](templates/simple-cpp23/{{cookiecutter.project_slug}}/spack.yaml:1)
- Pre-commit configuration: [.pre-commit-config.yaml](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:1)
- Gitignore: [.gitignore](templates/simple-cpp23/{{cookiecutter.project_slug}}/.gitignore:1)
- Developer docs: [README.md](templates/simple-cpp23/{{cookiecutter.project_slug}}/README.md:1)

Notes and limitations
- CI workflow file is not included in the template directory listing here; this template focuses on local tooling (just, pre-commit, Conan, CMake, CPack). If you add CI, align it with the provided just tasks.
- Coverage reporting requires the relevant toolchain (llvm-profdata/llvm-cov for clang or gcovr for GCC) as orchestrated by [coverage-report](templates/simple-cpp23/{{cookiecutter.project_slug}}/justfile:86).
- Some pre-commit hooks are staged as manual to avoid long runtimes on every commit; they can be invoked explicitly via pre-commit or corresponding just tasks.

Appendix: example symbols
- API functions and classes exposed by the example library:
  - [app::add()](templates/simple-cpp23/{{cookiecutter.project_slug}}/include/{{cookiecutter.project_slug}}/my_lib.hpp:8)
  - [app::Greeter::Greeter()](templates/simple-cpp23/{{cookiecutter.project_slug}}/include/{{cookiecutter.project_slug}}/my_lib.hpp:13)
  - [app::Greeter::greet()](templates/simple-cpp23/{{cookiecutter.project_slug}}/include/{{cookiecutter.project_slug}}/my_lib.hpp:14)
- Test cases reference: [tests/test-mock.cpp](templates/simple-cpp23/{{cookiecutter.project_slug}}/tests/test-mock.cpp:1)

Changelog note
- Generated on 2025-11-12 per operator request; updated 2025-12-16 to use Spack for toolchain provisioning. Revisit tool versions in [spack.yaml](templates/simple-cpp23/{{cookiecutter.project_slug}}/spack.yaml:1) and pre-commit hook revisions in [.pre-commit-config.yaml](templates/simple-cpp23/{{cookiecutter.project_slug}}/.pre-commit-config.yaml:1) periodically as upstream tools evolve.
