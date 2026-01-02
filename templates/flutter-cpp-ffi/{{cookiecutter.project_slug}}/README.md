# {{ cookiecutter.project_name }}

{{ cookiecutter.project_description }}

## Overview

This is a Flutter application with C++23 native code integration via FFI (Foreign Function Interface). The project is designed for **Android-only** deployment and includes:

- Flutter UI layer with Material Design 3
- C++23 native code for performance-critical operations
- FFI bindings generated with `ffigen`
- Comprehensive testing infrastructure
- Pre-commit hooks for code quality
- Justfile-based workflow automation
{%- if cookiecutter.use_riverpod == 'y' %}
- Riverpod for state management
{%- endif %}
{%- if cookiecutter.use_go_router == 'y' %}
- GoRouter for declarative navigation
{%- endif %}

## Prerequisites

### Option 1: Use mise (Recommended)

This project uses [mise-en-place](https://mise.jdx.dev/) for project-local tool version management. Mise installs all required tools locally to the project, similar to Python venv or Node's nvm.

**Install mise first:**
```bash
curl https://mise.run | sh
# Or: pipx install mise
# Or: brew install mise
```

**Then activate mise in your shell:**
```bash
eval "$(mise activate bash)"  # Add to ~/.bashrc for permanent activation
```

### Option 2: Manual Installation

If you prefer to manage tools manually:

- Flutter SDK {{ cookiecutter.flutter_version }}+
- Dart SDK {{ cookiecutter.dart_version }}+
- Android SDK with NDK r27+
- CMake 3.22+
- LLVM/Clang 17+ (for C++23 support and ffigen)
- [just](https://github.com/casey/just) command runner
- [pre-commit](https://pre-commit.com/)

## Quick Start

### With mise (Recommended)

```bash
# Install all tools via mise (Flutter, Android SDK, CMake, etc.)
just mise-install

# Install Android SDK components (NDK, platform, build-tools)
just mise-android-sdk

# Full setup: tools + deps + pre-commit hooks
just setup-full

# Check environment health
just doctor

# Run the app
just run
```

### Without mise

```bash
# Setup development environment (assumes tools already installed)
just setup

# Build native C++ library (for host testing)
just build-native

# Run the app
just run

# Run all tests
just test-all
```

## Project Structure

```
{{ cookiecutter.project_slug }}/
├── android/                          # Android platform code
│   ├── app/
│   │   ├── src/main/
│   │   │   ├── cpp/                  # Android NDK CMake config
│   │   │   ├── kotlin/               # Kotlin platform code
│   │   │   └── AndroidManifest.xml
│   │   └── build.gradle.kts
│   └── build.gradle.kts
├── lib/                              # Dart/Flutter source
│   ├── src/
│   │   ├── core/                     # Core utilities
│   │   ├── features/                 # Feature modules
│   │   ├── ffi/                      # FFI bindings
{%- if cookiecutter.use_go_router == 'y' %}
│   │   ├── routing/                  # GoRouter configuration
{%- endif %}
│   │   └── widgets/                  # Reusable widgets
│   └── main.dart
├── native/                           # C++ native code
│   ├── include/                      # Public headers
│   ├── src/                          # Implementation
│   ├── tests/                        # C++ unit tests
│   └── CMakeLists.txt
├── test/                             # Dart unit tests
├── integration_test/                 # Integration tests
├── golden_test/                      # Golden/snapshot tests
├── assets/                           # App assets
├── .pre-commit-config.yaml
├── analysis_options.yaml
├── ffigen.yaml
├── justfile
├── mise.toml                         # Tool version management (mise)
├── pubspec.yaml
└── README.md
```

## Available Commands

Run `just --list` to see all available commands:

### Mise (Tool Version Management)
- `just mise-install` - Install all tools via mise (Flutter, Android SDK, CMake, etc.)
- `just mise-android-sdk` - Install Android SDK components (NDK, platform, build-tools)
- `just mise-doctor` - Check mise tool versions and health
- `just mise-activate` - Print mise activation command for your shell

### Setup & Dependencies
- `just setup-full` - Full setup: mise tools + Android SDK + Flutter deps + pre-commit
- `just setup` - Setup development environment (assumes tools already installed)
- `just install-deps` - Install Flutter dependencies
- `just install-hooks` - Install pre-commit hooks
- `just doctor` - Check development environment health

### Building
- `just build-native` - Build native C++ library for host
- `just build-native-android [arch]` - Build for Android (default: arm64-v8a)
- `just build-android-debug` - Build debug APK
- `just build-android-release` - Build release APK
- `just build-android-bundle` - Build Android App Bundle

### Testing
- `just test` - Run Flutter unit tests
- `just test-native` - Run C++ unit tests
- `just test-widget` - Run widget tests
- `just test-golden` - Run golden tests
- `just test-integration` - Run integration tests
- `just test-all` - Run all tests
- `just test-coverage` - Run tests with coverage

### Code Quality
- `just format` - Format all code
- `just analyze` - Analyze Dart code
- `just validate` - Run all pre-commit hooks

### FFI
- `just generate-ffi` - Regenerate FFI bindings

### Sanitizers & Coverage
- `just asan-ubsan` - Run C++ tests with AddressSanitizer
- `just coverage-native` - Generate C++ coverage report

### Cleanup
- `just clean` - Clean build artifacts

## FFI Bindings

The FFI bindings are generated from C headers using `ffigen`. To regenerate:

```bash
just generate-ffi
```

The configuration is in `ffigen.yaml`. Note that ffigen only supports C headers,
so C++ code must expose a C-compatible API using `extern "C"`.

## Native Library

The native C++ library is located in `native/`. It uses C++23 and includes:

- Header file: `native/include/{{ cookiecutter.project_slug }}.h`
- Implementation: `native/src/library.cpp`
- Tests: `native/tests/`

### Building for Android

The Android build uses the NDK's CMake toolchain. The configuration is in:
- `android/app/build.gradle.kts` - Gradle configuration
- `android/app/src/main/cpp/CMakeLists.txt` - CMake configuration

## Testing

### Flutter Tests
```bash
just test           # Unit tests
just test-widget    # Widget tests
just test-golden    # Golden tests
just test-coverage  # With coverage
```

### C++ Tests
```bash
just test-native    # Run GoogleTest tests
just asan-ubsan     # With sanitizers
```

## Code Quality

Pre-commit hooks are configured for:
- Dart formatting and analysis
- C++ formatting (clang-format) and static analysis (cppcheck)
- YAML/JSON validation
- Secret scanning
- Typo checking

Run all hooks:
```bash
just validate
```

## Configuration

### Android SDK Versions
- Minimum SDK: {{ cookiecutter.min_android_sdk }}
- Target SDK: {{ cookiecutter.target_android_sdk }}

### Dependencies
{%- if cookiecutter.use_riverpod == 'y' %}
- flutter_riverpod: ^{{ cookiecutter._flutter_riverpod_version }}
{%- endif %}
{%- if cookiecutter.use_go_router == 'y' %}
- go_router: ^{{ cookiecutter._go_router_version }}
{%- endif %}
- ffi: ^{{ cookiecutter._ffi_version }}
- ffigen: ^{{ cookiecutter._ffigen_version }} (dev)

## Author

{{ cookiecutter.author_name }} <{{ cookiecutter.author_email }}>

## License

MIT License - See LICENSE file for details.
