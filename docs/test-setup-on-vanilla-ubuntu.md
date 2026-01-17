# Automated Test Framework for Cookiecutter Templates on Vanilla Ubuntu 24.04 LTS

## Overview

This document describes a framework for automated testing of cookiecutter templates inside isolated LXD containers running vanilla Ubuntu 24.04 LTS. The framework supports two testing playbooks:

1. **Playbook A: Full Template Test** - Tests the entire template generation and setup process inside the container
2. **Playbook B: Initialized Template Test** - Tests a pre-initialized template as if a user had cloned it from git

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Local/Remote Host                                │
│  ┌─────────────────────────────────────────────────────────────────────┐│
│  │                    Test Framework (Python)                          ││
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────────┐ ││
│  │  │   pytest    │  │   pylxd     │  │  SSH Connection Manager     │ ││
│  │  │  fixtures   │  │  (LXD API)  │  │  (for remote LXD hosts)     │ ││
│  │  └─────────────┘  └─────────────┘  └─────────────────────────────┘ ││
│  └─────────────────────────────────────────────────────────────────────┘│
│                                    │                                     │
│                                    ▼                                     │
│  ┌─────────────────────────────────────────────────────────────────────┐│
│  │                         LXD Host                                    ││
│  │  ┌───────────────────┐  ┌───────────────────┐  ┌─────────────────┐ ││
│  │  │ Ubuntu 24.04 LTS  │  │ Ubuntu 24.04 LTS  │  │ Ubuntu 24.04    │ ││
│  │  │   Container #1    │  │   Container #2    │  │  Container #N   │ ││
│  │  │  (template test)  │  │  (template test)  │  │ (template test) │ ││
│  │  └───────────────────┘  └───────────────────┘  └─────────────────┘ ││
│  └─────────────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────┘
```

## Technology Stack

### Recommended Language and Framework

**Python 3.12+ with pytest** is recommended for the following reasons:

1. **pylxd** - Official Python library for LXD REST API (v2.3.7, Nov 2025)
   - Supports local and remote LXD connections
   - Certificate-based authentication for remote access
   - Full container lifecycle management
   - File transfer via `instance.files.put/get/recursive_put/recursive_get`

2. **pytest** - Industry-standard Python testing framework
   - Fixture-based setup/teardown for container lifecycle
   - Parallel test execution with pytest-xdist
   - Rich assertion introspection
   - Extensive plugin ecosystem

3. **Fabric/Paramiko** - For SSH-based remote LXD host management (alternative to direct pylxd remote)

### Dependencies

```toml
# pyproject.toml
[tool.poetry.dependencies]
python = "^3.12"
pylxd = "^2.3.7"
pytest = "^8.0"
pytest-xdist = "^3.5"  # Parallel test execution
fabric = "^3.2"        # SSH automation (optional)
```

## Alternative Approach: Ansible

Ansible is a viable alternative to the pytest/pylxd approach. Here's a detailed comparison:

### Ansible LXD Support (as of Jan 2026)

Ansible provides LXD support through the `community.general` collection (v12.2.0):

- **`community.general.lxd_container`** - Create, manage, and delete LXD containers
- **`community.general.lxd`** - Connection plugin to run tasks inside LXD containers

```bash
# Install the collection
ansible-galaxy collection install community.general
```

### Ansible Playbook Example

```yaml
# playbooks/test-template.yml
---
- name: Test cookiecutter template in LXD container
  hosts: localhost
  connection: local
  vars:
    container_name: "test-{{ template_name }}-{{ ansible_date_time.epoch }}"
    cookiecutter_source: "{{ playbook_dir }}/.."

  tasks:
    - name: Create Ubuntu 24.04 container
      community.general.lxd_container:
        name: "{{ container_name }}"
        state: started
        source:
          type: image
          mode: pull
          server: https://cloud-images.ubuntu.com/releases/
          protocol: simplestreams
          alias: "24.04"
        wait_for_ipv4_addresses: true
        timeout: 600
      register: container_info

    - name: Wait for container to be ready
      delegate_to: "{{ container_name }}"
      connection: community.general.lxd
      ansible.builtin.wait_for_connection:
        timeout: 60

    - name: Install just command runner
      delegate_to: "{{ container_name }}"
      connection: community.general.lxd
      ansible.builtin.apt:
        name: just
        state: present
        update_cache: yes

    - name: Copy Cookiecutter source to container
      delegate_to: "{{ container_name }}"
      connection: community.general.lxd
      ansible.builtin.copy:
        src: "{{ cookiecutter_source }}/"
        dest: /home/ubuntu/Cookiecutters/
        mode: preserve

    - name: Run just setup
      delegate_to: "{{ container_name }}"
      connection: community.general.lxd
      ansible.builtin.command:
        cmd: just setup
        chdir: /home/ubuntu/Cookiecutters
      register: setup_result
      failed_when: setup_result.rc != 0

    - name: Run just test-the-template
      delegate_to: "{{ container_name }}"
      connection: community.general.lxd
      ansible.builtin.command:
        cmd: "just test-the-template {{ template_name }}"
        chdir: /home/ubuntu/Cookiecutters
      register: test_result
      failed_when: test_result.rc != 0

  always:
    - name: Delete container
      community.general.lxd_container:
        name: "{{ container_name }}"
        state: absent
      when: container_name is defined
