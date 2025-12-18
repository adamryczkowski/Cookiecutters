# Standalone-friendly CMake: works both as a subdirectory (skbuild) and when opened directly in CLion
if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
  cmake_minimum_required(VERSION {{ cookiecutter._cmake_version }})
  project({{ cookiecutter.package_name }}-cpp LANGUAGES CXX)
  set(STANDALONE TRUE)
endif()

# Language standard and warnings
set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
# Treat all warnings as errors for consistent quality
set(CMAKE_COMPILE_WARNING_AS_ERROR ON)

# Coverage toggle (Clang: llvm-cov/profdata; GCC: gcov/gcovr)
option(ENABLE_COVERAGE "Enable coverage instrumentation and reports" OFF)
if(ENABLE_COVERAGE)
  if(CMAKE_CXX_COMPILER_ID MATCHES "Clang")
    add_compile_options(-fprofile-instr-generate -fcoverage-mapping -O0 -g)
    add_link_options(-fprofile-instr-generate)
  elseif(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
    add_compile_options(--coverage -O0 -g)
    add_link_options(--coverage)
  endif()
endif()

# Sanitizer options
option(ENABLE_ASAN "Enable AddressSanitizer" OFF)
option(ENABLE_UBSAN "Enable UndefinedBehaviorSanitizer" OFF)
option(ENABLE_TSAN "Enable ThreadSanitizer" OFF)
option(ENABLE_MSAN "Enable MemorySanitizer (Clang only)" OFF)

# Validate combinations and compiler constraints
if(ENABLE_MSAN AND NOT CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  message(FATAL_ERROR "MemorySanitizer requires Clang/LLVM.")
endif()

# TSan/MSan are mutually exclusive with ASan; MSan and TSan also conflict
if((ENABLE_TSAN AND (ENABLE_ASAN OR ENABLE_MSAN)) OR (ENABLE_MSAN AND ENABLE_ASAN))
  message(FATAL_ERROR "Invalid sanitizer combination: TSan/MSan are mutually exclusive with ASan; enable only one.")
endif()

# Compose sanitizer flags
set(_SAN_FLAGS "")
set(_SAN_LINK_FLAGS "")
if(ENABLE_ASAN)
  list(APPEND _SAN_FLAGS -fsanitize=address -fno-omit-frame-pointer)
  list(APPEND _SAN_LINK_FLAGS -fsanitize=address)
  if(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
    # GCC sometimes needs LSan explicitly
    list(APPEND _SAN_FLAGS -fsanitize=leak)
    list(APPEND _SAN_LINK_FLAGS -fsanitize=leak)
  endif()
endif()
if(ENABLE_UBSAN)
  list(APPEND _SAN_FLAGS -fsanitize=undefined -fno-omit-frame-pointer)
  list(APPEND _SAN_LINK_FLAGS -fsanitize=undefined)
endif()
if(ENABLE_TSAN)
  list(APPEND _SAN_FLAGS -fsanitize=thread -fno-omit-frame-pointer)
  list(APPEND _SAN_LINK_FLAGS -fsanitize=thread)
endif()
if(ENABLE_MSAN)
  list(APPEND _SAN_FLAGS -fsanitize=memory -fsanitize-memory-track-origins=1 -fno-omit-frame-pointer)
  list(APPEND _SAN_LINK_FLAGS -fsanitize=memory)
endif()

if(_SAN_FLAGS)
  add_compile_options(${_SAN_FLAGS})
endif()
if(_SAN_LINK_FLAGS)
  add_link_options(${_SAN_LINK_FLAGS})
endif()

# Export compile commands for tooling (CLion, clang-tidy, etc.)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

# Library target
add_library(mylib
  src/mylib.cpp
)
target_include_directories(mylib PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
target_compile_features(mylib PUBLIC cxx_std_23)
# Note: POSITION_INDEPENDENT_CODE is set globally in the top-level CMakeLists.txt
# when building for Python bindings. When building standalone (STANDALONE=TRUE),
# we also need -fPIC if the library will be linked into a shared library.
if(STANDALONE)
  set_target_properties(mylib PROPERTIES POSITION_INDEPENDENT_CODE ON)
endif()

# Testing
include(CTest)
# When building via scikit-build-core (SKBUILD is defined), skip native C++ tests
# to avoid requiring Conan-provided GTest during Python wheel builds.
if(NOT SKBUILD)
  if(BUILD_TESTING)
    enable_testing()
    add_subdirectory(tests)
  endif()
endif()

# Optional install (primarily relevant when building standalone)
include(GNUInstallDirs)
install(TARGETS mylib
  ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR}
  LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}
  RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
)

# Notes:
# - Conan 2 integration is expected via CMakeToolchain/CMakeDeps generated files.
#   When using standalone configure, point CMake at the conan toolchain file, for example:
#     cmake -B build -S . -DCMAKE_TOOLCHAIN_FILE=../build/generators/conan_toolchain.cmake
# - Sanitizers are most effective with Clang on Linux; TSan/MSan not recommended with GCC.
# - Coverage reporting commands will be provided via justfile in the project root.
