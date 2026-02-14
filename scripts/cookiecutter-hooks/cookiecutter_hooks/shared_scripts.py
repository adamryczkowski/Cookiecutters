"""Manages identical shell scripts for generated projects."""

from __future__ import annotations

import json
import stat
from pathlib import Path
from typing import ClassVar

from .shared_file_manager import SharedFileManager
from .verify_manifest import VerifyResult, compute_sha256


class SharedScriptManager(SharedFileManager):
    """Manages identical shell scripts for generated projects.

    Copies scripts from the central shared-scripts directory to the
    generated project, with optional checksum verification. Scripts
    are automatically made executable after copying.
    """

    AVAILABLE_SCRIPTS: ClassVar[dict[str, str]] = {
        "check-remote-ahead.sh": "Check if remote branch is ahead",
        "run-in-env.sh": "Run command in project environment",
        "mamba-ensure.sh": "Ensure mamba environment is ready",
        "rust-ensure.sh": "Ensure Rust toolchain is ready",
    }

    def get_default_source_dir(self) -> Path:
        """Return path to shared-scripts directory."""
        return Path(__file__).parent.parent.parent / "shared-scripts"

    def get_available_files(self) -> dict[str, str]:
        """Return available scripts."""
        return self.AVAILABLE_SCRIPTS

    def copy_file(
        self,
        file_name: str,
        target_subdir: str,
    ) -> bool:
        """Copy a single script to the project and make it executable.

        Args:
            file_name: Name of script from get_available_files()
            target_subdir: Subdirectory within project_root

        Returns:
            True if copied successfully
        """
        # Use parent's copy logic
        success = super().copy_file(file_name, target_subdir)

        if success:
            # Make the script executable
            target_path = self._project_root / target_subdir / file_name
            self._make_executable(target_path)

        return success

    def _make_executable(self, path: Path) -> None:
        """Make a file executable by owner, group, and others."""
        current_mode = path.stat().st_mode
        # Add execute permission for owner, group, and others
        new_mode = current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
        path.chmod(new_mode)

    def verify_checksums(self) -> VerifyResult:
        """Verify copied scripts match manifest checksums.

        Only verifies files that were actually copied by this manager.

        Returns:
            VerifyResult with lists of valid, invalid, and missing files.
        """
        result = VerifyResult()

        # Load manifest
        manifest_path = self._source_dir / "manifest.json"
        if not manifest_path.exists():
            # If no manifest, we can't verify - treat all copied as valid
            for path in self._copied_files:
                result.valid.append(path.name)
            return result

        with manifest_path.open() as f:
            manifest = json.load(f)

        manifest_files = manifest.get("files", {})

        # Only verify files that were copied
        for copied_path in self._copied_files:
            file_name = copied_path.name

            if file_name not in manifest_files:
                # File not in manifest, skip verification
                result.valid.append(file_name)
                continue

            expected_hash = manifest_files[file_name]["sha256"]

            if not copied_path.exists():
                result.missing.append(file_name)
                continue

            actual_hash = compute_sha256(copied_path)

            if actual_hash == expected_hash:
                result.valid.append(file_name)
            else:
                result.invalid.append((file_name, expected_hash, actual_hash))

        return result