```

### Comparison: pytest/pylxd vs Ansible

| Aspect | pytest/pylxd | Ansible |
|--------|--------------|---------|
| **Learning Curve** | Familiar to Python developers | Requires YAML/Ansible knowledge |
| **Test Assertions** | Rich pytest assertions, parametrization | Limited (command exit codes) |
| **Parallel Execution** | pytest-xdist (easy) | Requires async/forks configuration |
| **Debugging** | Python debugger, IDE integration | ansible-playbook -vvv, limited |
| **CI/CD Integration** | Native pytest support everywhere | Requires ansible installation |
| **File Transfer** | pylxd `files.recursive_put` | `ansible.builtin.copy` (slower) |
| **Container Lifecycle** | Full API control | Module-based (declarative) |
| **Remote LXD** | Direct HTTPS or SSH tunnel | Via LXD connection plugin |
| **Error Handling** | Python exceptions, try/catch | `failed_when`, `rescue` blocks |
| **Extensibility** | Python code, fixtures | Roles, collections |
| **Dependencies** | pylxd, pytest | ansible, community.general |
| **Idempotency** | Manual (test isolation) | Built-in (Ansible philosophy) |

### When to Choose Ansible

**Choose Ansible if:**
- Your team already uses Ansible for infrastructure management
- You need declarative, idempotent container provisioning
- You want to integrate with existing Ansible roles/playbooks
- You prefer YAML over Python for test definitions
- You need to orchestrate multiple hosts simultaneously

**Choose pytest/pylxd if:**
- You want rich test assertions and parametrization
- You need easy parallel test execution
- Your team is more comfortable with Python
- You want IDE debugging support
- You need fine-grained control over container operations
- You want to integrate with existing Python test infrastructure

### Hybrid Approach

You can combine both approaches:

1. **Use Ansible for container provisioning** (create, configure base image)
2. **Use pytest for test execution and assertions**

```python
# tests/lxd/conftest.py
import subprocess
import pytest

@pytest.fixture(scope="session")
def provisioned_container(template_name):
    """Use Ansible to provision container, then run pytest tests."""
    container_name = f"test-{template_name}"

    # Provision with Ansible
    subprocess.run([
        "ansible-playbook",
        "playbooks/provision-container.yml",
        "-e", f"container_name={container_name}",
        "-e", f"template_name={template_name}",
    ], check=True)

    yield container_name

    # Cleanup with Ansible
    subprocess.run([
        "ansible-playbook",
        "playbooks/cleanup-container.yml",
        "-e", f"container_name={container_name}",
    ], check=True)
```

### Recommendation

For this specific use case (testing cookiecutter templates), **pytest/pylxd is recommended** because:

1. **Test-centric workflow**: The primary goal is testing, not provisioning
2. **Rich assertions**: pytest provides better test failure diagnostics
3. **Parallel execution**: pytest-xdist is simpler than Ansible async
4. **Python ecosystem**: The Cookiecutter project is Python-based
5. **Debugging**: Python debugging is more accessible than Ansible debugging

However, if your organization has strong Ansible expertise and existing infrastructure, Ansible is a perfectly valid choice that can achieve the same goals.

## LXD Setup Requirements

### On the LXD Host (Local or Remote)

```bash
# Install LXD via snap
sudo snap install lxd

# Initialize LXD with defaults (or customize)
sudo lxd init --auto

# Add user to lxd group
sudo adduser $USER lxd
newgrp lxd

