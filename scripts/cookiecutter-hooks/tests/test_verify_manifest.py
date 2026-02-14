"""Tests for verify_manifest module."""

import hashlib
import json
from pathlib import Path

import pytest
from cookiecutter_hooks.verify_manifest import (
    ManifestError,
    compute_sha256,
    load_manifest,
    verify_manifest,
)


class TestComputeSha256:
    """Tests for compute_sha256 function."""

    def test_computes_correct_hash(self, tmp_path: Path) -> None:
        """Verify SHA256 hash is computed correctly."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello world\n")

        result = compute_sha256(test_file)

        # Verify against known hash
        expected = hashlib.sha256(b"hello world\n").hexdigest()
        assert result == expected

    def test_raises_for_missing_file(self, tmp_path: Path) -> None:
        """Verify FileNotFoundError for missing file."""
        missing = tmp_path / "missing.txt"

        with pytest.raises(FileNotFoundError):
            compute_sha256(missing)


class TestLoadManifest:
    """Tests for load_manifest function."""

    def test_loads_valid_manifest(self, tmp_path: Path) -> None:
        """Verify valid manifest is loaded correctly."""
        manifest_path = tmp_path / "manifest.json"
        manifest_data = {
            "version": "1.0.0",
            "files": {
                "test.sh": {
                    "sha256": "abc123",
                    "description": "Test script",
                }
            },
        }
        manifest_path.write_text(json.dumps(manifest_data))

        result = load_manifest(manifest_path)

        assert result == manifest_data

    def test_raises_for_missing_manifest(self, tmp_path: Path) -> None:
        """Verify ManifestError for missing manifest."""
        missing = tmp_path / "missing.json"

        with pytest.raises(ManifestError, match="Manifest file not found"):
            load_manifest(missing)

    def test_raises_for_invalid_json(self, tmp_path: Path) -> None:
        """Verify ManifestError for invalid JSON."""
        invalid = tmp_path / "invalid.json"
        invalid.write_text("not valid json {")

        with pytest.raises(ManifestError, match="Invalid JSON"):
            load_manifest(invalid)

    def test_raises_for_missing_files_key(self, tmp_path: Path) -> None:
        """Verify ManifestError when 'files' key is missing."""
        manifest_path = tmp_path / "manifest.json"
        manifest_path.write_text('{"version": "1.0.0"}')

        with pytest.raises(ManifestError, match="Missing 'files' key"):
            load_manifest(manifest_path)


class TestVerifyManifest:
    """Tests for verify_manifest function."""

    def test_all_files_valid(self, tmp_path: Path) -> None:
        """Verify success when all files match checksums."""
        # Create test file
        test_file = tmp_path / "test.sh"
        test_file.write_text("#!/bin/bash\necho hello\n")
        checksum = compute_sha256(test_file)

        # Create manifest
        manifest_path = tmp_path / "manifest.json"
        manifest_data = {
            "version": "1.0.0",
            "files": {
                "test.sh": {
                    "sha256": checksum,
                    "description": "Test script",
                }
            },
        }
        manifest_path.write_text(json.dumps(manifest_data))

        result = verify_manifest(manifest_path)

        assert result.success is True
        assert result.valid == ["test.sh"]
        assert result.invalid == []
        assert result.missing == []

    def test_missing_file(self, tmp_path: Path) -> None:
        """Verify failure when file is missing."""
        manifest_path = tmp_path / "manifest.json"
        manifest_data = {
            "version": "1.0.0",
            "files": {
                "missing.sh": {
                    "sha256": "abc123",
                    "description": "Missing script",
                }
            },
        }
        manifest_path.write_text(json.dumps(manifest_data))

        result = verify_manifest(manifest_path)

        assert result.success is False
        assert result.valid == []
        assert result.missing == ["missing.sh"]

    def test_checksum_mismatch(self, tmp_path: Path) -> None:
        """Verify failure when checksum doesn't match."""
        # Create test file
        test_file = tmp_path / "test.sh"
        test_file.write_text("#!/bin/bash\necho hello\n")

        # Create manifest with wrong checksum
        manifest_path = tmp_path / "manifest.json"
        manifest_data = {
            "version": "1.0.0",
            "files": {
                "test.sh": {
                    "sha256": "wrong_checksum",
                    "description": "Test script",
                }
            },
        }
        manifest_path.write_text(json.dumps(manifest_data))

        result = verify_manifest(manifest_path)

        assert result.success is False
        assert result.valid == []
        assert len(result.invalid) == 1
        assert result.invalid[0][0] == "test.sh"
        assert result.invalid[0][1] == "wrong_checksum"  # expected
        # actual checksum is the third element

    def test_mixed_results(self, tmp_path: Path) -> None:
        """Verify mixed valid/invalid/missing results."""
        # Create valid file
        valid_file = tmp_path / "valid.sh"
        valid_file.write_text("#!/bin/bash\necho valid\n")
        valid_checksum = compute_sha256(valid_file)

        # Create invalid file
        invalid_file = tmp_path / "invalid.sh"
        invalid_file.write_text("#!/bin/bash\necho invalid\n")

        # Create manifest
        manifest_path = tmp_path / "manifest.json"
        manifest_data = {
            "version": "1.0.0",
            "files": {
                "valid.sh": {"sha256": valid_checksum, "description": "Valid"},
                "invalid.sh": {"sha256": "wrong", "description": "Invalid"},
                "missing.sh": {"sha256": "abc", "description": "Missing"},
            },
        }
        manifest_path.write_text(json.dumps(manifest_data))

        result = verify_manifest(manifest_path)

        assert result.success is False
        assert result.valid == ["valid.sh"]
        assert len(result.invalid) == 1
        assert result.invalid[0][0] == "invalid.sh"
        assert result.missing == ["missing.sh"]
