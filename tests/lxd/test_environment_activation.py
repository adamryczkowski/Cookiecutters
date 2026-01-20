"""Phase 4 Tests: Environment Activation Mechanisms.

Tests the unified package manager activation mechanism across different contexts:
1. Interactive shell activation
2. Non-interactive script execution
3. Pre-commit hook execution
4. SSH session activation (simulated via container exec)

These tests verify that:
- ensure-environment.sh properly activates package managers
- run-in-env.sh wrapper correctly sets up the environment
- Double-sourcing prevention works
- Environment variables are properly set
"""

from __future__ import annotations

import subprocess
import tempfile
import time
from pathlib import Path

import pytest

from lxd_tests.container_manager import LXDContainerManager


def get_test_versions(template_name: str) -> dict[str, str]:
    """Get auto-selected versions for templates that require them."""
    versions = {}

    if template_name in ("simple-python-1", "mcp-server-python"):
        versions["_python_version"] = "3.12"
        versions["_project_slug"] = "test-project"

    return versions


def initialize_template(templates_dir: Path, template_name: str, output_dir: Path) -> Path:
    """Initialize a template locally using cookiecutter."""
    template_path = templates_dir / template_name
    extra_context = get_test_versions(template_name)

    cmd = [
        "cookiecutter",
        str(template_path),
        "--no-input",
        "-o",
        str(output_dir),
    ]
    for key, value in extra_context.items():
        cmd.append(f"{key}={value}")

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"cookiecutter failed: {result.stderr}")

    generated = list(output_dir.iterdir())
    if not generated:
        raise RuntimeError("No project generated")

    return generated[0]


def init_git_repo(project_dir: Path):
    """Initialize a git repository in the project directory."""
    subprocess.run(["git", "init"], cwd=project_dir, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=project_dir,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        cwd=project_dir,
        check=True,
        capture_output=True,
    )
    subprocess.run(["git", "add", "-A"], cwd=project_dir, check=True, capture_output=True)