# For remote access, configure HTTPS endpoint
lxc config set core.https_address :8443
lxc config set core.trust_password "your-secure-password"
```

### Ubuntu 24.04 Container Image

```bash
# Pre-download the Ubuntu 24.04 image
lxc image copy ubuntu:24.04 local: --alias ubuntu-2404

# Verify image is available
lxc image list local: | grep ubuntu-2404
```

## Playbook A: Full Template Test

### Algorithm

1. Spawn a new Ubuntu 24.04 LXD container
2. Install bare minimum: `just` command runner
3. Copy the Cookiecutter source to the container
4. Run `just setup` inside the container, verify no errors
5. Run `just test-the-template <template-name>` inside the container, verify no errors
6. Clean up: delete the container

### Implementation

```python
# tests/lxd/test_full_template.py

import pytest
import pylxd
import tempfile
import time
from pathlib import Path

class LXDContainerManager:
    """Manages LXD container lifecycle for testing."""

    def __init__(self, client: pylxd.Client, base_image: str = "ubuntu:24.04"):
        self.client = client
        self.base_image = base_image
        self.containers = []

    def create_container(self, name: str) -> pylxd.models.Instance:
        """Create and start a new container."""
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

        # Wait for container to be fully ready
        self._wait_for_ready(container)
        return container

    def _wait_for_ready(self, container, timeout: int = 60):
        """Wait for container to be fully operational."""
        start = time.time()
        while time.time() - start < timeout:
            try:
                result = container.execute(["systemctl", "is-system-running"])
                state = result.stdout.strip()
                if state in ("running", "degraded"):
                    return
            except Exception:
                pass
            time.sleep(1)
        raise TimeoutError(f"Container {container.name} not ready after {timeout}s")

    def install_just(self, container):
        """Install just command runner on Ubuntu 24.04."""
        commands = [
            ["apt-get", "update"],
            ["apt-get", "install", "-y", "just"],
        ]
        for cmd in commands:
            result = container.execute(cmd)
            if result.exit_code != 0:
                raise RuntimeError(f"Failed to run {cmd}: {result.stderr}")

    def push_directory(self, container, local_path: Path, remote_path: str):
        """Recursively push a directory to the container."""
        for item in local_path.rglob("*"):
            if item.is_file():
                relative = item.relative_to(local_path)
                remote_file = f"{remote_path}/{relative}"

                # Create parent directories
                remote_dir = str(Path(remote_file).parent)
                container.files.mk_dir(remote_dir)

                # Push file content
                with open(item, "rb") as f:
                    container.files.put(remote_file, f.read())

    def execute_command(self, container, command: list, cwd: str = None) -> tuple:
        """Execute a command in the container and return (exit_code, stdout, stderr)."""
        if cwd:
            command = ["bash", "-c", f"cd {cwd} && {' '.join(command)}"]

        result = container.execute(command)
        return result.exit_code, result.stdout, result.stderr

    def cleanup(self):
        """Delete all managed containers."""
        for container in self.containers:
            try:
                container.stop(wait=True)
                container.delete(wait=True)
            except Exception:
                pass
        self.containers.clear()


@pytest.fixture(scope="session")
def lxd_client():
    """Create LXD client connection."""
    # For local LXD
    return pylxd.Client()

    # For remote LXD (uncomment and configure):
    # return pylxd.Client(
    #     endpoint="https://remote-host:8443",
    #     cert=("client.crt", "client.key"),
    #     verify=False  # or path to CA cert
    # )


@pytest.fixture
def container_manager(lxd_client):
    """Provide a container manager with automatic cleanup."""
    manager = LXDContainerManager(lxd_client)
    yield manager
    manager.cleanup()


@pytest.fixture
def cookiecutter_source():
    """Path to the Cookiecutter repository root."""
    return Path(__file__).parent.parent.parent


