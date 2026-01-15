"""Major version extraction logic per tool type.

Different tools have different conventions for what constitutes a "major version":
- Python: X.Y is major (3.12.x and 3.13.x are different major versions)
- Node.js: X is major (20.x.x and 22.x.x are different major versions)
- Java: X is major (17.x.x and 21.x.x are different major versions)
"""

from typing import Callable

# Type alias for major version extractor functions
MajorVersionExtractor = Callable[[tuple[int, ...]], tuple[int, ...]]


def _major_only(v: tuple[int, ...]) -> tuple[int, ...]:
    """Extract first component as major version (X in X.Y.Z)."""
    return v[:1] if v else ()


def _major_minor(v: tuple[int, ...]) -> tuple[int, ...]:
    """Extract first two components as major version (X.Y in X.Y.Z)."""
    return v[:2] if len(v) >= 2 else v


# Registry mapping tool names to their major version extraction logic
MAJOR_VERSION_EXTRACTORS: dict[str, MajorVersionExtractor] = {
    # Python: X.Y is major
    "python": _major_minor,
    "python3": _major_minor,
    # Node.js: X is major
    "node": _major_only,
    "nodejs": _major_only,
    "node-js": _major_only,
    # Java/OpenJDK: X is major
    "java": _major_only,
    "openjdk": _major_only,
    "jdk": _major_only,
    # Compilers: X is major
    "gcc": _major_only,
    "g++": _major_only,
    "clang": _major_only,
    "clang++": _major_only,
    "llvm": _major_only,
    # Ruby: X.Y is major
    "ruby": _major_minor,
    # Go: X.Y is major (1.21.x and 1.22.x are different)
    "go": _major_minor,
    "golang": _major_minor,
    # Rust: X.Y is major
    "rust": _major_minor,
    "rustc": _major_minor,
    # CMake: X.Y is major
    "cmake": _major_minor,
    # Ninja: X.Y is major
    "ninja": _major_minor,
}


def get_major_version(
    tool_name: str, version_tuple: tuple[int, ...]
) -> tuple[int, ...]:
    """Extract major version for a tool.

    Uses tool-specific logic when available, defaults to X.Y as major version.
    """
    extractor = MAJOR_VERSION_EXTRACTORS.get(tool_name.lower(), _major_minor)
    return extractor(version_tuple)
