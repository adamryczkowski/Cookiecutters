"""Tests for cookiecutter_hooks.features module."""

from __future__ import annotations

from pathlib import Path

import pytest

from cookiecutter_hooks.features import FeatureManager, _parse_bool


class TestParseBool:
    """Tests for the _parse_bool helper function."""

    def test_bool_true(self) -> None:
        assert _parse_bool(True) is True

    def test_bool_false(self) -> None:
        assert _parse_bool(False) is False

    def test_string_true_variations(self) -> None:
        assert _parse_bool("true") is True
        assert _parse_bool("True") is True
        assert _parse_bool("TRUE") is True
        assert _parse_bool("yes") is True
        assert _parse_bool("Yes") is True
        assert _parse_bool("YES") is True
        assert _parse_bool("1") is True
        assert _parse_bool("y") is True
        assert _parse_bool("Y") is True

    def test_string_false_variations(self) -> None:
        assert _parse_bool("false") is False
        assert _parse_bool("False") is False
        assert _parse_bool("no") is False
        assert _parse_bool("0") is False
        assert _parse_bool("n") is False
        assert _parse_bool("") is False

    def test_numeric_values(self) -> None:
        assert _parse_bool(1) is True
        assert _parse_bool(0) is False
        assert _parse_bool(1.0) is True
        assert _parse_bool(0.0) is False
        assert _parse_bool(-1) is True

    def test_none_and_other(self) -> None:
        assert _parse_bool(None) is False
        assert _parse_bool([]) is False
        assert _parse_bool({}) is False


class TestFeatureManagerInit:
    """Tests for FeatureManager initialization."""

    def test_init_with_no_features(self, tmp_path: Path) -> None:
        manager = FeatureManager(tmp_path)
        assert manager.root == tmp_path
        assert manager.removed_files == []
        assert manager.removed_dirs == []
        assert manager.errors == []

    def test_init_with_features(self, tmp_path: Path) -> None:
        features = {"spack": True, "mise": False}
        manager = FeatureManager(tmp_path, features)
        assert manager.is_enabled("spack") is True
        assert manager.is_enabled("mise") is False

    def test_init_parses_string_features(self, tmp_path: Path) -> None:
        features = {"spack": "true", "mise": "false", "mamba": "yes"}
        manager = FeatureManager(tmp_path, features)
        assert manager.is_enabled("spack") is True
        assert manager.is_enabled("mise") is False
        assert manager.is_enabled("mamba") is True


class TestFeatureManagerIsEnabled:
    """Tests for FeatureManager.is_enabled method."""

    def test_returns_true_for_enabled_feature(self, tmp_path: Path) -> None:
        manager = FeatureManager(tmp_path, {"spack": True})
        assert manager.is_enabled("spack") is True

    def test_returns_false_for_disabled_feature(self, tmp_path: Path) -> None:
        manager = FeatureManager(tmp_path, {"spack": False})
        assert manager.is_enabled("spack") is False

    def test_returns_false_for_unknown_feature(self, tmp_path: Path) -> None:
        manager = FeatureManager(tmp_path, {"spack": True})
        assert manager.is_enabled("unknown") is False


class TestFeatureManagerSetFeature:
    """Tests for FeatureManager.set_feature method."""

    def test_set_feature_true(self, tmp_path: Path) -> None:
        manager = FeatureManager(tmp_path)
        manager.set_feature("spack", True)
        assert manager.is_enabled("spack") is True

    def test_set_feature_false(self, tmp_path: Path) -> None:
        manager = FeatureManager(tmp_path)
        manager.set_feature("spack", False)
        assert manager.is_enabled("spack") is False

    def test_set_feature_string(self, tmp_path: Path) -> None:
        manager = FeatureManager(tmp_path)
        manager.set_feature("spack", "yes")
        assert manager.is_enabled("spack") is True

    def test_set_feature_overwrite(self, tmp_path: Path) -> None:
        manager = FeatureManager(tmp_path, {"spack": True})
        manager.set_feature("spack", False)
        assert manager.is_enabled("spack") is False


