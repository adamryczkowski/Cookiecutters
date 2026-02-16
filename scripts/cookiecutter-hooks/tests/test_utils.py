"""Tests for utility functions in utils.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from cookiecutter_hooks.utils import (
    create_directory_safe,
    create_symlink_safe,
    ensure_trailing_newlines,
    format_justfile,
    remove_directory_safe,
    remove_file_safe,
    remove_shell_hooks_from_precommit,
    run_command_safe,
)


class TestRemoveFileSafe:
    """Tests for remove_file_safe function."""

    def test_removes_existing_file(self, tmp_path: Path) -> None:
        """Successfully removes an existing file."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("content")

        success, msg = remove_file_safe(test_file)

        assert success is True
        assert "Removed file" in msg
        assert not test_file.exists()

    def test_returns_success_for_nonexistent_file(self, tmp_path: Path) -> None:
        """Returns success when file doesn't exist (idempotent)."""
        test_file = tmp_path / "nonexistent.txt"

        success, msg = remove_file_safe(test_file)

        assert success is True
        assert "does not exist" in msg.lower() or "Removed" in msg

    def test_handles_permission_error(self, tmp_path: Path) -> None:
        """Handles permission errors gracefully."""
        test_file = tmp_path / "protected.txt"
        test_file.write_text("content")

        with patch.object(Path, "unlink", side_effect=PermissionError("denied")):
            success, msg = remove_file_safe(test_file)

        assert success is False
        assert "Failed" in msg or "denied" in msg


class TestRemoveDirectorySafe:
    """Tests for remove_directory_safe function."""

    def test_removes_empty_directory(self, tmp_path: Path) -> None:
        """Successfully removes an empty directory."""
        test_dir = tmp_path / "empty_dir"
        test_dir.mkdir()

        success, msg = remove_directory_safe(test_dir)

        assert success is True
        assert "Removed directory" in msg
        assert not test_dir.exists()

    def test_removes_directory_with_contents(self, tmp_path: Path) -> None:
        """Successfully removes a directory with contents."""
        test_dir = tmp_path / "full_dir"
        test_dir.mkdir()
        (test_dir / "file.txt").write_text("content")
        (test_dir / "subdir").mkdir()
        (test_dir / "subdir" / "nested.txt").write_text("nested")

        success, msg = remove_directory_safe(test_dir)

        assert success is True
        assert "Removed directory" in msg
        assert not test_dir.exists()

    def test_returns_success_for_nonexistent_directory(self, tmp_path: Path) -> None:
        """Returns success when directory doesn't exist (idempotent)."""
        test_dir = tmp_path / "nonexistent"

        success, msg = remove_directory_safe(test_dir)

        assert success is True


class TestCreateDirectorySafe:
    """Tests for create_directory_safe function."""

    def test_creates_directory(self, tmp_path: Path) -> None:
        """Successfully creates a directory."""
        test_dir = tmp_path / "new_dir"

        success, msg = create_directory_safe(test_dir)

        assert success is True
        assert "Created directory" in msg
        assert test_dir.exists()
        assert test_dir.is_dir()

    def test_creates_nested_directories(self, tmp_path: Path) -> None:
        """Creates nested directories with parents."""
        test_dir = tmp_path / "a" / "b" / "c"

        success, msg = create_directory_safe(test_dir)

        assert success is True
        assert test_dir.exists()

    def test_creates_gitkeep_when_requested(self, tmp_path: Path) -> None:
        """Creates .gitkeep file when add_gitkeep=True."""
        test_dir = tmp_path / "with_gitkeep"

        success, msg = create_directory_safe(test_dir, add_gitkeep=True)

        assert success is True
        assert (test_dir / ".gitkeep").exists()

    def test_no_gitkeep_by_default(self, tmp_path: Path) -> None:
        """Does not create .gitkeep by default."""
        test_dir = tmp_path / "no_gitkeep"

        success, msg = create_directory_safe(test_dir)

        assert success is True
        assert not (test_dir / ".gitkeep").exists()

    def test_succeeds_if_directory_exists(self, tmp_path: Path) -> None:
        """Succeeds if directory already exists (idempotent)."""
        test_dir = tmp_path / "existing"
        test_dir.mkdir()

        success, msg = create_directory_safe(test_dir)

        assert success is True


