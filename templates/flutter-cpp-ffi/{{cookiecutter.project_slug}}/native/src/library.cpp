/**
 * @file library.cpp
 * @brief Implementation of {{ cookiecutter.project_name }} native library.
 *
 * This file contains the C++ implementation of the native functions
 * exposed via the C API header.
 *
 * @author {{ cookiecutter.author_name }}
 * @date 2025
 */

#include "{{ cookiecutter.project_slug }}.h"

#include <cstdint>

#if defined(__ANDROID__)
#include <sys/system_properties.h>
#endif

extern "C" {

int32_t add(int32_t a, int32_t b) {
    return a + b;
}

int32_t multiply(int32_t a, int32_t b) {
    return a * b;
}

int32_t get_platform_version() {
#if defined(__ANDROID__)
    char sdk_version[PROP_VALUE_MAX];
    if (__system_property_get("ro.build.version.sdk", sdk_version) > 0) {
        return std::atoi(sdk_version);
    }
    return 0;
#elif defined(__linux__)
    return 1; // Linux
#elif defined(__APPLE__)
    return 2; // macOS/iOS
#elif defined(_WIN32) || defined(_WIN64)
    return 3; // Windows
#else
    return -1; // Unknown
#endif
}

} // extern "C"
