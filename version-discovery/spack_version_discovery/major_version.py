"""Major version extraction and normalization logic per tool type.

Different tools have different conventions for what constitutes a "major version":
- Python: X.Y is major (3.12.x and 3.13.x are different major versions)
- Node.js: X is major (20.x.x and 22.x.x are different major versions)
- Java: X is major (17.x.x and 21.x.x are different major versions)

Version Normalization:
Some tools have multiple versioning schemes that need to be normalized:
- Protobuf: Old scheme (3.x.y) and new scheme (x.y) coexist.
  Starting with v21.x, Google changed to per-language versioning.
  3.21.0 == 21.0, 3.29.3 == 29.3, etc.
  We normalize all protobuf versions to the new scheme for consistency.
"""

import re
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
    # Protoc: X is major (protobuf uses major version for compatibility)
    "protoc": _major_only,
    "protobuf": _major_only,
    # TeX Live: version IS the year (e.g., 2024), already a single number
    "texlive": _major_only,
    # pdf2svg: X.Y is major
    "pdf2svg": _major_minor,
}


def get_major_version(tool_name: str, version_tuple: tuple[int, ...]) -> tuple[int, ...]:
    """Extract major version for a tool.

    Uses tool-specific logic when available, defaults to X.Y as major version.
    """
    extractor = MAJOR_VERSION_EXTRACTORS.get(tool_name.lower(), _major_minor)
    return extractor(version_tuple)


# Version normalization for tools with multiple versioning schemes
# Maps tool name to a normalizer function that takes a version string
# and returns the normalized version string


def _normalize_protobuf_version(version: str) -> str:
    """Normalize protobuf version to new scheme (X.Y instead of 3.X.Y).

    Protobuf changed versioning starting with v21.x:
    - Old scheme: 3.21.0, 3.29.3, etc.
    - New scheme: 21.0, 29.3, 33.1, etc.

    The old 3.X.Y versions where X >= 21 map to X.Y in the new scheme.
    Versions < 21 (like 3.0.0, 3.15.8) are genuinely old versions and
    should NOT be normalized.

    Examples:
        3.29.3 -> 29.3 (X=29 >= 21, normalize)
        3.21.0 -> 21.0 (X=21 >= 21, normalize)
        3.15.8 -> 3.15.8 (X=15 < 21, keep as-is - genuinely old version)
        3.0.0 -> 3.0.0 (X=0 < 21, keep as-is - genuinely old version)
        33.1 -> 33.1 (already in new scheme)
        5.29.5 -> 29.5 (vcpkg uses 5.x.y scheme where X >= 21, normalize)
    """
    # Match patterns like 3.X.Y or 5.X.Y (old protobuf versioning)
    # where X >= 0 and Y >= 0
    match = re.match(r"^([35])\.(\d+)\.(\d+)(.*)$", version)
    if match:
        # group(1) is 3 or 5 (old major version prefix, not used)
        minor = int(match.group(2))  # X (as int for comparison)
        patch = match.group(3)  # Y
        suffix = match.group(4)  # any suffix like -rc1

        # Only normalize if the minor version is >= 21
        # This is when Google switched to the new versioning scheme
        if minor >= 21:
            return f"{minor}.{patch}{suffix}"
        # For versions < 21, keep the original format
        return version

    # Already in new scheme or unknown format, return as-is
    return version


VERSION_NORMALIZERS: dict[str, Callable[[str], str]] = {
    "protoc": _normalize_protobuf_version,
    "protobuf": _normalize_protobuf_version,
}


def normalize_version(tool_name: str, version: str) -> str:
    """Normalize a version string for a tool.

    Some tools have multiple versioning schemes that need to be unified.
    This function applies tool-specific normalization when available.

    Args:
        tool_name: Name of the tool
        version: Version string to normalize

    Returns:
        Normalized version string
    """
    normalizer = VERSION_NORMALIZERS.get(tool_name.lower())
    if normalizer:
        return normalizer(version)
    return version
