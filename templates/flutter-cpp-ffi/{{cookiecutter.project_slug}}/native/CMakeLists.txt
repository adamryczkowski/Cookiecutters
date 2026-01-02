cmake_minimum_required(VERSION 3.22)

project(
    {{ cookiecutter.project_slug }}_native
    VERSION 0.1.0
    LANGUAGES CXX
)

# C++ standard
set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Export compile commands for IDE support
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

# Compiler warnings
add_compile_options(
    -Wall
    -Wextra
    -Wpedantic
    -Werror=return-type
    -Werror=uninitialized
    -Wno-unused-parameter
)

# Sanitizer options
option(ENABLE_ASAN "Enable AddressSanitizer" OFF)
option(ENABLE_UBSAN "Enable UndefinedBehaviorSanitizer" OFF)
option(ENABLE_TSAN "Enable ThreadSanitizer" OFF)
option(ENABLE_MSAN "Enable MemorySanitizer" OFF)
option(ENABLE_COVERAGE "Enable code coverage" OFF)

# Validate combinations and compiler constraints
if(ENABLE_MSAN AND NOT CMAKE_CXX_COMPILER_ID MATCHES "Clang")
    message(FATAL_ERROR "MemorySanitizer requires Clang/LLVM.")
endif()

# TSan/MSan are mutually exclusive with ASan
if((ENABLE_TSAN AND (ENABLE_ASAN OR ENABLE_MSAN)) OR (ENABLE_MSAN AND ENABLE_ASAN))
    message(FATAL_ERROR "Invalid sanitizer combination: TSan/MSan are mutually exclusive with ASan.")
endif()

# Compose sanitizer flags
set(_san_flags "")
set(_link_flags "")

if(ENABLE_ASAN)
    list(APPEND _san_flags -fsanitize=address -fno-omit-frame-pointer)
    list(APPEND _link_flags -fsanitize=address)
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

if(ENABLE_COVERAGE)
    if(CMAKE_CXX_COMPILER_ID MATCHES "Clang")
        add_compile_options(-fprofile-instr-generate -fcoverage-mapping)
        add_link_options(-fprofile-instr-generate)
    elseif(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
        add_compile_options(--coverage -O0 -g)
        add_link_options(--coverage)
    endif()
endif()

if(_san_flags)
    add_compile_options(${_san_flags})
endif()
if(_link_flags)
    add_link_options(${_link_flags})
endif()

# Library target
add_library(${PROJECT_NAME} SHARED
    src/library.cpp
)

# Set visibility for exported symbols
target_compile_definitions(${PROJECT_NAME} PRIVATE
    {{ cookiecutter.project_slug | upper }}_NATIVE_EXPORTS
)

target_include_directories(${PROJECT_NAME} PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:include>
)

target_compile_features(${PROJECT_NAME} PUBLIC cxx_std_23)

# Set library output name without lib prefix on some platforms
set_target_properties(${PROJECT_NAME} PROPERTIES
    OUTPUT_NAME "${PROJECT_NAME}"
    VERSION ${PROJECT_VERSION}
    SOVERSION 1
)

# Testing
include(CTest)
if(BUILD_TESTING)
    enable_testing()
    add_subdirectory(tests)
endif()