@pytest.mark.requires_lxd
@pytest.mark.slow
class TestEnvironmentActivation:
    """Test environment activation mechanisms in LXD containers."""

    @pytest.fixture
    def setup_template_in_container(
        self,
        container_manager: LXDContainerManager,
        templates_dir: Path,
    ):
        """Fixture that sets up a template in a container and returns helper functions."""

        def _setup(template_name: str = "simple-python-1"):
            container_name = f"test-env-{template_name}-{int(time.time())}"

            # Initialize template locally
            with tempfile.TemporaryDirectory() as tmpdir:
                project_dir = initialize_template(templates_dir, template_name, Path(tmpdir))
                init_git_repo(project_dir)

                # Create container
                container = container_manager.create_container(container_name)

                # Install just and dependencies
                container_manager.install_just(container)

                # Copy initialized template
                remote_path = f"/home/ubuntu/{project_dir.name}"
                container_manager.push_directory(container, project_dir, remote_path)

                # Fix ownership
                container_manager.execute_command(
                    container,
                    ["chown", "-R", "ubuntu:ubuntu", remote_path],
                )

                # Run just setup
                exit_code, stdout, stderr = container_manager.execute_command(
                    container,
                    ["just", "setup"],
                    cwd=remote_path,
                    env={"HOME": "/home/ubuntu", "USER": "ubuntu"},
                )
                if exit_code != 0:
                    pytest.fail(f"just setup failed:\nstdout: {stdout}\nstderr: {stderr}")

                return container, remote_path

        return _setup

    def test_ensure_environment_script_exists(
        self,
        setup_template_in_container,
    ):
        """Test that ensure-environment.sh exists and is executable."""
        container, remote_path = setup_template_in_container("simple-python-1")

        # Check script exists
        exit_code, stdout, _ = container.execute(
            ["test", "-f", f"{remote_path}/scripts/ensure-environment.sh"]
        )
        assert exit_code == 0, "ensure-environment.sh should exist"

        # Check script is executable
        exit_code, stdout, _ = container.execute(
            ["test", "-x", f"{remote_path}/scripts/ensure-environment.sh"]
        )
        assert exit_code == 0, "ensure-environment.sh should be executable"

    def test_run_in_env_script_exists(
        self,
        setup_template_in_container,
    ):
        """Test that run-in-env.sh exists and is executable."""
        container, remote_path = setup_template_in_container("simple-python-1")

        # Check script exists
        exit_code, stdout, _ = container.execute(
            ["test", "-f", f"{remote_path}/scripts/run-in-env.sh"]
        )
        assert exit_code == 0, "run-in-env.sh should exist"

        # Check script is executable
        exit_code, stdout, _ = container.execute(
            ["test", "-x", f"{remote_path}/scripts/run-in-env.sh"]
        )
        assert exit_code == 0, "run-in-env.sh should be executable"

    def test_non_interactive_script_execution(
        self,
        setup_template_in_container,
    ):
        """Test that run-in-env.sh properly activates the environment for scripts."""
        container, remote_path = setup_template_in_container("simple-python-1")

        # Run a Python command through run-in-env.sh
        exit_code, stdout, stderr = container.execute(
            ["bash", "-c", f"cd {remote_path} && ./scripts/run-in-env.sh python --version"],
            environment={"HOME": "/home/ubuntu", "USER": "ubuntu"},
        )

        assert exit_code == 0, f"run-in-env.sh python --version failed:\n{stderr}"
        assert "Python" in stdout, f"Expected Python version in output, got: {stdout}"

    def test_venv_activation_via_ensure_environment(
        self,
        setup_template_in_container,
    ):
        """Test that ensure-environment.sh adds .venv to PATH."""
        container, remote_path = setup_template_in_container("simple-python-1")

        # Source ensure-environment.sh and check PATH
        script = f"""
cd {remote_path}
source ./scripts/ensure-environment.sh
echo "PATH=$PATH"
echo "VIRTUAL_ENV=$VIRTUAL_ENV"
"""
        exit_code, stdout, stderr = container.execute(
            ["bash", "-c", script],
            environment={"HOME": "/home/ubuntu", "USER": "ubuntu"},
        )

        assert exit_code == 0, f"Script failed:\n{stderr}"
        assert ".venv/bin" in stdout, f"Expected .venv/bin in PATH, got: {stdout}"
        assert "VIRTUAL_ENV=" in stdout, f"Expected VIRTUAL_ENV to be set, got: {stdout}"

    def test_double_sourcing_prevention(
        self,
        setup_template_in_container,
    ):
        """Test that sourcing ensure-environment.sh twice doesn't cause issues."""
        container, remote_path = setup_template_in_container("simple-python-1")

        # Source ensure-environment.sh twice and check _PROJECT_ENV_LOADED
        script = f"""
cd {remote_path}
source ./scripts/ensure-environment.sh
echo "First source: _PROJECT_ENV_LOADED=$_PROJECT_ENV_LOADED"
source ./scripts/ensure-environment.sh
echo "Second source: _PROJECT_ENV_LOADED=$_PROJECT_ENV_LOADED"
"""
        exit_code, stdout, stderr = container.execute(
            ["bash", "-c", script],
            environment={"HOME": "/home/ubuntu", "USER": "ubuntu"},
        )

        assert exit_code == 0, f"Script failed:\n{stderr}"
        assert "_PROJECT_ENV_LOADED=1" in stdout, f"Expected _PROJECT_ENV_LOADED=1, got: {stdout}"

    def test_run_in_env_executes_command(
        self,
        setup_template_in_container,
    ):
        """Test that run-in-env.sh correctly executes the given command."""
        container, remote_path = setup_template_in_container("simple-python-1")

        # Run echo through run-in-env.sh
        exit_code, stdout, stderr = container.execute(
            ["bash", "-c", f"cd {remote_path} && ./scripts/run-in-env.sh echo 'test output'"],
            environment={"HOME": "/home/ubuntu", "USER": "ubuntu"},
        )

        assert exit_code == 0, f"run-in-env.sh echo failed:\n{stderr}"
        assert "test output" in stdout, f"Expected 'test output' in output, got: {stdout}"

    def test_run_in_env_passes_exit_code(
        self,
        setup_template_in_container,
    ):
        """Test that run-in-env.sh passes through the exit code of the command."""
        container, remote_path = setup_template_in_container("simple-python-1")

        # Run a command that exits with code 42
        exit_code, stdout, stderr = container.execute(
            ["bash", "-c", f"cd {remote_path} && ./scripts/run-in-env.sh bash -c 'exit 42'"],
            environment={"HOME": "/home/ubuntu", "USER": "ubuntu"},
        )

        assert exit_code == 42, f"Expected exit code 42, got: {exit_code}"

    def test_prek_hooks_run_successfully(
        self,
        setup_template_in_container,
    ):
        """Test that pre-commit/prek hooks can run in the activated environment."""
        container, remote_path = setup_template_in_container("simple-python-1")

        # Run prek on all files
        exit_code, stdout, stderr = container.execute(
            ["bash", "-c", f"cd {remote_path} && prek run --all-files"],
            environment={
                "HOME": "/home/ubuntu",
                "USER": "ubuntu",
                "PATH": "/home/ubuntu/.local/bin:/usr/bin:/bin",
            },
        )

        # prek may return non-zero if hooks modify files, but shouldn't crash
        # We just verify it runs without a fatal error
        assert "error" not in stderr.lower() or exit_code == 0, (
            f"prek run failed with error:\nstdout: {stdout}\nstderr: {stderr}"
        )

    def test_ssh_style_command_execution(
        self,
        setup_template_in_container,
    ):
        """Test SSH-style command execution (simulated via container exec).

        This simulates:
        ssh user@host "cd /path && source ./scripts/ensure-environment.sh && cmd"
        """
        container, remote_path = setup_template_in_container("simple-python-1")

        # Simulate SSH-style command
        ssh_command = (
            f"cd {remote_path} && source ./scripts/ensure-environment.sh && python --version"
        )
        exit_code, stdout, stderr = container.execute(
            ["bash", "-c", ssh_command],
            environment={"HOME": "/home/ubuntu", "USER": "ubuntu"},
        )

        assert exit_code == 0, f"SSH-style command failed:\n{stderr}"
        assert "Python" in stdout, f"Expected Python version in output, got: {stdout}"

    def test_ssh_style_with_run_in_env(
        self,
        setup_template_in_container,
    ):
        """Test SSH-style command using run-in-env.sh wrapper."""
        container, remote_path = setup_template_in_container("simple-python-1")

        # Simulate SSH-style command with wrapper
        ssh_command = (
            f"cd {remote_path} && "
            "./scripts/run-in-env.sh python -c 'import sys; print(sys.executable)'"
        )
        exit_code, stdout, stderr = container.execute(
            ["bash", "-c", ssh_command],
            environment={"HOME": "/home/ubuntu", "USER": "ubuntu"},
        )

        assert exit_code == 0, f"SSH-style command with wrapper failed:\n{stderr}"
        assert ".venv" in stdout, f"Expected .venv in Python path, got: {stdout}"


