cmake_minimum_required(VERSION {{ cookiecutter._cmake_version }})

project({{ cookiecutter.package_name }} LANGUAGES CXX)

# This top-level CMake is intended to be invoked by scikit-build-core.
# See: https://nanobind.readthedocs.io/en/latest/packaging.html
if(NOT SKBUILD)
  message(WARNING
    "This CMake file is meant to be executed via scikit-build-core. Running it directly may not produce the desired result.\n"
    "Users: install with pip, e.g.:\n"
    "  $ pip install .\n\n"
    "Developers: install build deps and do an editable install without isolation to enable fast rebuilds:\n"
    "  $ pip install nanobind scikit-build-core[pyproject]\n"
    "  $ pip install --no-build-isolation -Ceditable.rebuild=true -ve .\n"
    "You may add -Ceditable.rebuild=true to auto-rebuild on import during development."
  )
endif()

# Enable Position Independent Code globally for all targets.
# This is required because:
# 1. Python extension modules are shared libraries (.so)
# 2. Static libraries linked into shared libraries must be compiled with -fPIC
# 3. This applies to all code in this project, including the cpp/ subdirectory
# Note: This is a fundamental requirement for Python extensions on x86_64 Linux,
# regardless of how Python itself was compiled.
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

# Python and nanobind
find_package(Python {{ cookiecutter._python_version.split('.')[:2] | join('.') }} REQUIRED
  COMPONENTS Interpreter Development.Module
  OPTIONAL_COMPONENTS Development.SABIModule
)

# Prefer the nanobind CMake package installed via the Python 'nanobind' wheel.
# This avoids any network fetch during builds (e.g. in pre-commit).
find_package(nanobind CONFIG REQUIRED)

# Bring in the core C++ library and tests; this directory should define a target 'mylib'
# The cpp/ project must be authored to work both standalone and as a subdirectory.
add_subdirectory(cpp)

# Nanobind extension module
set(BINDING_NAME _{{ cookiecutter.package_name }}_impl)

# The STABLE_ABI keyword targets Python Stable ABI on 3.12+ and is a no-op on older versions.
nanobind_add_module(
  ${BINDING_NAME}
  STABLE_ABI
  bindings/module.cpp
)

target_compile_features(${BINDING_NAME} PRIVATE cxx_std_23)
target_link_libraries(${BINDING_NAME} PRIVATE mylib)

# Propagate coverage link/compile options to the extension when ENABLE_COVERAGE=ON
# This avoids undefined symbols like __gcov_merge_add when mylib (static) is built with --coverage.
if(ENABLE_COVERAGE)
  if(CMAKE_CXX_COMPILER_ID MATCHES "Clang")
    target_compile_options(${BINDING_NAME} PRIVATE -fprofile-instr-generate -fcoverage-mapping -O0 -g)
    target_link_options(${BINDING_NAME} PRIVATE -fprofile-instr-generate)
  elseif(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
    target_compile_options(${BINDING_NAME} PRIVATE --coverage -O0 -g)
    target_link_options(${BINDING_NAME} PRIVATE --coverage)
    # Explicitly link gcov to satisfy coverage runtime symbols when linking against static libs
    target_link_libraries(${BINDING_NAME} PRIVATE gcov)
  endif()
endif()

# Install the extension into the Python package directory (src/{{ cookiecutter.package_name }})
# scikit-build-core will map this into site-packages at install time
install(
  TARGETS ${BINDING_NAME}
  LIBRARY DESTINATION {{ cookiecutter.package_name }}
)