class TestFeatureManagerRemoveFiles:
    """Tests for FeatureManager.remove_files method."""

    def test_removes_existing_file(self, tmp_path: Path) -> None:
        test_file = tmp_path / "spack.yaml"
        test_file.touch()

        manager = FeatureManager(tmp_path)
        messages = manager.remove_files(["spack.yaml"])

        assert not test_file.exists()
        assert "spack.yaml" in manager.removed_files
        assert len(messages) == 1
        assert "Removed file" in messages[0]

    def test_removes_multiple_files(self, tmp_path: Path) -> None:
        file1 = tmp_path / "spack.yaml"
        file2 = tmp_path / "mise.toml"
        file1.touch()
        file2.touch()

        manager = FeatureManager(tmp_path)
        messages = manager.remove_files(["spack.yaml", "mise.toml"])

        assert not file1.exists()
        assert not file2.exists()
        assert len(manager.removed_files) == 2
        assert len(messages) == 2

    def test_removes_nested_file(self, tmp_path: Path) -> None:
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        test_file = scripts_dir / "spack-ensure.sh"
        test_file.touch()

        manager = FeatureManager(tmp_path)
        messages = manager.remove_files(["scripts/spack-ensure.sh"])

        assert not test_file.exists()
        assert "scripts/spack-ensure.sh" in manager.removed_files
        assert len(messages) == 1

    def test_skips_nonexistent_file(self, tmp_path: Path) -> None:
        manager = FeatureManager(tmp_path)
        messages = manager.remove_files(["nonexistent.txt"])

        assert len(messages) == 0
        assert len(manager.removed_files) == 0

    def test_removes_directory(self, tmp_path: Path) -> None:
        test_dir = tmp_path / "scripts"
        test_dir.mkdir()
        (test_dir / "file.sh").touch()

        manager = FeatureManager(tmp_path)
        messages = manager.remove_files(["scripts"])

        assert not test_dir.exists()
        assert "scripts" in manager.removed_dirs
        assert len(messages) == 1
        assert "Removed directory" in messages[0]


class TestFeatureManagerRemoveEmptyDirs:
    """Tests for FeatureManager.remove_empty_dirs method."""

    def test_removes_empty_directory(self, tmp_path: Path) -> None:
        empty_dir = tmp_path / "scripts"
        empty_dir.mkdir()

        manager = FeatureManager(tmp_path)
        messages = manager.remove_empty_dirs(["scripts"])

        assert not empty_dir.exists()
        assert "scripts" in manager.removed_dirs
        assert len(messages) == 1
        assert "Removed empty directory" in messages[0]

    def test_skips_nonempty_directory(self, tmp_path: Path) -> None:
        nonempty_dir = tmp_path / "scripts"
        nonempty_dir.mkdir()
        (nonempty_dir / "file.sh").touch()

        manager = FeatureManager(tmp_path)
        messages = manager.remove_empty_dirs(["scripts"])

        assert nonempty_dir.exists()
        assert len(manager.removed_dirs) == 0
        assert len(messages) == 0

    def test_skips_nonexistent_directory(self, tmp_path: Path) -> None:
        manager = FeatureManager(tmp_path)
        messages = manager.remove_empty_dirs(["nonexistent"])

        assert len(messages) == 0
        assert len(manager.removed_dirs) == 0

    def test_skips_file_path(self, tmp_path: Path) -> None:
        test_file = tmp_path / "file.txt"
        test_file.touch()

        manager = FeatureManager(tmp_path)
        messages = manager.remove_empty_dirs(["file.txt"])

        assert test_file.exists()
        assert len(messages) == 0


