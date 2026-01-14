"""Tests for cookiecutter_hooks.logging module."""

from __future__ import annotations

from pathlib import Path

from cookiecutter_hooks.logging import PostGenLogger


class TestPostGenLogger:
    def test_initializes_with_root_message(self, tmp_path: Path) -> None:
        logger = PostGenLogger(tmp_path)
        messages = logger.messages
        assert len(messages) == 1
        assert f"post-gen at: {tmp_path}" in messages[0]

    def test_log_adds_message(self, tmp_path: Path) -> None:
        logger = PostGenLogger(tmp_path)
        logger.log("test message")
        messages = logger.messages
        assert "test message" in messages

    def test_log_all_adds_multiple_messages(self, tmp_path: Path) -> None:
        logger = PostGenLogger(tmp_path)
        logger.log_all(["message 1", "message 2", "message 3"])
        messages = logger.messages
        assert "message 1" in messages
        assert "message 2" in messages
        assert "message 3" in messages

    def test_add_next_steps(self, tmp_path: Path) -> None:
        logger = PostGenLogger(tmp_path)
        logger.add_next_steps(["run setup", "run tests", "validate"])
        messages = logger.messages
        assert "Next steps:" in messages
        assert "  1) run setup" in messages
        assert "  2) run tests" in messages
        assert "  3) validate" in messages

    def test_write_creates_log_file(self, tmp_path: Path) -> None:
        logger = PostGenLogger(tmp_path)
        logger.log("test message")
        result = logger.write()

        assert result is True
        log_file = tmp_path / ".cookiecutter_postgen.log"
        assert log_file.exists()
        content = log_file.read_text()
        assert "test message" in content
        assert content.endswith("\n")

    def test_write_with_custom_filename(self, tmp_path: Path) -> None:
        logger = PostGenLogger(tmp_path, log_filename="custom.log")
        logger.log("test")
        result = logger.write()

        assert result is True
        assert (tmp_path / "custom.log").exists()
        assert not (tmp_path / ".cookiecutter_postgen.log").exists()

    def test_messages_returns_copy(self, tmp_path: Path) -> None:
        logger = PostGenLogger(tmp_path)
        messages1 = logger.messages
        messages1.append("should not affect original")
        messages2 = logger.messages
        assert "should not affect original" not in messages2

    def test_write_handles_permission_error(self, tmp_path: Path) -> None:
        # Create a read-only directory
        readonly_dir = tmp_path / "readonly"
        readonly_dir.mkdir()
        readonly_dir.chmod(0o444)

        try:
            logger = PostGenLogger(readonly_dir)
            result = logger.write()
            assert result is False
        finally:
            # Restore permissions for cleanup
            readonly_dir.chmod(0o755)
