cmake_minimum_required(VERSION {{ cookiecutter._cmake_version }})

# This file is entered from the parent cpp/CMakeLists.txt via
# add_subdirectory(tests)

include(FetchContent)

# Find GTest provided by Conan CMakeDeps or by system if available Prefer CONFIG
# mode to use Conan-generated targets if present
find_package(GTest CONFIG REQUIRED)

add_executable(test_mylib test_mylib.cpp)

target_link_libraries(test_mylib PRIVATE mylib GTest::gtest_main)

target_compile_features(test_mylib PRIVATE cxx_std_23)

include(GoogleTest)
gtest_discover_tests(test_mylib)