@pytest.mark.requires_lxd
@pytest.mark.slow
class TestEnvironmentActivationMcpServer:
    """Test environment activation for mcp-server-python template."""

    @pytest.fixture
    def setup_mcp_template(
        self,
        container_manager: LXDContainerManager,
        templates_dir: Path,
    ):
        """Set up mcp-server-python template in a container."""
        template_name = "mcp-server-python"
        container_name = f"test-env-mcp-{int(time.time())}"

        with tempfile.TemporaryDirectory() as tmpdir:
            project_dir = initialize_template(templates_dir, template_name, Path(tmpdir))
            init_git_repo(project_dir)

            container = container_manager.create_container(container_name)
            container_manager.install_just(container)

            remote_path = f"/home/ubuntu/{project_dir.name}"
            container_manager.push_directory(container, project_dir, remote_path)

            container_manager.execute_command(
                container,
                ["chown", "-R", "ubuntu:ubuntu", remote_path],
            )

            exit_code, stdout, stderr = container_manager.execute_command(
                container,
                ["just", "setup"],
                cwd=remote_path,
                env={"HOME": "/home/ubuntu", "USER": "ubuntu"},
            )
            if exit_code != 0:
                pytest.fail(f"just setup failed:\nstdout: {stdout}\nstderr: {stderr}")

            yield container, remote_path

    def test_mcp_server_environment_activation(self, setup_mcp_template):
        """Test that mcp-server-python template activates environment correctly."""
        container, remote_path = setup_mcp_template

        # Run Python through run-in-env.sh
        exit_code, stdout, stderr = container.execute(
            ["bash", "-c", f"cd {remote_path} && ./scripts/run-in-env.sh python --version"],
            environment={"HOME": "/home/ubuntu", "USER": "ubuntu"},
        )

        assert exit_code == 0, f"run-in-env.sh python --version failed:\n{stderr}"
        assert "Python" in stdout, f"Expected Python version in output, got: {stdout}"

    def test_mcp_server_package_importable(self, setup_mcp_template):
        """Test that the MCP server package is importable in the environment."""
        container, remote_path = setup_mcp_template

        # Try to import the package
        exit_code, stdout, stderr = container.execute(
            [
                "bash",
                "-c",
                f"cd {remote_path} && ./scripts/run-in-env.sh python -c 'import test_project'",
            ],
            environment={"HOME": "/home/ubuntu", "USER": "ubuntu"},
        )

        # Package name is derived from project_slug, which is "test-project" -> "test_project"
        assert exit_code == 0, f"Package import failed:\n{stderr}"
