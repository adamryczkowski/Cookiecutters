# Tests for {{ cookiecutter.project_name }} native library

include(FetchContent)

FetchContent_Declare(
    googletest
    GIT_REPOSITORY https://github.com/google/googletest.git
    GIT_TAG v1.15.2
)

# For Windows: Prevent overriding the parent project's compiler/linker settings
set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)

FetchContent_MakeAvailable(googletest)

# Test executable
add_executable({{ cookiecutter.project_slug }}_native_tests
    test_library.cpp
)

target_link_libraries({{ cookiecutter.project_slug }}_native_tests
    {{ cookiecutter.project_slug }}_native
    GTest::gtest_main
)

target_include_directories({{ cookiecutter.project_slug }}_native_tests PRIVATE
    ${CMAKE_SOURCE_DIR}/include
)

include(GoogleTest)
gtest_discover_tests({{ cookiecutter.project_slug }}_native_tests)
