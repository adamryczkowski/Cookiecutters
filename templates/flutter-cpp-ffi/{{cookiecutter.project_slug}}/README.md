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

**Mise provisions everything you need:**
- Flutter SDK {{ cookiecutter.flutter_version }}
- Android SDK (command-line tools 13.0)
- Android NDK r27
- CMake 3.22+
- LLVM/Clang 17+ (for C++23 support and ffigen)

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
# Full setup: mise tools + Android SDK + Flutter deps + pre-commit
# This single command does everything!
just setup-full

# Check environment health
just doctor

# Run the app
just run
```

**What `just setup-full` does:**
1. Installs all tools via mise (Flutter, Android SDK command-line tools, CMake, etc.)
2. Installs Android SDK components (NDK r27, platform {{ cookiecutter.target_android_sdk }}, build-tools)
3. Installs Flutter dependencies
4. Sets up pre-commit hooks

**Note:** Android SDK components are cached in `~/.local/share/mise/installs/android-sdk/13.0/` and shared across all projects using this template. First-time setup downloads ~2GB; subsequent projects reuse the cached components instantly.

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
- `just mise-android-sdk` - Install Android SDK components (NDK, platform, build-tools) with caching
- `just mise-doctor` - Check mise tool versions and health
- `just mise-activate` - Print mise activation command for your shell
- `just clean-android-sdk` - Remove local Android SDK activation script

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

## Android SDK Management

This project provisions the Android SDK automatically via mise, eliminating the need for a system-wide Android Studio installation.

### How It Works

1. **mise installs Android SDK command-line tools** (version 13.0) which includes `sdkmanager`
2. **`scripts/android-sdk-ensure.sh`** uses `sdkmanager` to install required components:
   - `platforms;android-{{ cookiecutter.target_android_sdk }}` - Target platform
   - `build-tools;35.0.0` - Latest build tools
   - `build-tools;28.0.3` - Required by Flutter
   - `ndk;27.2.12479018` - NDK r27 for C++ compilation
   - `cmdline-tools;latest` - Latest command-line tools
   - `platform-tools` - ADB and other tools

### Caching

SDK components are installed to `~/.local/share/mise/installs/android-sdk/13.0/` and shared across all projects. This means:
- First project setup downloads ~2GB of SDK components
- Subsequent projects detect existing components and skip downloads
- The `just doctor` command shows Android SDK status

### Manual SDK Management

```bash
# Install/update SDK components
just mise-android-sdk

# Check what's installed
just doctor

# Clean local activation script (components remain cached)
just clean-android-sdk
```

### Troubleshooting

If `flutter doctor` reports Android SDK issues:

1. Ensure mise is activated: `eval "$(mise activate bash)"`
2. Re-run SDK setup: `just mise-android-sdk`
3. Source the activation script: `source .android-sdk-activate.sh`
4. Check `just doctor` output for detailed status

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

## Upgrading Dependencies

The project provides recipes to upgrade various dependency categories. You can upgrade all dependencies at once or selectively upgrade specific categories.

### Upgrade all dependencies

To upgrade all project dependencies (Spack environment, Flutter packages, and pre-commit hooks):

```bash
just upgrade-dependencies
```

### Upgrade individual dependency categories

#### Spack dependencies

Re-concretizes and reinstalls the Spack environment to pick up updates within version constraints. This does not change pinned versions in `spack.yaml`; edit that file manually to upgrade major versions.

```bash
just upgrade-spack-dependencies
```

#### Flutter (pub) dependencies

Upgrades Flutter packages to their latest compatible versions:

```bash
just upgrade-flutter-dependencies
```

> **Note:** This upgrades dependencies within their version constraints. To upgrade to a new major version, edit `pubspec.yaml` first.

#### Pre-commit hooks

Updates `.pre-commit-config.yaml` with the newest hook versions (pinned to commit hashes for reproducibility):

```bash
just upgrade-pre-commit-dependencies
```

> **Note:** Upgrading pre-commit hooks may introduce new linting rules that require code changes. Run `just validate` after upgrading to check for any issues.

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
