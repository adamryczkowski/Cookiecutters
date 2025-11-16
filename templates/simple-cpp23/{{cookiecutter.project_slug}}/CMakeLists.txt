cmake_minimum_required(VERSION 3.22)

project(
  {{ cookiecutter.project_slug | replace('-', '_') }}
  VERSION 0.1.0
  LANGUAGES CXX)

# C++ standard
set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Treat all compiler warnings as errors (CMake >= 3.24; respected by 4.x)
set(CMAKE_COMPILE_WARNING_AS_ERROR ON)

# Coverage support (Clang: llvm-cov/profdata; GCC: gcov/gcovr)
option(ENABLE_COVERAGE "Enable coverage instrumentation and reports" OFF)
if(ENABLE_COVERAGE)
  if(CMAKE_CXX_COMPILER_ID MATCHES "Clang")
    add_compile_options(-fprofile-instr-generate -fcoverage-mapping)
    add_link_options(-fprofile-instr-generate)
  elseif(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
    add_compile_options(--coverage -O0 -g)
    add_link_options(--coverage)
  endif()
endif()

# Sanitizer options (global toggles)
option(ENABLE_ASAN "Enable AddressSanitizer" OFF)
option(ENABLE_UBSAN "Enable UndefinedBehaviorSanitizer" OFF)
option(ENABLE_TSAN "Enable ThreadSanitizer" OFF)
option(ENABLE_MSAN "Enable MemorySanitizer" OFF)

# Validate combinations and compiler constraints
if(ENABLE_MSAN AND NOT CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  message(FATAL_ERROR "MemorySanitizer requires Clang/LLVM.")
endif()

# TSan/MSan are mutually exclusive with ASan; MSan and TSan also conflict
if((ENABLE_TSAN AND (ENABLE_ASAN OR ENABLE_MSAN)) OR (ENABLE_MSAN AND ENABLE_ASAN))
  message(FATAL_ERROR "Invalid sanitizer combination: TSan/MSan are mutually exclusive with ASan; enable only one set.")
endif()

# Compose sanitizer flags
set(_san_flags "")
set(_link_flags "")

if(ENABLE_ASAN)
  list(APPEND _san_flags -fsanitize=address -fno-omit-frame-pointer)
  list(APPEND _link_flags -fsanitize=address)
  # On GCC, LeakSanitizer may need explicit flag
  if(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
    list(APPEND _san_flags -fsanitize=leak)
    list(APPEND _link_flags -fsanitize=leak)
  endif()
endif()

if(ENABLE_UBSAN)
  list(APPEND _san_flags -fsanitize=undefined -fno-omit-frame-pointer)
  list(APPEND _link_flags -fsanitize=undefined)
endif()

if(ENABLE_TSAN)
  list(APPEND _san_flags -fsanitize=thread -fno-omit-frame-pointer)
  list(APPEND _link_flags -fsanitize=thread)
endif()

if(ENABLE_MSAN)
  list(APPEND _san_flags -fsanitize=memory -fsanitize-memory-track-origins=1 -fno-omit-frame-pointer)
  list(APPEND _link_flags -fsanitize=memory)
endif()

if(_san_flags)
  add_compile_options(${_san_flags})
endif()
if(_link_flags)
  add_link_options(${_link_flags})
endif()

# Library and headers
add_library(my_lib STATIC src/my_lib.cpp)
target_include_directories(my_lib PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
target_compile_features(my_lib PUBLIC cxx_std_23)

# Minimal CLI that uses the library (kept simple for template consumers)
add_executable({{ cookiecutter.project_slug }} src/main.cpp)
target_compile_features({{ cookiecutter.project_slug }} PRIVATE cxx_std_23)
target_link_libraries({{ cookiecutter.project_slug }} PRIVATE my_lib)

# Install CLI
include(GNUInstallDirs)
install(TARGETS {{ cookiecutter.project_slug }} RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})

# Testing
include(CTest)
if(BUILD_TESTING)
  enable_testing()
  add_subdirectory(tests)
endif()

# Packaging (TGZ by default; justfile will call CPack)
set(CPACK_PACKAGE_NAME "{{ cookiecutter.project_slug }}")
set(CPACK_PACKAGE_VENDOR "{{ cookiecutter.project_name }}")
set(CPACK_PACKAGE_CONTACT "{{ cookiecutter.author_email }}")
set(CPACK_PACKAGE_VERSION "${PROJECT_VERSION}")
set(CPACK_PACKAGE_DESCRIPTION_SUMMARY "{{ cookiecutter.project_description }}")
set(CPACK_GENERATOR "TGZ")
set(CPACK_DEBIAN_PACKAGE_MAINTAINER "{{ cookiecutter.author_name }}")
set(CPACK_DEBIAN_PACKAGE_ARCHITECTURE "amd64")
set(CPACK_PACKAGE_FILE_NAME "{{ cookiecutter.project_slug }}_${PROJECT_VERSION}_amd64")
set(CPACK_SET_DESTDIR ON)
set(CPACK_PACKAGING_INSTALL_PREFIX "/usr/local")
include(CPack)
