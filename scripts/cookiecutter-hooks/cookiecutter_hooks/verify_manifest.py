"""Verify manifest checksums for shared scripts.

This module provides functionality to verify that files match their
expected SHA256 checksums as specified in a manifest.json file.

Usage:
    python -m cookiecutter_hooks.verify_manifest <manifest_path>
"""

from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class ManifestError(Exception):
    """Error related to manifest loading or validation."""


@dataclass
class VerifyResult:
    """Result of manifest verification."""

    valid: list[str] = field(default_factory=list)
    invalid: list[tuple[str, str, str]] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)

    @property
    def success(self) -> bool:
        """True if all files are valid (no invalid or missing)."""
        return len(self.invalid) == 0 and len(self.missing) == 0


def compute_sha256(file_path: Path) -> str:
    """Compute SHA256 hash of a file.

    Args:
        file_path: Path to the file to hash.

    Returns:
        Hexadecimal SHA256 hash string.

    Raises:
        FileNotFoundError: If file does not exist.
    """
    sha256_hash = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256_hash.update(chunk)
    return sha256_hash.hexdigest()


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    """Load and validate a manifest file.

    Args:
        manifest_path: Path to the manifest.json file.

    Returns:
        Parsed manifest dictionary.

    Raises:
        ManifestError: If manifest is missing, invalid, or malformed.
    """
    if not manifest_path.exists():
        raise ManifestError(f"Manifest file not found: {manifest_path}")

    try:
        with manifest_path.open() as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ManifestError(f"Invalid JSON in manifest: {e}") from e

    if "files" not in data:
        raise ManifestError("Missing 'files' key in manifest")

    return data


def verify_manifest(manifest_path: Path) -> VerifyResult:
    """Verify all files in a manifest match their checksums.

    Args:
        manifest_path: Path to the manifest.json file.

    Returns:
        VerifyResult with lists of valid, invalid, and missing files.
    """
    manifest = load_manifest(manifest_path)
    manifest_dir = manifest_path.parent

    result = VerifyResult()

    for filename, file_info in manifest["files"].items():
        file_path = manifest_dir / filename
        expected_hash = file_info["sha256"]

        if not file_path.exists():
            result.missing.append(filename)
            continue

        actual_hash = compute_sha256(file_path)

        if actual_hash == expected_hash:
            result.valid.append(filename)
        else:
            result.invalid.append((filename, expected_hash, actual_hash))

    return result


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for manifest verification.

    Args:
        argv: Command line arguments (defaults to sys.argv[1:]).

    Returns:
        Exit code (0 for success, 1 for failure).
    """
    if argv is None:
        argv = sys.argv[1:]

    if len(argv) != 1:
        print("Usage: python -m cookiecutter_hooks.verify_manifest <manifest_path>")
        return 1

    manifest_path = Path(argv[0])

    try:
        result = verify_manifest(manifest_path)
    except ManifestError as e:
        print(f"Error: {e}")
        return 1

    # Print results
    if result.valid:
        print(f"✓ Valid files ({len(result.valid)}):")
        for filename in result.valid:
            print(f"  - {filename}")

    if result.missing:
        print(f"✗ Missing files ({len(result.missing)}):")
        for filename in result.missing:
            print(f"  - {filename}")

    if result.invalid:
        print(f"✗ Invalid checksums ({len(result.invalid)}):")
        for filename, expected, actual in result.invalid:
            print(f"  - {filename}")
            print(f"    expected: {expected}")
            print(f"    actual:   {actual}")

    if result.success:
        print("\n✓ All checksums verified successfully")
        return 0
    else:
        print("\n✗ Verification failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
