"""LXD container lifecycle management for template testing."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path
from typing import TYPE_CHECKING

import click
import pylxd
from pylxd.exceptions import NotFound

if TYPE_CHECKING:
    from pylxd.models.instance import Instance

# Snapshot names
SNAPSHOT_PRISTINE = "pristine"
SNAPSHOT_PRE_TEST = "pre-test"


class LXDContainerManager:
    """Manages LXD container lifecycle for testing.

    Handles container creation, command execution, file transfer, and cleanup.
    Supports both local and remote LXD hosts via environment variables.
    """

    def __init__(
        self,
        client: pylxd.Client,
        base_image: str = "ubuntu:24.04",
    ):
        self.client = client
        self.base_image = base_image
        self.containers: list[Instance] = []

    def container_exists(self, name: str) -> bool:
        """Check if a container with the given name exists."""
        try:
            self.client.instances.get(name)
            return True
        except NotFound:
            return False

    def get_container(self, name: str) -> Instance:
        """Get an existing container by name."""
        container = self.client.instances.get(name)
        if container not in self.containers:
            self.containers.append(container)
        return container

    def get_or_create_container(self, name: str) -> tuple[Instance, bool]:
        """Get existing container or create a new one.

        Returns:
            Tuple of (container, is_new) where is_new is True if container was created.
        """
        if self.container_exists(name):
            container = self.get_container(name)
            # Ensure container is running
            if container.status != "Running":
                container.start(wait=True)
                self._wait_for_ready(container)
            return container, False
        else:
            container = self.create_container(name)
            return container, True

    def create_container(self, name: str) -> Instance:
        """Create and start a new container.

        The base_image can be:
        - A local alias (e.g., "ubuntu-2404")
        - A remote image reference (e.g., "ubuntu:24.04" or "images:ubuntu/24.04")
        """
        # Parse image reference
        if ":" in self.base_image:
            # Remote image reference (e.g., "ubuntu:24.04" or "images:ubuntu/24.04")
            parts = self.base_image.split(":", 1)
            server = parts[0]
            alias = parts[1]

            # Map common server names to their URLs
            server_urls = {
                "ubuntu": "https://cloud-images.ubuntu.com/releases",
                "images": "https://images.linuxcontainers.org",
            }

            server_url = server_urls.get(server, f"https://{server}")

            config = {
                "name": name,
                "source": {
                    "type": "image",
                    "mode": "pull",
                    "server": server_url,
                    "protocol": "simplestreams",
                    "alias": alias,
                },
            }
        else:
            # Local alias
            config = {
                "name": name,
                "source": {
                    "type": "image",
                    "alias": self.base_image,
                },
            }

        container = self.client.instances.create(config, wait=True)
        container.start(wait=True)
        self.containers.append(container)

        self._wait_for_ready(container)
        return container

    def _wait_for_ready(self, container: Instance, timeout: int = 120):
        """Wait for container to be fully operational (systemd ready)."""
        start = time.time()
        while time.time() - start < timeout:
            try:
                result = container.execute(["systemctl", "is-system-running"])
                state = result.stdout.strip() if result.stdout else ""
                if state in ("running", "degraded"):
                    return
            except Exception:
                pass
            time.sleep(2)
        raise TimeoutError(f"Container {container.name} not ready after {timeout}s")

    def install_just(self, container: Instance):
        """Install just command runner and essential build tools on Ubuntu 24.04."""
        commands = [
            ["apt-get", "update"],
            # Install just, git, pipx, and build-essential (needed for Spack)
            ["apt-get", "install", "-y", "just", "git", "pipx", "build-essential"],
        ]
        for cmd in commands:
            result = container.execute(cmd)
            if result.exit_code != 0:
                raise RuntimeError(f"Failed to run {cmd}: {result.stderr}")

    def push_directory(
        self,
        container: Instance,
        local_path: Path,
        remote_path: str,
        git_tracked_only: bool = True,
    ):
        """Push a directory to the container.

        Args:
            container: Target container
            local_path: Local directory path
            remote_path: Remote destination path
            git_tracked_only: If True, only push files tracked by git (including
                uncommitted changes but excluding .gitignore'd files). This is
                much faster and avoids pushing incompatible venvs.
        """
        if git_tracked_only and (local_path / ".git").exists():
            self._push_git_tracked_files(container, local_path, remote_path)
        else:
            container.files.recursive_put(str(local_path), remote_path, mode=True)

    def _push_git_tracked_files(
        self,
        container: Instance,
        local_path: Path,
        remote_path: str,
    ):
        """Push only git-tracked files to the container.

        This includes:
        - Files tracked by git (committed or staged)
        - Untracked files that are not in .gitignore

        This excludes:
        - .venv, .pytest_cache, .ruff_cache, etc.
        - Any files matching .gitignore patterns
        """
        # Get list of tracked files (including modified/staged)
        result = subprocess.run(
            ["git", "ls-files"],
            cwd=local_path,
            capture_output=True,
            text=True,
            check=True,
        )
        tracked_files = set(result.stdout.strip().split("\n")) if result.stdout.strip() else set()

        # Get list of untracked but not ignored files
        result = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard"],
            cwd=local_path,
            capture_output=True,
            text=True,
            check=True,
        )
        untracked_files = set(result.stdout.strip().split("\n")) if result.stdout.strip() else set()

        # Combine both sets
        all_files = tracked_files | untracked_files

        # Create remote directory structure
        container.execute(["mkdir", "-p", remote_path])

        # Collect all directories we need to create
        dirs_to_create = set()
        for file_path in all_files:
            parent = str(Path(file_path).parent)
            if parent and parent != ".":
                dirs_to_create.add(parent)

        # Create directories in batches
        if dirs_to_create:
            # Sort to ensure parent dirs are created before children
            sorted_dirs = sorted(dirs_to_create)
            # Create in batches of 50 to avoid command line length limits
            batch_size = 50
            for i in range(0, len(sorted_dirs), batch_size):
                batch = sorted_dirs[i : i + batch_size]
                remote_dirs = [f"{remote_path}/{d}" for d in batch]
                container.execute(["mkdir", "-p"] + remote_dirs)

        # Push files with progress indicator
        total_files = len(all_files)
        click.echo(f"  Pushing {total_files} files...")

        for idx, file_path in enumerate(sorted(all_files), 1):
            local_file = local_path / file_path
            remote_file = f"{remote_path}/{file_path}"

            if local_file.is_file():
                # Read file content and push
                try:
                    content = local_file.read_bytes()
                    container.files.put(remote_file, content)

                    # Get file mode and set it
                    mode = local_file.stat().st_mode & 0o777
                    container.execute(["chmod", oct(mode)[2:], remote_file])
                except Exception as e:
                    click.echo(f"  Warning: Failed to push {file_path}: {e}")

            # Show progress every 100 files
            if idx % 100 == 0 or idx == total_files:
                click.echo(f"  Progress: {idx}/{total_files} files")

    def execute_command(
        self,
        container: Instance,
        command: list[str],
        cwd: str | None = None,
        env: dict[str, str] | None = None,
    ) -> tuple[int, str, str]:
        """Execute a command in the container.

        Returns (exit_code, stdout, stderr).
        """
        result = container.execute(command, cwd=cwd, environment=env or {})
        stdout = result.stdout if result.stdout else ""
        stderr = result.stderr if result.stderr else ""
        return result.exit_code, stdout, stderr

    def cleanup(self):
        """Delete all managed containers."""
        for container in self.containers:
            try:
                container.stop(wait=True)
            except Exception:
                pass
            try:
                container.delete(wait=True)
            except Exception:
                pass
        self.containers.clear()

    def delete_container(self, container: Instance):
        """Delete a specific container."""
        try:
            if container.status == "Running":
                container.stop(wait=True)
        except Exception:
            pass
        container.delete(wait=True)
        if container in self.containers:
            self.containers.remove(container)

    def create_snapshot(self, container: Instance, name: str):
        """Create a snapshot of the container.

        If a snapshot with the same name exists, it will be deleted first.
        Container must be stopped to create a snapshot.
        """
        # Delete existing snapshot if it exists
        if self.has_snapshot(container, name):
            self.delete_snapshot(container, name)

        # Stop container if running (required for snapshot)
        was_running = container.status == "Running"
        if was_running:
            container.stop(wait=True)

        # Create snapshot - pylxd 2.3.x expects name as a string
        container.snapshots.create(name, wait=True)

        # Restart if it was running
        if was_running:
            container.start(wait=True)
            self._wait_for_ready(container)

    def restore_snapshot(self, container: Instance, name: str):
        """Restore container to a snapshot.

        Container will be stopped, restored, and restarted.
        """
        if not self.has_snapshot(container, name):
            raise ValueError(f"Snapshot '{name}' does not exist for container '{container.name}'")

        # Stop container if running
        if container.status == "Running":
            container.stop(wait=True)

        # Restore snapshot
        snapshot = container.snapshots.get(name)
        snapshot.restore(wait=True)

        # Restart container
        container.start(wait=True)
        self._wait_for_ready(container)

    def delete_snapshot(self, container: Instance, name: str):
        """Delete a snapshot from the container."""
        if self.has_snapshot(container, name):
            snapshot = container.snapshots.get(name)
            snapshot.delete(wait=True)

    def list_snapshots(self, container: Instance) -> list[str]:
        """List all snapshot names for a container."""
        return [s.name for s in container.snapshots.all()]

    def has_snapshot(self, container: Instance, name: str) -> bool:
        """Check if container has a specific snapshot."""
        return name in self.list_snapshots(container)

    def list_all_containers(self) -> list[Instance]:
        """List all containers on the LXD host."""
        return self.client.instances.all()

    def list_test_containers(self, prefix: str = "test-") -> list[Instance]:
        """List containers with names starting with the given prefix."""
        return [c for c in self.list_all_containers() if c.name.startswith(prefix)]


def get_lxd_client() -> pylxd.Client:
    """Get LXD client based on environment configuration.

    Environment variables:
        LXD_ENDPOINT: LXD endpoint. Can be:
            - http://host:port (for SSH tunnel to Unix socket)
            - https://host:8443 (for direct HTTPS connection)
        LXD_CERT: Path to client certificate (default: ~/.config/lxc/client.crt)
        LXD_KEY: Path to client key (default: ~/.config/lxc/client.key)

    If LXD_ENDPOINT is not set, connects to local LXD via Unix socket.
    """
    lxd_endpoint = os.environ.get("LXD_ENDPOINT")

    if lxd_endpoint:
        if lxd_endpoint.startswith("https://"):
            # HTTPS connection requires certificates
            cert_path = os.environ.get("LXD_CERT", "~/.config/lxc/client.crt")
            key_path = os.environ.get("LXD_KEY", "~/.config/lxc/client.key")

            return pylxd.Client(
                endpoint=lxd_endpoint,
                cert=(os.path.expanduser(cert_path), os.path.expanduser(key_path)),
                verify=False,
            )
        else:
            # HTTP connection (e.g., SSH tunnel to Unix socket) - no certs needed
            return pylxd.Client(endpoint=lxd_endpoint)
    else:
        return pylxd.Client()