class TestFullTemplate:
    """Test templates using Playbook A: Full Template Test."""

    @pytest.mark.parametrize("template_name", [
        "simple-python-1",
        "simple-cpp23",
        "simple-rust",
        "mcp-server-python",
        "bash",
        "asciidoc-framework",
        "slidev-presentation",
    ])
    def test_template_in_container(
        self,
        container_manager: LXDContainerManager,
        cookiecutter_source: Path,
        template_name: str,
    ):
        """Test a template end-to-end in a fresh Ubuntu 24.04 container."""
        container_name = f"test-{template_name}-{int(time.time())}"

        # Step 1: Create container
        container = container_manager.create_container(container_name)

        # Step 2: Install just
        container_manager.install_just(container)

        # Step 3: Copy Cookiecutter source
        remote_path = "/home/ubuntu/Cookiecutters"
        container_manager.push_directory(container, cookiecutter_source, remote_path)

        # Step 4: Run just setup
        exit_code, stdout, stderr = container_manager.execute_command(
            container,
            ["just", "setup"],
            cwd=remote_path
        )
        assert exit_code == 0, f"just setup failed:\nstdout: {stdout}\nstderr: {stderr}"

        # Step 5: Run just test-the-template
        exit_code, stdout, stderr = container_manager.execute_command(
            container,
            ["just", "test-the-template", template_name],
            cwd=remote_path
        )
        assert exit_code == 0, f"just test-the-template failed:\nstdout: {stdout}\nstderr: {stderr}"
```

## Playbook B: Initialized Template Test

### Algorithm

1. Initialize the specific template locally (simulating user running cookiecutter)
2. Spawn a new Ubuntu 24.04 LXD container
3. Install bare minimum: `just` command runner
4. Copy the initialized template to the container (simulating git clone)
5. Run `just setup` inside the container, verify no errors
6. Run `just validate` inside the container, verify no errors
7. Clean up: delete the container and local temp directory

### Implementation

```python
# tests/lxd/test_initialized_template.py

import pytest
import subprocess
import tempfile
import time
from pathlib import Path

from .test_full_template import LXDContainerManager


