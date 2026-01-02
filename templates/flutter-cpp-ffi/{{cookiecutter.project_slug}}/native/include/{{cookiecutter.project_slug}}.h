/**
 * @file {{ cookiecutter.project_slug }}.h
 * @brief Public C API for {{ cookiecutter.project_name }} native library.
 *
 * This header exposes C-compatible functions that can be called from Dart
 * via FFI. All functions use C linkage to ensure symbol compatibility.
 *
 * @author {{ cookiecutter.author_name }}
 * @date 2025
 */

#ifndef {{ cookiecutter.project_slug | upper }}_H
#define {{ cookiecutter.project_slug | upper }}_H

#include <stdint.h>

// Platform-specific export macros
#if defined(_WIN32) || defined(_WIN64)
    #ifdef {{ cookiecutter.project_slug | upper }}_NATIVE_EXPORTS
        #define {{ cookiecutter.project_slug | upper }}_API __declspec(dllexport)
    #else
        #define {{ cookiecutter.project_slug | upper }}_API __declspec(dllimport)
    #endif
#else
    #ifdef {{ cookiecutter.project_slug | upper }}_NATIVE_EXPORTS
        #define {{ cookiecutter.project_slug | upper }}_API __attribute__((visibility("default"))) __attribute__((used))
    #else
        #define {{ cookiecutter.project_slug | upper }}_API
    #endif
#endif

#ifdef __cplusplus
extern "C" {
#endif

/**
 * @brief Adds two integers and returns the result.
 *
 * @param a First integer
 * @param b Second integer
 * @return Sum of a and b
 */
{{ cookiecutter.project_slug | upper }}_API int32_t add(int32_t a, int32_t b);

/**
 * @brief Multiplies two integers and returns the result.
 *
 * @param a First integer
 * @param b Second integer
 * @return Product of a and b
 */
{{ cookiecutter.project_slug | upper }}_API int32_t multiply(int32_t a, int32_t b);

/**
 * @brief Returns the platform version.
 *
 * @return Platform version as an integer (e.g., Android API level)
 */
{{ cookiecutter.project_slug | upper }}_API int32_t get_platform_version(void);

#ifdef __cplusplus
}
#endif

#endif // {{ cookiecutter.project_slug | upper }}_H
