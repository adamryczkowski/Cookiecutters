# Tests CMake for {{ cookiecutter.project_slug }}
cmake_minimum_required(VERSION 3.22)

# GoogleTest via Conan (CMakeDeps/CMakeToolchain)
# Expectation: `conan install` generated CMake config files discoverable via toolchain/prefix path.
find_package(GTest CONFIG REQUIRED)

add_executable({{ cookiecutter.project_slug }}_tests
  test-mock.cpp
)

target_include_directories({{ cookiecutter.project_slug }}_tests
  PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/../include
)

target_link_libraries({{ cookiecutter.project_slug }}_tests
  PRIVATE
    my_lib
    GTest::gtest
    GTest::gtest_main
)

include(GoogleTest)
gtest_discover_tests({{ cookiecutter.project_slug }}_tests)
