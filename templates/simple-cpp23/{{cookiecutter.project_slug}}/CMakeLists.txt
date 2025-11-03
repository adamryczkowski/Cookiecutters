cmake_minimum_required(VERSION 3.22)

project(
  {{ cookiecutter.project_slug | replace('-', '_') }}
  VERSION 0.1.0
  LANGUAGES CXX)

# C++ standard
set(CMAKE_CXX_STANDARD {{ cookiecutter.select_cpp_standard }})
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

# Library and headers
add_library(my_lib STATIC src/my_lib.cpp)
target_include_directories(my_lib PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
target_compile_features(my_lib PUBLIC cxx_std_{{ cookiecutter.select_cpp_standard }})

# Minimal CLI that uses the library (kept simple for template consumers)
add_executable({{ cookiecutter.project_slug }} src/main.cpp)
target_compile_features({{ cookiecutter.project_slug }} PRIVATE cxx_std_{{ cookiecutter.select_cpp_standard }})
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
