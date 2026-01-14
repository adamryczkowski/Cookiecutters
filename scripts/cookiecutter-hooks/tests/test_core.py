"""Tests for cookiecutter_hooks.core module."""

from __future__ import annotations

from pathlib import Path

import pytest

from cookiecutter_hooks.core import ensure_trailing_newlines, is_monorepo_context, run


class TestIsMonorepoContext:
    def test_returns_false_when_env_not_set(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("MONOREPO_BUILDER", raising=False)
        assert is_monorepo_context() is False

    def test_returns_false_when_env_is_zero(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("MONOREPO_BUILDER", "0")
        assert is_monorepo_context() is False

    def test_returns_true_when_env_is_one(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("MONOREPO_BUILDER", "1")
        assert is_monorepo_context() is True

    def test_returns_false_for_other_values(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("MONOREPO_BUILDER", "true")
        assert is_monorepo_context() is False


class TestRun:
    def test_successful_command(self) -> None:
        code, output = run(["echo", "hello"])
        assert code == 0
        assert "hello" in output

    def test_failed_command(self) -> None:
        code, output = run(["false"])
        assert code != 0

    def test_nonexistent_command(self) -> None:
        code, output = run(["nonexistent_command_12345"])
        assert code != 0
        assert output  # Should contain error message

    def test_command_with_env(self) -> None:
        code, output = run(["env"], env={"TEST_VAR": "test_value"})
        assert code == 0
        assert "TEST_VAR=test_value" in output


class TestEnsureTrailingNewlines:
    def test_adds_newline_when_missing(self, tmp_path: Path) -> None:
        test_file = tmp_path / "justfile"
        test_file.write_bytes(b"content without newline")

        messages = ensure_trailing_newlines(tmp_path, ["justfile"])

        assert test_file.read_bytes() == b"content without newline\n"
        assert len(messages) == 1
        assert "Added trailing newline" in messages[0]

    def test_removes_extra_newlines(self, tmp_path: Path) -> None:
        test_file = tmp_path / "justfile"
        test_file.write_bytes(b"content\n\n\n")

        messages = ensure_trailing_newlines(tmp_path, ["justfile"])

        assert test_file.read_bytes() == b"content\n"
        assert len(messages) == 1
        assert "Removed extra trailing newlines" in messages[0]

    def test_no_change_when_correct(self, tmp_path: Path) -> None:
        test_file = tmp_path / "justfile"
        test_file.write_bytes(b"content\n")

        messages = ensure_trailing_newlines(tmp_path, ["justfile"])

        assert test_file.read_bytes() == b"content\n"
        assert len(messages) == 0

    def test_skips_nonexistent_files(self, tmp_path: Path) -> None:
        messages = ensure_trailing_newlines(tmp_path, ["nonexistent.txt"])
        assert len(messages) == 0

    def test_skips_empty_files(self, tmp_path: Path) -> None:
        test_file = tmp_path / "empty.txt"
        test_file.write_bytes(b"")

        messages = ensure_trailing_newlines(tmp_path, ["empty.txt"])

        assert test_file.read_bytes() == b""
        assert len(messages) == 0

    def test_uses_default_files_when_none_provided(self, tmp_path: Path) -> None:
        # Create one of the default files
        test_file = tmp_path / "justfile"
        test_file.write_bytes(b"content")

        messages = ensure_trailing_newlines(tmp_path)

        assert test_file.read_bytes() == b"content\n"
        assert len(messages) == 1
