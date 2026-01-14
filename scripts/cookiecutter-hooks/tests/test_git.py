"""Tests for cookiecutter_hooks.git module."""

from __future__ import annotations

import stat
from pathlib import Path

import pytest

from cookiecutter_hooks.git import ensure_executable_scripts, git_init


class TestGitInit:
    def test_skips_in_monorepo_context(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("MONOREPO_BUILDER", "1")
        success, message = git_init(tmp_path)
        assert success is True
        assert "SKIPPED (monorepo context)" in message
        assert not (tmp_path / ".git").exists()

    def test_skips_if_git_exists(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("MONOREPO_BUILDER", raising=False)
        (tmp_path / ".git").mkdir()
        success, message = git_init(tmp_path)
        assert success is True
        assert "SKIPPED (already exists)" in message

    def test_initializes_git_repo(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("MONOREPO_BUILDER", raising=False)
        monkeypatch.chdir(tmp_path)
        success, message = git_init(tmp_path)
        assert success is True
        assert "git init: OK" in message
        assert (tmp_path / ".git").exists()


class TestEnsureExecutableScripts:
    def test_makes_scripts_executable(self, tmp_path: Path) -> None:
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        script = scripts_dir / "test.sh"
        script.write_text("#!/bin/bash\necho hello")
        script.chmod(0o644)

        messages = ensure_executable_scripts(tmp_path)

        mode = script.stat().st_mode
        assert mode & stat.S_IXUSR
        assert mode & stat.S_IXGRP
        assert mode & stat.S_IXOTH
        assert len(messages) == 1
        assert "chmod +x" in messages[0]

    def test_skips_already_executable(self, tmp_path: Path) -> None:
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        script = scripts_dir / "test.sh"
        script.write_text("#!/bin/bash\necho hello")
        script.chmod(0o755)

        messages = ensure_executable_scripts(tmp_path)

        assert len(messages) == 0

    def test_handles_custom_patterns(self, tmp_path: Path) -> None:
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        script = bin_dir / "run.sh"
        script.write_text("#!/bin/bash\necho hello")
        script.chmod(0o644)

        messages = ensure_executable_scripts(tmp_path, patterns=["bin/*.sh"])

        mode = script.stat().st_mode
        assert mode & stat.S_IXUSR
        assert len(messages) == 1

    def test_handles_no_matching_files(self, tmp_path: Path) -> None:
        messages = ensure_executable_scripts(tmp_path)
        assert len(messages) == 0

    def test_handles_multiple_patterns(self, tmp_path: Path) -> None:
        scripts_dir = tmp_path / "scripts"
        scripts_dir.mkdir()
        script1 = scripts_dir / "test.sh"
        script1.write_text("#!/bin/bash")
        script1.chmod(0o644)

        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        script2 = bin_dir / "run.sh"
        script2.write_text("#!/bin/bash")
        script2.chmod(0o644)

        messages = ensure_executable_scripts(
            tmp_path, patterns=["scripts/*.sh", "bin/*.sh"]
        )

        assert len(messages) == 2