@pytest.fixture
def initialized_template(cookiecutter_source: Path, template_name: str):
    """Initialize a template locally and return the path."""
    with tempfile.TemporaryDirectory() as tmpdir:
        template_path = cookiecutter_source / "templates" / template_name

        # Run cookiecutter with no-input to generate project
        result = subprocess.run(
            [
                "cookiecutter",
                str(template_path),
                "--no-input",
                "-o", tmpdir,
            ],
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            raise RuntimeError(f"cookiecutter failed: {result.stderr}")

        # Find the generated project directory
        generated = list(Path(tmpdir).iterdir())
        if not generated:
            raise RuntimeError("No project generated")

        yield generated[0]


class TestInitializedTemplate:
    """Test templates using Playbook B: Initialized Template Test."""

    @pytest.mark.parametrize("template_name", [
        "simple-python-1",
        "simple-cpp23",
        "simple-rust",
        "mcp-server-python",
        "bash",
        "asciidoc-framework",
        "slidev-presentation",
    ])
    def test_initialized_template_in_container(
        self,
        container_manager: LXDContainerManager,
        cookiecutter_source: Path,
        template_name: str,
    ):
        """Test an initialized template in a fresh Ubuntu 24.04 container."""
        container_name = f"test-init-{template_name}-{int(time.time())}"

        # Step 1: Initialize template locally
        with tempfile.TemporaryDirectory() as tmpdir:
            template_path = cookiecutter_source / "templates" / template_name

            # Auto-select versions for templates that need them
            extra_context = self._get_auto_versions(template_name)

            cmd = [
                "cookiecutter",
                str(template_path),
                "--no-input",
                "-o", tmpdir,
            ]
            for key, value in extra_context.items():
                cmd.extend([key, value])

            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                pytest.fail(f"cookiecutter failed: {result.stderr}")

            generated = list(Path(tmpdir).iterdir())[0]

            # Initialize git repo (required for prek/validate)
            subprocess.run(["git", "init"], cwd=generated, check=True)
            subprocess.run(
                ["git", "config", "user.email", "test@example.com"],
                cwd=generated, check=True
            )
            subprocess.run(
                ["git", "config", "user.name", "Test User"],
                cwd=generated, check=True
            )
            subprocess.run(["git", "add", "-A"], cwd=generated, check=True)

            # Step 2: Create container
            container = container_manager.create_container(container_name)

            # Step 3: Install just
            container_manager.install_just(container)

            # Step 4: Copy initialized template
            remote_path = f"/home/ubuntu/{generated.name}"
            container_manager.push_directory(container, generated, remote_path)

            # Step 5: Run just setup
            exit_code, stdout, stderr = container_manager.execute_command(
                container,
                ["just", "setup"],
                cwd=remote_path
            )
            assert exit_code == 0, f"just setup failed:\nstdout: {stdout}\nstderr: {stderr}"

            # Step 6: Run just validate
            exit_code, stdout, stderr = container_manager.execute_command(
                container,
                ["just", "validate"],
                cwd=remote_path
            )
            assert exit_code == 0, f"just validate failed:\nstdout: {stdout}\nstderr: {stderr}"

    def _get_auto_versions(self, template_name: str) -> dict:
        """Get auto-selected versions for templates that require them."""
        # These would be determined by the version-discovery tool
        # For testing, we use reasonable defaults
        versions = {}

        if template_name in ("simple-python-1", "mcp-server-python", "complex-python-1"):
            versions["_python_version"] = "3.12"
        elif template_name == "simple-cpp23":
            versions["_gcc_version"] = "14"
            versions["_llvm_version"] = "18"
            versions["_cmake_version"] = "3.28"
            versions["_ninja_version"] = "1.11"
        elif template_name == "simple-rust":
            versions["_rust_version"] = "1.85"
        elif template_name == "slidev-presentation":
            versions["_node_version"] = "22"

        return versions
```

## Remote LXD Host Support

### SSH Tunnel Approach

For remote LXD hosts accessible via SSH, use an SSH tunnel to forward the LXD socket:

```python
# tests/lxd/remote.py

import subprocess
import socket
import time
from contextlib import contextmanager

@contextmanager
def ssh_tunnel_to_lxd(
    remote_host: str,
    remote_user: str = "adam",
    ssh_key: str = "~/.ssh/id_ed25519",
    local_port: int = 8443,
):
    """Create an SSH tunnel to a remote LXD server."""
    # Find available local port
    with socket.socket() as s:
        s.bind(("", 0))
        local_port = s.getsockname()[1]

    # Start SSH tunnel
    tunnel_cmd = [
        "ssh",
        "-i", ssh_key,
        "-L", f"{local_port}:/var/snap/lxd/common/lxd/unix.socket",
        "-N",
        f"{remote_user}@{remote_host}",
    ]

    tunnel = subprocess.Popen(tunnel_cmd)
    time.sleep(2)  # Wait for tunnel to establish

    try:
        yield f"http+unix://%2Fvar%2Fsnap%2Flxd%2Fcommon%2Flxd%2Funix.socket"
    finally:
        tunnel.terminate()
        tunnel.wait()
```

### Direct HTTPS Connection

For direct remote access, configure LXD to listen on HTTPS:

```python
# tests/lxd/conftest.py

import os
import pylxd

def get_lxd_client():
    """Get LXD client based on environment configuration."""
    lxd_endpoint = os.environ.get("LXD_ENDPOINT")

    if lxd_endpoint:
        # Remote LXD via HTTPS
        cert_path = os.environ.get("LXD_CERT", "~/.config/lxc/client.crt")
        key_path = os.environ.get("LXD_KEY", "~/.config/lxc/client.key")

        return pylxd.Client(
            endpoint=lxd_endpoint,
            cert=(os.path.expanduser(cert_path), os.path.expanduser(key_path)),
            verify=False,  # Or path to CA certificate
        )
    else:
        # Local LXD via Unix socket
        return pylxd.Client()
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LXD_ENDPOINT` | Remote LXD HTTPS endpoint (e.g., `https://host:8443`) | Local socket |
| `LXD_CERT` | Path to client certificate | `~/.config/lxc/client.crt` |
| `LXD_KEY` | Path to client key | `~/.config/lxc/client.key` |
| `LXD_IMAGE` | Ubuntu image to use | `ubuntu:24.04` |
| `TEST_TEMPLATES` | Comma-separated list of templates to test | All templates |

### pytest Configuration

```ini
# pytest.ini
[pytest]
testpaths = tests/lxd
markers =
    slow: marks tests as slow (deselect with '-m "not slow"')
    requires_lxd: marks tests that require LXD
addopts = -v --tb=short

# Parallel execution (adjust based on available resources)
# pytest -n 4  # Run 4 containers in parallel
```

## justfile Integration

Add these recipes to the main justfile:

```just
# Test a single template in an LXD container (Playbook A)
test-template-in-container template_name:
    #!/usr/bin/env bash
    set -euo pipefail
    cd tests/lxd
    poetry run pytest test_full_template.py -k "{{ template_name }}" -v

# Test an initialized template in an LXD container (Playbook B)
test-initialized-in-container template_name:
    #!/usr/bin/env bash
    set -euo pipefail
    cd tests/lxd
    poetry run pytest test_initialized_template.py -k "{{ template_name }}" -v

# Test all templates in LXD containers (both playbooks)
test-all-in-containers:
    #!/usr/bin/env bash
    set -euo pipefail
    cd tests/lxd
    poetry run pytest -v

# Test all templates in parallel (requires pytest-xdist)
test-all-in-containers-parallel jobs="4":
    #!/usr/bin/env bash
    set -euo pipefail
    cd tests/lxd
    poetry run pytest -v -n {{ jobs }}
```

## Directory Structure

```
Cookiecutters/
├── docs/
│   └── test-setup-on-vanilla-ubuntu.md  # This document
├── tests/
│   └── lxd/
│       ├── __init__.py
│       ├── conftest.py                  # Shared fixtures
│       ├── container_manager.py         # LXD container management
│       ├── test_full_template.py        # Playbook A tests
│       ├── test_initialized_template.py # Playbook B tests
│       └── pyproject.toml               # Test dependencies
├── templates/
│   ├── simple-python-1/
│   ├── simple-cpp23/
│   └── ...
└── justfile
```

## Error Handling and Debugging

### Container Cleanup on Failure

The framework ensures containers are cleaned up even on test failure:

```python
@pytest.fixture
def container_manager(lxd_client):
    manager = LXDContainerManager(lxd_client)
    try:
        yield manager
    finally:
        manager.cleanup()  # Always runs, even on failure
```

### Debugging Failed Tests

To keep containers for debugging:

```python
# Set environment variable to skip cleanup
# LXD_KEEP_CONTAINERS=1 pytest tests/lxd/

@pytest.fixture
def container_manager(lxd_client):
    manager = LXDContainerManager(lxd_client)
    yield manager
    if not os.environ.get("LXD_KEEP_CONTAINERS"):
        manager.cleanup()
```

### Logging Container Output

```python
def execute_command(self, container, command, cwd=None):
    result = container.execute(command)

    # Log output for debugging
    if result.exit_code != 0:
        print(f"Command failed: {command}")
        print(f"Exit code: {result.exit_code}")
        print(f"Stdout:\n{result.stdout}")
        print(f"Stderr:\n{result.stderr}")

    return result.exit_code, result.stdout, result.stderr
```

## Performance Considerations

### Container Caching

For faster test execution, consider using container snapshots:

```python
def get_or_create_base_container(self, name: str = "base-ubuntu-2404"):
    """Get or create a base container with just installed."""
    try:
        return self.client.instances.get(name)
    except pylxd.exceptions.NotFound:
        container = self.create_container(name)
        self.install_just(container)
        container.stop(wait=True)
        return container

def create_from_snapshot(self, base_name: str, new_name: str):
    """Create a new container from a base container snapshot."""
    base = self.get_or_create_base_container(base_name)

    # Create snapshot if not exists
    if not base.snapshots.exists("ready"):
        base.snapshots.create("ready", wait=True)

    # Copy from snapshot
    config = {
        "name": new_name,
        "source": {
            "type": "copy",
            "source": f"{base_name}/ready",
        },
    }
    return self.client.instances.create(config, wait=True)
```

### Parallel Execution

Use pytest-xdist for parallel test execution:

```bash
# Run 4 tests in parallel
pytest tests/lxd/ -n 4

# Run one test per CPU core
pytest tests/lxd/ -n auto
```

## Security Considerations

1. **Container Isolation**: Each test runs in a completely isolated container
2. **Network Access**: Containers have network access for package installation
3. **Cleanup**: Containers are automatically deleted after tests
4. **Credentials**: Use certificate-based authentication for remote LXD access

## References

- [LXD Documentation](https://documentation.ubuntu.com/lxd/en/latest/) (Dec 2025)
- [pylxd Documentation](https://pylxd.readthedocs.io/en/latest/) (v2.3.7)
- [just Command Runner](https://github.com/casey/just) (v1.46.0)
- [pytest Documentation](https://docs.pytest.org/)
- [Ubuntu 24.04 LTS](https://releases.ubuntu.com/24.04/)

## Appendix: Quick Start

### Local Testing

```bash
# 1. Install LXD
sudo snap install lxd
sudo lxd init --auto
sudo adduser $USER lxd
newgrp lxd

# 2. Install test dependencies
cd tests/lxd
poetry install

# 3. Run tests
poetry run pytest -v
```

### Remote Testing

```bash
# 1. Configure remote LXD access
export LXD_ENDPOINT="https://remote-host:8443"
export LXD_CERT="~/.config/lxc/client.crt"
export LXD_KEY="~/.config/lxc/client.key"

# 2. Run tests
cd tests/lxd
poetry run pytest -v
```
