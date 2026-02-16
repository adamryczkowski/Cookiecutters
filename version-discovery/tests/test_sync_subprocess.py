"""Tests for sync_subprocess module."""

from spack_version_discovery.sync_subprocess import (
    CommandResult,
    check_command_exists,
    run_command,
)


class TestCommandResult:
    """Tests for CommandResult dataclass."""

    def test_command_result_fields(self) -> None:
        """Test CommandResult has all required fields."""
        result = CommandResult(
            stdout="output",
            stderr="error",
            returncode=0,
            timed_out=False,
        )
        assert result.stdout == "output"
        assert result.stderr == "error"
        assert result.returncode == 0
        assert result.timed_out is False

    def test_command_result_default_timed_out(self) -> None:
        """Test timed_out defaults to False."""
        result = CommandResult(stdout="", stderr="", returncode=0)
        assert result.timed_out is False


class TestRunCommand:
    """Tests for run_command function."""

    def test_successful_command_execution(self) -> None:
        """Test successful command execution returns correct output."""
        result = run_command("echo", "hello")
        assert result.returncode == 0
        assert result.stdout.strip() == "hello"
        assert result.stderr == ""
        assert result.timed_out is False

    def test_command_with_multiple_args(self) -> None:
        """Test command with multiple arguments."""
        result = run_command("echo", "hello", "world")
        assert result.returncode == 0
        assert result.stdout.strip() == "hello world"

    def test_command_with_stderr(self) -> None:
        """Test stderr capture."""
        # Use bash to write to stderr
        result = run_command("bash", "-c", "echo error >&2")
        assert result.returncode == 0
        assert result.stderr.strip() == "error"

    def test_command_nonzero_exit_code(self) -> None:
        """Test command with non-zero exit code."""
        result = run_command("bash", "-c", "exit 42")
        assert result.returncode == 42
        assert result.timed_out is False

    def test_timeout_handling(self) -> None:
        """Test timeout handling for slow commands."""
        result = run_command("sleep", "10", timeout=0.1)
        assert result.timed_out is True
        assert result.returncode == -1
        assert "timed out" in result.stderr.lower()

    def test_command_not_found(self) -> None:
        """Test FileNotFoundError handling for nonexistent commands."""
        result = run_command("nonexistent-command-xyz-12345")
        assert result.returncode == -1
        assert result.timed_out is False
        assert "not found" in result.stderr.lower()

    def test_environment_variable_passing(self) -> None:
        """Test environment variable passing."""
        result = run_command(
            "bash",
            "-c",
            "echo $MY_TEST_VAR",
            env={"MY_TEST_VAR": "test_value"},
        )
        assert result.returncode == 0
        assert result.stdout.strip() == "test_value"

    def test_environment_inherits_os_environ(self) -> None:
        """Test that os.environ is inherited when passing env."""
        # PATH should still be available even when passing custom env
        result = run_command(
            "bash",
            "-c",
            "echo $PATH",
            env={"MY_VAR": "value"},
        )
        assert result.returncode == 0
        assert result.stdout.strip() != ""  # PATH should not be empty

    def test_default_timeout(self) -> None:
        """Test default timeout is reasonable (30 seconds)."""
        # This should complete quickly, well under default timeout
        result = run_command("echo", "fast")
        assert result.returncode == 0
        assert result.timed_out is False

    def test_capture_output_true_by_default(self) -> None:
        """Test that output is captured by default."""
        result = run_command("echo", "captured")
        assert result.stdout.strip() == "captured"

    def test_capture_output_false(self) -> None:
        """Test capture_output=False returns empty strings."""
        result = run_command("echo", "not captured", capture_output=False)
        # When capture_output is False, stdout/stderr should be empty
        assert result.stdout == ""
        assert result.stderr == ""
        assert result.returncode == 0


class TestCheckCommandExists:
    """Tests for check_command_exists function."""

    def test_existing_command(self) -> None:
        """Test that existing commands are detected."""
        # 'echo' is a shell builtin but 'bash' should exist
        assert check_command_exists("bash") is True

    def test_nonexistent_command(self) -> None:
        """Test that nonexistent commands return False."""
        assert check_command_exists("nonexistent-command-xyz-12345") is False

    def test_common_commands(self) -> None:
        """Test detection of common system commands."""
        # These should exist on any Unix-like system
        assert check_command_exists("ls") is True
        assert check_command_exists("cat") is True
