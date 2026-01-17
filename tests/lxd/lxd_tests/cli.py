"""CLI for LXD template testing framework.

Provides commands for testing cookiecutter templates in isolated LXD containers
with support for container reuse, snapshots, and recovery.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import click

from .container_manager import (
    SNAPSHOT_PRE_TEST,
    SNAPSHOT_PRISTINE,
    LXDContainerManager,
    get_lxd_client,
)

# Path to the Cookiecutter repository root
# cli.py is at tests/lxd/lxd_tests/cli.py, so go up 3 levels
REPO_ROOT = Path(__file__).parent.parent.parent.parent
TEMPLATES_DIR = REPO_ROOT / "templates"

# Standard PATH for container environment (includes pipx-installed commands)
CONTAINER_PATH = (
    "/home/ubuntu/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
)


def get_available_templates() -> list[str]:
    """Get list of available template names."""
    templates = []
    for item in TEMPLATES_DIR.iterdir():
        if item.is_dir() and (item / "cookiecutter.json").exists():
            templates.append(item.name)
    return sorted(templates)


def get_auto_versions(template_name: str) -> dict[str, str]:
    """Get auto-selected versions for templates that require them."""
    versions: dict[str, str] = {}

    if template_name in ("simple-python-1", "mcp-server-python", "complex-python-1"):
        versions["_python_version"] = "3.12"
        versions["_project_slug"] = "test-project"
    elif template_name == "simple-cpp23":
        versions["_gcc_version"] = "14"
        versions["_llvm_version"] = "18"
        versions["_cmake_version"] = "3.28"
        versions["_ninja_version"] = "1.11"
    elif template_name == "nanobind-cpp23-poetry":
        versions["_python_version"] = "3.12"
        versions["_gcc_version"] = "14"
        versions["_llvm_version"] = "18"
        versions["_cmake_version"] = "3.28"
        versions["_ninja_version"] = "1.11"
    elif template_name == "simple-rust":
        versions["_rust_version"] = "1.85"
    elif template_name == "slidev-presentation":
        versions["_node_version"] = "22"
    elif template_name == "streamlit-component":
        versions["_python_version"] = "3.12"
        versions["_node_version"] = "22"
        versions["_streamlit_version"] = "1.53.0"
        versions["_project_slug"] = "test-component"
    elif template_name == "asciidoc-framework":
        versions["_ruby_version"] = "3.3"
        versions["_openjdk_version"] = "21"
        versions["_graphviz_version"] = "12"
        versions["_plantuml_version"] = "1.2025.1"

    return versions


def initialize_template(template_name: str, output_dir: Path) -> Path:
    """Initialize a template locally using cookiecutter."""
    template_path = TEMPLATES_DIR / template_name
    extra_context = get_auto_versions(template_name)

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


class SSHTunnel:
    """SSH tunnel to remote LXD Unix socket."""

    def __init__(self, ssh_host: str, local_port: int = 18443):
        self.ssh_host = ssh_host
        self.local_port = local_port
        self.process = None
        self._created_tunnel = False

    def _is_port_in_use(self) -> bool:
        """Check if the local port is already in use."""
        import socket

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(("localhost", self.local_port)) == 0

    def start(self):
        """Start the SSH tunnel."""
        # Check if port is already in use (existing tunnel)
        if self._is_port_in_use():
            # Port is in use, assume existing tunnel is working
            return

        # Create SSH tunnel: local port -> remote LXD Unix socket
        remote_socket = "/var/snap/lxd/common/lxd/unix.socket"
        cmd = [
            "ssh",
            "-L",
            f"{self.local_port}:{remote_socket}",
            self.ssh_host,
            "-N",
            "-f",
            "-o",
            "ExitOnForwardFailure=yes",
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to create SSH tunnel: {result.stderr}")

        self._created_tunnel = True
        # Wait a moment for the tunnel to be established
        time.sleep(1)

    def stop(self):
        """Stop the SSH tunnel (only if we created it)."""
        if self._created_tunnel:
            # Find and kill the SSH tunnel process
            cmd = ["pkill", "-f", f"ssh.*{self.local_port}.*{self.ssh_host}"]
            subprocess.run(cmd, capture_output=True)

    @property
    def endpoint(self) -> str:
        """Get the LXD endpoint URL for this tunnel."""
        return f"http://localhost:{self.local_port}"


class Config:
    """Shared configuration for CLI commands."""

    def __init__(self):
        self.verbose = False
        self.image = "ubuntu:24.04"
        self.endpoint = None
        self.ssh_host = None
        self.manager = None
        self.tunnel = None

    def get_manager(self) -> LXDContainerManager:
        """Get or create the container manager."""
        if self.manager is None:
            # Set up SSH tunnel if ssh_host is provided
            if self.ssh_host and not self.endpoint:
                self.tunnel = SSHTunnel(self.ssh_host)
                self.tunnel.start()
                os.environ["LXD_ENDPOINT"] = self.tunnel.endpoint
            elif self.endpoint:
                os.environ["LXD_ENDPOINT"] = self.endpoint

            client = get_lxd_client()
            self.manager = LXDContainerManager(client, base_image=self.image)
        return self.manager

    def cleanup(self):
        """Clean up resources."""
        if self.tunnel:
            self.tunnel.stop()

    def echo(self, message: str, nl: bool = True):
        """Print message if verbose mode is enabled."""
        if self.verbose:
            click.echo(message, nl=nl)

    def info(self, message: str):
        """Print info message."""
        click.echo(click.style(f"ℹ {message}", fg="blue"))

    def success(self, message: str):
        """Print success message."""
        click.echo(click.style(f"✓ {message}", fg="green"))

    def error(self, message: str):
        """Print error message."""
        click.echo(click.style(f"✗ {message}", fg="red"), err=True)

    def warning(self, message: str):
        """Print warning message."""
        click.echo(click.style(f"⚠ {message}", fg="yellow"))


pass_config = click.make_pass_decorator(Config, ensure=True)


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
@click.option("--image", default="ubuntu:24.04", help="Container image to use")
@click.option("--endpoint", help="LXD endpoint (http:// or https://)")
@click.option("--ssh-host", help="SSH host for tunnel (e.g., user@host)")
@click.pass_context
def cli(ctx, verbose, image, endpoint, ssh_host):
    """LXD template testing framework.

    Test cookiecutter templates in isolated LXD containers with support for
    container reuse, snapshots, and recovery.
    """
    ctx.ensure_object(Config)
    ctx.obj.verbose = verbose
    ctx.obj.image = image
    ctx.obj.endpoint = endpoint
    ctx.obj.ssh_host = ssh_host


@cli.command("test-full")
@click.argument("template_name")
@click.option("--container", "-c", help="Container name (reuse if exists)")
@click.option("--no-snapshot", is_flag=True, help="Skip creating pre-test snapshot")
@pass_config
def test_full(config: Config, template_name: str, container: str | None, no_snapshot: bool):
    """Run Playbook A: Full template test.

    Tests the entire template generation and setup process inside the container:
    1. Get or create container (with just installed)
    2. Create pre-test snapshot (unless --no-snapshot)
    3. Copy Cookiecutter source to container
    4. Run just setup
    5. Run just test-the-template <template-name>
    """
    # Validate template exists
    available = get_available_templates()
    if template_name not in available:
        config.error(f"Template '{template_name}' not found")
        config.info(f"Available templates: {', '.join(available)}")
        sys.exit(1)

    # Generate container name if not provided
    if container is None:
        container = f"test-{template_name}-{int(time.time())}"

    config.info(f"Testing template: {template_name}")
    config.info(f"Container: {container}")

    manager = config.get_manager()

    try:
        # Step 1: Get or create container
        instance, is_new = manager.get_or_create_container(container)

        if is_new:
            config.info("Created new container")
            # Install just and dependencies
            config.info("Installing just and dependencies...")
            manager.install_just(instance)
            # Create pristine snapshot
            config.info("Creating pristine snapshot...")
            manager.create_snapshot(instance, SNAPSHOT_PRISTINE)
        else:
            config.info("Using existing container")
            # Restore to pre-test snapshot if it exists
            if manager.has_snapshot(instance, SNAPSHOT_PRE_TEST):
                config.info("Restoring pre-test snapshot...")
                manager.restore_snapshot(instance, SNAPSHOT_PRE_TEST)

        # Step 2: Create pre-test snapshot
        if not no_snapshot:
            config.info("Creating pre-test snapshot...")
            manager.create_snapshot(instance, SNAPSHOT_PRE_TEST)

        # Set up environment with proper PATH for pipx-installed commands
        # SKIP_WORKSPACE_VENV=1 skips installing the workspace venv which requires pylxd
        # (pylxd needs cryptography which requires Rust compiler to build)
        container_env = {
            "HOME": "/home/ubuntu",
            "USER": "ubuntu",
            "PATH": CONTAINER_PATH,
            "SKIP_WORKSPACE_VENV": "1",
        }

        # Step 3: Copy Cookiecutter source
        remote_path = "/home/ubuntu/Cookiecutters"
        config.info(f"Copying source to {remote_path}...")
        manager.push_directory(instance, REPO_ROOT, remote_path)

        # Fix ownership
        manager.execute_command(instance, ["chown", "-R", "ubuntu:ubuntu", remote_path])

        # Add safe.directory to avoid git "dubious ownership" errors
        manager.execute_command(
            instance,
            ["git", "config", "--global", "--add", "safe.directory", remote_path],
            env=container_env,
        )

        # Step 4: Run just setup
        config.info("Running just setup...")
        exit_code, stdout, stderr = manager.execute_command(
            instance,
            ["just", "setup"],
            cwd=remote_path,
            env=container_env,
        )
        if exit_code != 0:
            config.error("just setup failed")
            if stdout:
                click.echo(f"stdout:\n{stdout}")
            if stderr:
                click.echo(f"stderr:\n{stderr}")
            sys.exit(1)
        config.success("just setup completed")

        # Step 5: Run just test-the-template
        config.info(f"Running just test-the-template {template_name}...")
        exit_code, stdout, stderr = manager.execute_command(
            instance,
            ["just", "test-the-template", template_name],
            cwd=remote_path,
            env=container_env,
        )
        if exit_code != 0:
            config.error(f"just test-the-template {template_name} failed")
            if stdout:
                click.echo(f"stdout:\n{stdout}")
            if stderr:
                click.echo(f"stderr:\n{stderr}")
            sys.exit(1)

        config.success(f"Template {template_name} passed all tests!")

    except Exception as e:
        config.error(f"Test failed: {e}")
        sys.exit(1)


@cli.command("test-initialized")
@click.argument("template_name")
@click.option("--container", "-c", help="Container name (reuse if exists)")
@click.option("--no-snapshot", is_flag=True, help="Skip creating pre-test snapshot")
@pass_config
def test_initialized(config: Config, template_name: str, container: str | None, no_snapshot: bool):
    """Run Playbook B: Initialized template test.

    Tests a pre-initialized template as if a user had cloned it from git:
    1. Initialize template locally
    2. Get or create container (with just installed)
    3. Create pre-test snapshot (unless --no-snapshot)
    4. Copy initialized template to container
    5. Run just setup
    6. Run just validate
    """
    # Validate template exists
    available = get_available_templates()
    if template_name not in available:
        config.error(f"Template '{template_name}' not found")
        config.info(f"Available templates: {', '.join(available)}")
        sys.exit(1)

    # Generate container name if not provided
    if container is None:
        container = f"test-init-{template_name}-{int(time.time())}"

    config.info(f"Testing initialized template: {template_name}")
    config.info(f"Container: {container}")

    manager = config.get_manager()

    try:
        # Step 1: Initialize template locally
        config.info("Initializing template locally...")
        with tempfile.TemporaryDirectory() as tmpdir:
            project_dir = initialize_template(template_name, Path(tmpdir))
            config.success(f"Template initialized: {project_dir.name}")

            # Initialize git repo
            init_git_repo(project_dir)

            # Step 2: Get or create container
            instance, is_new = manager.get_or_create_container(container)

            if is_new:
                config.info("Created new container")
                # Install just and dependencies
                config.info("Installing just and dependencies...")
                manager.install_just(instance)
                # Create pristine snapshot
                config.info("Creating pristine snapshot...")
                manager.create_snapshot(instance, SNAPSHOT_PRISTINE)
            else:
                config.info("Using existing container")
                # Restore to pre-test snapshot if it exists
                if manager.has_snapshot(instance, SNAPSHOT_PRE_TEST):
                    config.info("Restoring pre-test snapshot...")
                    manager.restore_snapshot(instance, SNAPSHOT_PRE_TEST)

            # Step 3: Create pre-test snapshot
            if not no_snapshot:
                config.info("Creating pre-test snapshot...")
                manager.create_snapshot(instance, SNAPSHOT_PRE_TEST)

            # Step 4: Copy initialized template
            remote_path = f"/home/ubuntu/{project_dir.name}"
            config.info(f"Copying project to {remote_path}...")
            manager.push_directory(instance, project_dir, remote_path)

            # Fix ownership
            manager.execute_command(instance, ["chown", "-R", "ubuntu:ubuntu", remote_path])

            # Set up environment with proper PATH for pipx-installed commands
            # SKIP_WORKSPACE_VENV=1 skips installing the workspace venv which requires pylxd
            # (pylxd needs cryptography which requires Rust compiler to build)
            container_env = {
                "HOME": "/home/ubuntu",
                "USER": "ubuntu",
                "PATH": CONTAINER_PATH,
                "SKIP_WORKSPACE_VENV": "1",
            }

            # Step 5: Run just setup
            config.info("Running just setup...")
            exit_code, stdout, stderr = manager.execute_command(
                instance,
                ["just", "setup"],
                cwd=remote_path,
                env=container_env,
            )
            if exit_code != 0:
                config.error("just setup failed")
                if stdout:
                    click.echo(f"stdout:\n{stdout}")
                if stderr:
                    click.echo(f"stderr:\n{stderr}")
                sys.exit(1)
            config.success("just setup completed")

            # Step 6: Run just validate
            config.info("Running just validate...")
            exit_code, stdout, stderr = manager.execute_command(
                instance,
                ["just", "validate"],
                cwd=remote_path,
                env=container_env,
            )
            if exit_code != 0:
                config.error("just validate failed")
                if stdout:
                    click.echo(f"stdout:\n{stdout}")
                if stderr:
                    click.echo(f"stderr:\n{stderr}")
                sys.exit(1)

            config.success(f"Initialized template {template_name} passed all tests!")

    except Exception as e:
        config.error(f"Test failed: {e}")
        sys.exit(1)


@cli.command("list-templates")
@pass_config
def list_templates(config: Config):
    """List available cookiecutter templates."""
    templates = get_available_templates()
    click.echo("Available templates:")
    for template in templates:
        click.echo(f"  • {template}")


@cli.command("list-containers")
@pass_config
def list_containers(config: Config):
    """List test containers with their snapshots."""
    manager = config.get_manager()
    containers = manager.list_test_containers()

    if not containers:
        config.info("No test containers found")
        return

    click.echo("Test containers:")
    for container in containers:
        status = container.status
        snapshots = manager.list_snapshots(container)
        snapshot_str = ", ".join(snapshots) if snapshots else "none"
        click.echo(f"  • {container.name} [{status}] - snapshots: {snapshot_str}")


@cli.command("restore")
@click.argument("container_name")
@click.option("--pristine", is_flag=True, help="Restore to pristine state (clean Ubuntu + just)")
@pass_config
def restore(config: Config, container_name: str, pristine: bool):
    """Restore a container to a snapshot.

    By default, restores to the pre-test snapshot. Use --pristine to restore
    to the pristine state (clean Ubuntu with just installed).
    """
    manager = config.get_manager()

    if not manager.container_exists(container_name):
        config.error(f"Container '{container_name}' not found")
        sys.exit(1)

    container = manager.get_container(container_name)
    snapshot_name = SNAPSHOT_PRISTINE if pristine else SNAPSHOT_PRE_TEST

    if not manager.has_snapshot(container, snapshot_name):
        config.error(f"Snapshot '{snapshot_name}' not found for container '{container_name}'")
        available = manager.list_snapshots(container)
        if available:
            config.info(f"Available snapshots: {', '.join(available)}")
        sys.exit(1)

    config.info(f"Restoring container '{container_name}' to snapshot '{snapshot_name}'...")
    manager.restore_snapshot(container, snapshot_name)
    config.success(f"Container restored to '{snapshot_name}'")


@cli.command("delete")
@click.argument("container_name")
@click.option("--force", "-f", is_flag=True, help="Skip confirmation")
@pass_config
def delete(config: Config, container_name: str, force: bool):
    """Delete a test container."""
    manager = config.get_manager()

    if not manager.container_exists(container_name):
        config.error(f"Container '{container_name}' not found")
        sys.exit(1)

    if not force:
        if not click.confirm(f"Delete container '{container_name}'?"):
            config.info("Cancelled")
            return

    container = manager.get_container(container_name)
    config.info(f"Deleting container '{container_name}'...")
    manager.delete_container(container)
    config.success(f"Container '{container_name}' deleted")


def main():
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