class TestCreateSymlinkSafe:
    """Tests for create_symlink_safe function."""

    def test_creates_symlink(self, tmp_path: Path) -> None:
        """Successfully creates a symlink."""
        target = tmp_path / "target.txt"
        target.write_text("content")
        link = tmp_path / "link.txt"

        success, msg = create_symlink_safe(link, target.name)

        assert success is True
        assert "Created symlink" in msg
        assert link.is_symlink()

    def test_replaces_existing_symlink(self, tmp_path: Path) -> None:
        """Replaces existing symlink."""
        target1 = tmp_path / "target1.txt"
        target1.write_text("content1")
        target2 = tmp_path / "target2.txt"
        target2.write_text("content2")
        link = tmp_path / "link.txt"
        link.symlink_to(target1.name)

        success, msg = create_symlink_safe(link, target2.name)

        assert success is True
        assert link.is_symlink()
        # The link should now point to target2
        assert link.resolve().name == target2.name or str(link.readlink()) == target2.name

    def test_handles_error(self, tmp_path: Path) -> None:
        """Handles errors gracefully."""
        link = tmp_path / "link.txt"

        with patch.object(Path, "symlink_to", side_effect=OSError("error")):
            success, msg = create_symlink_safe(link, "target.txt")

        assert success is False
        assert "Failed" in msg


class TestFormatJustfile:
    """Tests for format_justfile function."""

    def test_formats_justfile(self, tmp_path: Path) -> None:
        """Successfully formats justfile using just --dump."""
        justfile = tmp_path / "justfile"
        justfile.write_text("default:\n  echo hello")

        with patch("cookiecutter_hooks.utils.run_command_safe") as mock_run:
            mock_run.return_value = (0, "default:\n    echo hello\n")
            success, msg = format_justfile(tmp_path)

        assert success is True
        mock_run.assert_called_once()

    def test_returns_failure_when_no_justfile(self, tmp_path: Path) -> None:
        """Returns failure when justfile doesn't exist."""
        success, msg = format_justfile(tmp_path)

        assert success is False
        assert "not found" in msg.lower() or "does not exist" in msg.lower()

    def test_handles_just_command_failure(self, tmp_path: Path) -> None:
        """Handles just command failure."""
        justfile = tmp_path / "justfile"
        justfile.write_text("invalid syntax {{{{")

        with patch("cookiecutter_hooks.utils.run_command_safe") as mock_run:
            mock_run.return_value = (1, "error: syntax error")
            success, msg = format_justfile(tmp_path)

        assert success is False


class TestEnsureTrailingNewlines:
    """Tests for ensure_trailing_newlines function."""

    def test_adds_newline_when_missing(self, tmp_path: Path) -> None:
        """Adds trailing newline when missing."""
        test_file = tmp_path / "no_newline.txt"
        test_file.write_text("content")

        modified = ensure_trailing_newlines(tmp_path, ["no_newline.txt"])

        assert "no_newline.txt" in modified
        assert test_file.read_text() == "content\n"

    def test_normalizes_multiple_newlines(self, tmp_path: Path) -> None:
        """Normalizes multiple trailing newlines to one."""
        test_file = tmp_path / "many_newlines.txt"
        test_file.write_text("content\n\n\n")

        modified = ensure_trailing_newlines(tmp_path, ["many_newlines.txt"])

        assert "many_newlines.txt" in modified
        assert test_file.read_text() == "content\n"

    def test_leaves_correct_file_unchanged(self, tmp_path: Path) -> None:
        """Leaves file with exactly one trailing newline unchanged."""
        test_file = tmp_path / "correct.txt"
        test_file.write_text("content\n")

        modified = ensure_trailing_newlines(tmp_path, ["correct.txt"])

        assert "correct.txt" not in modified
        assert test_file.read_text() == "content\n"

    def test_handles_nonexistent_file(self, tmp_path: Path) -> None:
        """Skips nonexistent files without error."""
        modified = ensure_trailing_newlines(tmp_path, ["nonexistent.txt"])

        assert modified == []

    def test_handles_multiple_files(self, tmp_path: Path) -> None:
        """Processes multiple files."""
        file1 = tmp_path / "file1.txt"
        file2 = tmp_path / "file2.txt"
        file1.write_text("content1")
        file2.write_text("content2\n")

        modified = ensure_trailing_newlines(tmp_path, ["file1.txt", "file2.txt"])

        assert "file1.txt" in modified
        assert "file2.txt" not in modified


