# Flutter + C++ FFI Template Features

## Overview

This cookiecutter template generates a production-ready Flutter project with C++23 native code integration via FFI (Foreign Function Interface), specifically designed for Android development.

## Template Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `project_name` | "My Flutter App" | Human-readable project name |
| `project_slug` | (derived) | Project directory name (lowercase, underscores) |
| `project_description` | "A Flutter application with C++ native code" | Project description |
| `author_name` | "Your Name" | Author's name |
| `author_email` | "your.email@example.com" | Author's email |
| `min_android_sdk` | "24" | Minimum Android SDK version |
| `target_android_sdk` | "35" | Target Android SDK version |
| `flutter_version` | "3.27.0" | Minimum Flutter version |
| `dart_version` | "3.6.0" | Minimum Dart version |
| `use_riverpod` | "y" / "n" | Include Riverpod for state management |
| `use_go_router` | "y" / "n" | Include GoRouter for navigation |

## Features

### Flutter

- **Material Design 3** - Modern UI with dynamic theming
- **Strict Dart Analysis** - Comprehensive linting with flutter_lints
- **State Management** - Optional Riverpod integration (v3.1.0)
- **Navigation** - Optional GoRouter integration (v17.0.1)
- **Testing** - Unit, widget, golden, and integration test setup

### C++ Native Code

- **C++23 Standard** - Modern C++ with full language support
- **CMake Build System** - Cross-platform build configuration
- **GoogleTest** - Unit testing framework (v1.15.2)
- **Sanitizers** - AddressSanitizer, UBSan, TSan, MSan support
- **Code Coverage** - gcovr/llvm-cov integration

### FFI Integration

- **ffigen** - Automatic binding generation (v20.1.1)
- **C-compatible API** - extern "C" headers for FFI compatibility
- **Platform Detection** - Automatic library loading per platform
- **Symbol Visibility** - Proper export macros for all platforms

### Android

- **Kotlin DSL** - Modern Gradle configuration
- **NDK Integration** - CMake-based native build
- **Multi-ABI Support** - armeabi-v7a, arm64-v8a, x86, x86_64
- **ProGuard** - Release build optimization

### Development Tools

- **Justfile** - Comprehensive task automation
- **Pre-commit** - Code quality hooks for Dart and C++
- **clang-format** - C++ code formatting
- **clang-tidy** - C++ static analysis
- **cppcheck** - Additional C++ analysis

## Project Structure

```
project_slug/
├── android/                    # Android platform code
│   ├── app/
│   │   ├── src/main/
│   │   │   ├── cpp/           # Android NDK CMake
│   │   │   ├── kotlin/        # Kotlin code
│   │   │   └── AndroidManifest.xml
│   │   └── build.gradle.kts
│   └── settings.gradle.kts
├── lib/                        # Dart/Flutter source
│   ├── src/
│   │   ├── features/          # Feature modules
│   │   ├── ffi/               # FFI bindings
│   │   └── routing/           # GoRouter (optional)
│   └── main.dart
├── native/                     # C++ native code
│   ├── include/               # Public headers
│   ├── src/                   # Implementation
│   ├── tests/                 # GoogleTest tests
│   └── CMakeLists.txt
├── test/                       # Flutter tests
├── golden_test/               # Golden tests
├── integration_test/          # Integration tests
├── .pre-commit-config.yaml
├── analysis_options.yaml
├── ffigen.yaml
├── justfile
└── pubspec.yaml
```

## Usage

### Generate Project

```bash
cookiecutter templates/flutter-cpp-ffi
```

### Quick Start

```bash
cd your_project
just setup          # Install dependencies and hooks
just build-native   # Build C++ library
just run            # Run the app
```

### Available Commands

Run `just --list` for all commands. Key commands:

- `just setup` - Full development environment setup
- `just build-native` - Build C++ for host
- `just build-native-android` - Build C++ for Android
- `just test` - Run Flutter tests
- `just test-native` - Run C++ tests
- `just test-all` - Run all tests
- `just format` - Format all code
- `just validate` - Run pre-commit hooks
- `just generate-ffi` - Regenerate FFI bindings

## Requirements

- Flutter SDK 3.27.0+
- Dart SDK 3.6.0+
- Android SDK with NDK r27+
- CMake 3.22+
- LLVM/Clang 17+ (for C++23 and ffigen)
- just command runner
- pre-commit

## Research Sources

This template was created based on research from:

- [Google Codelabs - Using FFI in a Flutter plugin](https://codelabs.developers.google.com/codelabs/flutter-ffigen)
- [pub.dev - ffigen 20.1.1](https://pub.dev/packages/ffigen)
- [Flutter Docs - Android C Interop](https://docs.flutter.dev/platform-integration/android/c-interop)
- [pub.dev - flutter_riverpod 3.1.0](https://pub.dev/packages/flutter_riverpod)
- [pub.dev - go_router 17.0.1](https://pub.dev/packages/go_router)

## Version

Template Version: 0.1.0
Created: December 30, 2025
