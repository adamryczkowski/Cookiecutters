"""Tests for major version extraction logic."""

import pytest

from spack_version_discovery.major_version import get_major_version


class TestGetMajorVersion:
    """Tests for get_major_version function."""

    @pytest.mark.parametrize(
        "tool_name,version_tuple,expected",
        [
            # Python: X.Y is major
            ("python", (3, 12, 5), (3, 12)),
            ("python", (3, 13, 0), (3, 13)),
            ("python3", (3, 12, 5), (3, 12)),
            # Node.js: X is major
            ("node", (20, 5, 1), (20,)),
            ("node", (22, 0, 0), (22,)),
            ("nodejs", (18, 12, 1), (18,)),
            ("node-js", (20, 5, 1), (20,)),
            # Java/OpenJDK: X is major
            ("java", (21, 0, 3), (21,)),
            ("openjdk", (17, 0, 8), (17,)),
            ("jdk", (11, 0, 20), (11,)),
            # Compilers: X is major
            ("gcc", (14, 2, 0), (14,)),
            ("gcc", (15, 1, 0), (15,)),
            ("clang", (18, 1, 8), (18,)),
            ("llvm", (17, 0, 6), (17,)),
            # Ruby: X.Y is major
            ("ruby", (3, 3, 0), (3, 3)),
            ("ruby", (3, 2, 2), (3, 2)),
            # Go: X.Y is major
            ("go", (1, 21, 5), (1, 21)),
            ("go", (1, 22, 0), (1, 22)),
            ("golang", (1, 21, 5), (1, 21)),
            # Rust: X.Y is major
            ("rust", (1, 75, 0), (1, 75)),
            ("rustc", (1, 76, 0), (1, 76)),
            # CMake: X.Y is major
            ("cmake", (3, 28, 3), (3, 28)),
            # Ninja: X.Y is major
            ("ninja", (1, 11, 1), (1, 11)),
            # Unknown tool defaults to X.Y
            ("unknown_tool", (1, 2, 3), (1, 2)),
        ],
    )
    def test_major_version_extraction(
        self, tool_name: str, version_tuple: tuple, expected: tuple
    ):
        result = get_major_version(tool_name, version_tuple)
        assert result == expected

    def test_empty_version_tuple(self):
        result = get_major_version("python", ())
        assert result == ()

    def test_single_component_version(self):
        result = get_major_version("python", (3,))
        assert result == (3,)

    def test_case_insensitive(self):
        result = get_major_version("PYTHON", (3, 12, 5))
        assert result == (3, 12)
