# CMakeLists.txt for Android NDK build
# This file configures the native library build for Android

cmake_minimum_required(VERSION 3.22)

project({{ cookiecutter.project_slug }}_native VERSION 0.1.0 LANGUAGES CXX)

# C++ standard
set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Path to the native source code (relative to this CMakeLists.txt)
set(NATIVE_SOURCE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../../../../../native")

# Add the shared library
add_library(${PROJECT_NAME} SHARED
    ${NATIVE_SOURCE_DIR}/src/library.cpp
)

# Include directories
target_include_directories(${PROJECT_NAME} PRIVATE
    ${NATIVE_SOURCE_DIR}/include
)

# Set visibility for exported symbols
target_compile_definitions(${PROJECT_NAME} PRIVATE
    {{ cookiecutter.project_slug | upper }}_NATIVE_EXPORTS
)

# Compiler options
target_compile_options(${PROJECT_NAME} PRIVATE
    -Wall
    -Wextra
    -Wpedantic
    -Werror=return-type
    -Werror=uninitialized
    -Wno-unused-parameter
    -fvisibility=hidden
)

# Link Android log library for debugging
find_library(log-lib log)
target_link_libraries(${PROJECT_NAME} ${log-lib})

# Set library properties
set_target_properties(${PROJECT_NAME} PROPERTIES
    VERSION ${PROJECT_VERSION}
    SOVERSION 1
)
