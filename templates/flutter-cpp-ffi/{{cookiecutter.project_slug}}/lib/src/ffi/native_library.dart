import 'dart:ffi';
import 'dart:io';

import 'bindings_generated.dart';

/// Wrapper class for the native C++ library.
///
/// This class provides a Dart-friendly interface to the native functions
/// exposed by the C++ library.
class NativeLibrary {
  NativeLibrary._();

  static final NativeBindings _bindings = NativeBindings(_loadLibrary());

  /// Loads the native library based on the current platform.
  static DynamicLibrary _loadLibrary() {
    const libraryName = '{{ cookiecutter.project_slug }}_native';

    if (Platform.isAndroid) {
      return DynamicLibrary.open('lib$libraryName.so');
    } else if (Platform.isLinux) {
      return DynamicLibrary.open('lib$libraryName.so');
    } else if (Platform.isMacOS) {
      return DynamicLibrary.open('lib$libraryName.dylib');
    } else if (Platform.isWindows) {
      return DynamicLibrary.open('$libraryName.dll');
    } else if (Platform.isIOS) {
      // On iOS, the library is statically linked
      return DynamicLibrary.process();
    } else {
      throw UnsupportedError(
        'Platform ${Platform.operatingSystem} is not supported',
      );
    }
  }

  /// Returns the platform version string from the native library.
  static String get platformVersion {
    return _bindings.get_platform_version().toString();
  }

  /// Adds two integers using the native library.
  ///
  /// This is a simple example function to demonstrate FFI usage.
  static int add(int a, int b) {
    return _bindings.add(a, b);
  }

  /// Multiplies two integers using the native library.
  static int multiply(int a, int b) {
    return _bindings.multiply(a, b);
  }

  /// Returns the library version as a string.
  static String get libraryVersion {
    return '0.1.0';
  }
}