class TestFeatureManagerRemoveFeatureFiles:
    """Tests for FeatureManager.remove_feature_files method."""

    def test_removes_files_when_feature_disabled(self, tmp_path: Path) -> None:
        test_file = tmp_path / "spack.yaml"
        test_file.touch()

        manager = FeatureManager(tmp_path, {"spack": False})
        messages = manager.remove_feature_files("spack", ["spack.yaml"])

        assert not test_file.exists()
        assert len(messages) == 1

    def test_keeps_files_when_feature_enabled(self, tmp_path: Path) -> None:
        test_file = tmp_path / "spack.yaml"
        test_file.touch()

        manager = FeatureManager(tmp_path, {"spack": True})
        messages = manager.remove_feature_files("spack", ["spack.yaml"])

        assert test_file.exists()
        assert len(messages) == 0

    def test_removes_files_and_empty_dirs(self, tmp_path: Path) -> None:
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        test_file = scripts_dir / "spack-ensure.sh"
        test_file.touch()

        manager = FeatureManager(tmp_path, {"spack": False})
        messages = manager.remove_feature_files(
            "spack", ["scripts/spack-ensure.sh"], dirs=["scripts"]
        )

        assert not test_file.exists()
        assert not scripts_dir.exists()
        assert len(messages) == 2

    def test_keeps_nonempty_dirs(self, tmp_path: Path) -> None:
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        spack_file = scripts_dir / "spack-ensure.sh"
        other_file = scripts_dir / "other.sh"
        spack_file.touch()
        other_file.touch()

        manager = FeatureManager(tmp_path, {"spack": False})
        messages = manager.remove_feature_files(
            "spack", ["scripts/spack-ensure.sh"], dirs=["scripts"]
        )

        assert not spack_file.exists()
        assert scripts_dir.exists()
        assert other_file.exists()
        assert len(messages) == 1

    def test_unknown_feature_treated_as_disabled(self, tmp_path: Path) -> None:
        test_file = tmp_path / "spack.yaml"
        test_file.touch()

        manager = FeatureManager(tmp_path)
        messages = manager.remove_feature_files("spack", ["spack.yaml"])

        assert not test_file.exists()
        assert len(messages) == 1


class TestFeatureManagerGetSummary:
    """Tests for FeatureManager.get_summary method."""

    def test_empty_summary_when_no_operations(self, tmp_path: Path) -> None:
        manager = FeatureManager(tmp_path)
        summary = manager.get_summary()
        assert len(summary) == 0

    def test_summary_includes_removed_files(self, tmp_path: Path) -> None:
        test_file = tmp_path / "spack.yaml"
        test_file.touch()

        manager = FeatureManager(tmp_path)
        manager.remove_files(["spack.yaml"])
        summary = manager.get_summary()

        assert len(summary) == 1
        assert "1 file(s)" in summary[0]

    def test_summary_includes_removed_dirs(self, tmp_path: Path) -> None:
        test_dir = tmp_path / "scripts"
        test_dir.mkdir()

        manager = FeatureManager(tmp_path)
        manager.remove_empty_dirs(["scripts"])
        summary = manager.get_summary()

        assert len(summary) == 1
        assert "1 directory(ies)" in summary[0]

    def test_summary_includes_all_operations(self, tmp_path: Path) -> None:
        test_file = tmp_path / "spack.yaml"
        test_file.touch()
        test_dir = tmp_path / "scripts"
        test_dir.mkdir()

        manager = FeatureManager(tmp_path)
        manager.remove_files(["spack.yaml"])
        manager.remove_empty_dirs(["scripts"])
        summary = manager.get_summary()

        assert len(summary) == 2


class TestFeatureManagerErrorHandling:
    """Tests for FeatureManager error handling."""

    def test_records_error_on_permission_denied(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        test_file = tmp_path / "protected.txt"
        test_file.touch()

        # Mock Path.unlink at the class level
        original_unlink = Path.unlink

        def mock_unlink(self: Path, missing_ok: bool = False) -> None:
            if self.name == "protected.txt":
                raise PermissionError("Permission denied")
            return original_unlink(self, missing_ok=missing_ok)

        monkeypatch.setattr(Path, "unlink", mock_unlink)

        manager = FeatureManager(tmp_path)
        messages = manager.remove_files(["protected.txt"])

        assert test_file.exists()
        assert len(manager.errors) == 1
        assert "Permission denied" in manager.errors[0]
        assert len(messages) == 1
        assert "Failed" in messages[0]