class TestRunCommandSafe:
    """Tests for run_command_safe function."""

    def test_runs_successful_command(self, tmp_path: Path) -> None:
        """Runs a successful command and returns output."""
        exit_code, output = run_command_safe(["echo", "hello"], cwd=tmp_path)

        assert exit_code == 0
        assert "hello" in output

    def test_returns_nonzero_on_failure(self, tmp_path: Path) -> None:
        """Returns non-zero exit code on command failure."""
        exit_code, output = run_command_safe(["false"], cwd=tmp_path)

        assert exit_code != 0

    def test_handles_command_not_found(self) -> None:
        """Handles command not found error."""
        exit_code, output = run_command_safe(["nonexistent_command_xyz"])

        assert exit_code != 0
        assert "not found" in output.lower() or "error" in output.lower()

    def test_uses_cwd_parameter(self, tmp_path: Path) -> None:
        """Uses cwd parameter correctly."""
        exit_code, output = run_command_safe(["pwd"], cwd=tmp_path)

        assert exit_code == 0
        assert str(tmp_path) in output

    def test_passes_env_to_subprocess(self, tmp_path: Path) -> None:
        """Verifies env parameter is correctly passed to subprocess."""
        from unittest.mock import MagicMock

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

            run_command_safe(
                ["echo"],
                env={"PYTHON_KEYRING_BACKEND": "keyring.backends.null.Keyring"},
            )

            call_kwargs = mock_run.call_args.kwargs
            assert "env" in call_kwargs
            assert call_kwargs["env"] is not None
            assert "PYTHON_KEYRING_BACKEND" in call_kwargs["env"]
            assert call_kwargs["env"]["PYTHON_KEYRING_BACKEND"] == "keyring.backends.null.Keyring"

    def test_env_none_passes_none_to_subprocess(self, tmp_path: Path) -> None:
        """Verifies env=None passes env=None to subprocess (backward compatible)."""
        from unittest.mock import MagicMock

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

            run_command_safe(["echo"], env=None)

            call_kwargs = mock_run.call_args.kwargs
            assert call_kwargs.get("env") is None

    def test_env_empty_dict_creates_environ_copy(self, tmp_path: Path) -> None:
        """Verifies env={} creates a copy of os.environ."""
        from unittest.mock import MagicMock

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

            run_command_safe(["echo"], env={})

            call_kwargs = mock_run.call_args.kwargs
            assert call_kwargs.get("env") is not None
            # Should contain PATH from os.environ
            assert "PATH" in call_kwargs["env"]


class TestRemoveShellHooksFromPrecommit:
    """Tests for remove_shell_hooks_from_precommit function."""

    def test_removes_shfmt_and_shellcheck_hooks(self, tmp_path: Path) -> None:
        """Removes shfmt and shellcheck hooks from pre-commit config."""
        config_content = """repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.4.0
    hooks:
      - id: trailing-whitespace

  - repo: https://github.com/scop/pre-commit-shfmt
    rev: v3.7.0-1
    hooks:
      - id: shfmt

  - repo: https://github.com/shellcheck-py/shellcheck-py
    rev: v0.9.0.5
    hooks:
      - id: shellcheck

  - repo: https://github.com/psf/black
    rev: 23.3.0
    hooks:
      - id: black
"""
        config_file = tmp_path / ".pre-commit-config.yaml"
        config_file.write_text(config_content)

        removed = remove_shell_hooks_from_precommit(tmp_path)

        assert len(removed) >= 1  # At least one hook removed
        new_content = config_file.read_text()
        assert "shfmt" not in new_content
        assert "shellcheck" not in new_content
        assert "trailing-whitespace" in new_content
        assert "black" in new_content

    def test_returns_empty_when_no_config(self, tmp_path: Path) -> None:
        """Returns empty list when no pre-commit config exists."""
        removed = remove_shell_hooks_from_precommit(tmp_path)

        assert removed == []

    def test_returns_empty_when_no_shell_hooks(self, tmp_path: Path) -> None:
        """Returns empty list when no shell hooks to remove."""
        config_content = """repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.4.0
    hooks:
      - id: trailing-whitespace
"""
        config_file = tmp_path / ".pre-commit-config.yaml"
        config_file.write_text(config_content)

        removed = remove_shell_hooks_from_precommit(tmp_path)

        assert removed == []
