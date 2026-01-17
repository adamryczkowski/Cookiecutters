# LXD Container Tests for Cookiecutter Templates

This directory contains automated tests that run cookiecutter templates inside isolated LXD containers running vanilla Ubuntu 24.04 LTS.

## Prerequisites

1. **Install LXD**:
   ```bash
   sudo snap install lxd
   sudo lxd init --auto
   sudo adduser $USER lxd
   newgrp lxd
   ```

2. **Download Ubuntu 24.04 image**:
   ```bash
   lxc image copy ubuntu:24.04 local: --alias ubuntu-2404
   ```

3. **Install test dependencies**:
   ```bash
   cd tests/lxd
   poetry install
   ```

## Test Playbooks

### Playbook A: Full Template Test

Tests the entire template generation and setup process inside the container:

1. Spawn a new Ubuntu 24.04 LXD container
2. Install bare minimum: `just` command runner
3. Copy the Cookiecutter source to the container
4. Run `just setup` inside the container
5. Run `just test-the-template <template-name>` inside the container

```bash
# Default: ubuntu:24.04 on local LXD
just test-template-in-container simple-python-1

# Explicit image and host
just test-template-in-container simple-python-1 image=ubuntu:24.04 host=local
```

### Playbook B: Initialized Template Test

Tests a pre-initialized template as if a user had cloned it from git:

1. Initialize the specific template locally
2. Spawn a new Ubuntu 24.04 LXD container
3. Install bare minimum: `just` command runner
4. Copy the initialized template to the container
5. Run `just setup` inside the container
6. Run `just validate` inside the container

```bash
# Default: ubuntu:24.04 on local LXD
just test-initialized-in-container simple-python-1

# Explicit image and host
just test-initialized-in-container simple-python-1 image=ubuntu:24.04 host=local
```

## CLI Usage

The test framework provides a CLI (`lxd-test`) for running tests with support for container
reuse, snapshots, and recovery.

### Installation (Recommended: Workspace venv)

The easiest way to use the CLI is through the unified workspace venv:

```bash
# From the repository root
just setup

# Activate the workspace venv
eval $(poetry env activate)

# Now lxd-test is available
lxd-test --help
```

### Alternative: Standalone Installation

```bash
cd tests/lxd
poetry install
eval $(poetry env activate)
```

### Commands

#### test-full - Playbook A: Full Template Test

```bash
# Test with auto-generated container name
lxd-test test-full simple-python-1

# Test with named container (reuse if exists)
lxd-test test-full simple-python-1 --container my-test-container

# Test with custom image
lxd-test test-full simple-python-1 --image ubuntu:24.04

# Skip creating pre-test snapshot
lxd-test test-full simple-python-1 --no-snapshot
```

#### test-initialized - Playbook B: Initialized Template Test

```bash
# Test with auto-generated container name
lxd-test test-initialized simple-python-1

# Test with named container (reuse if exists)
lxd-test test-initialized simple-python-1 --container my-init-container
```

#### list-templates - List Available Templates

```bash
lxd-test list-templates
```

#### list-containers - List Test Containers

```bash
lxd-test list-containers
```

#### restore - Restore Container to Snapshot

```bash
# Restore to pre-test snapshot (undo last test)
lxd-test restore my-test-container

# Restore to pristine state (clean Ubuntu + just)
lxd-test restore my-test-container --pristine
```

#### delete - Delete a Test Container

```bash
# Delete with confirmation
lxd-test delete my-test-container

# Delete without confirmation
lxd-test delete my-test-container --force
```

### Global Options

| Option | Description | Default |
|--------|-------------|---------|
| `--container` / `-c` | Container name (reuse if exists) | Auto-generated |
| `--image` | Container image to use | `ubuntu:24.04` |
| `--endpoint` | LXD endpoint (http:// or https://) | Local socket |
| `--ssh-host` | SSH host for tunnel (e.g., `user@host`) | None |
| `--no-snapshot` | Skip creating pre-test snapshot | `False` |
| `--verbose` / `-v` | Verbose output | `False` |

### Container Lifecycle with Snapshots

The CLI creates snapshots at key points to enable quick recovery:

| Snapshot Name | Created When | Purpose |
|---------------|--------------|---------|
| `pristine` | After initial setup (just installed) | Reset to clean Ubuntu + just |
| `pre-test` | Before each test run | Restore to state before test |

**Workflow:**
1. First run: Creates container → installs just → creates `pristine` snapshot
2. Subsequent runs: Restores `pre-test` snapshot → runs test
3. On failure: Container is kept for debugging
4. Recovery: Use `lxd-test restore` to reset container state

## Running Tests (Alternative Methods)

### Using justfile

All test recipes accept these optional parameters:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `image` | `ubuntu:24.04` | Container image to use |
| `host` | `local` | LXD host (`local` or `https://host:8443`) |

### Single Template
```bash
# Playbook A - local LXD with ubuntu:24.04
just test-template-in-container simple-python-1

# Playbook A - explicit parameters
just test-template-in-container simple-python-1 image=ubuntu:24.04 host=local

# Playbook B - local LXD with ubuntu:24.04
just test-initialized-in-container simple-python-1

# Playbook B - on remote LXD host
just test-initialized-in-container simple-python-1 host=https://lxd.example.com:8443
```

### All Templates
```bash
# Sequential - local LXD
just test-all-in-containers

# Sequential - remote LXD
just test-all-in-containers host=https://lxd.example.com:8443

# Parallel (4 containers) - local LXD
just test-all-in-containers-parallel jobs=4

# Parallel - remote LXD with custom image
just test-all-in-containers-parallel jobs=4 image=ubuntu:24.04 host=https://lxd.example.com:8443
```

### Direct pytest
```bash
cd tests/lxd

# Local LXD with default image
poetry run pytest -v

# Custom image
LXD_IMAGE=ubuntu:24.04 poetry run pytest -v

# Remote LXD host
LXD_ENDPOINT=https://lxd.example.com:8443 poetry run pytest -v

# Filter by template
poetry run pytest -v -k "simple-python-1"

# Parallel execution
poetry run pytest -v -n 4
```

## Remote LXD Testing

There are two approaches for running tests on a remote LXD host:

### Recommended: SSH Tunnel Approach

This approach creates an SSH tunnel to the remote LXD Unix socket and runs tests
locally through the tunnel. This:
- Uses existing SSH access (no LXD network configuration needed)
- No port 8443 or certificate setup required
- Works through firewalls (only SSH port 22 needed)
- Runs the test framework locally (easier debugging)

**Architecture:**
```
Local Machine                          Remote Host (192.168.x.x)
    │                                        │
    ├── Python test framework                │
    │       │                                │
    │       └── pylxd ──► SSH tunnel ───────►│──► LXD Unix socket
    │                                        │         │
    │                                        │         └── Container
    │                                        │               │
    │                                        │               └── Template tests
    └────────────────────────────────────────┘
```

```bash
# Test a single template on remote host
just test-template-remote simple-python-1 ssh_host=adam@192.168.42.106

# Test with custom image
just test-template-remote simple-python-1 ssh_host=adam@192.168.42.106 image=ubuntu:24.04

# Test initialized template on remote host
just test-initialized-remote simple-python-1 ssh_host=adam@192.168.42.106
```

**Prerequisites on remote host:**
- LXD installed and configured (`sudo snap install lxd && sudo lxd init --auto`)
- User must be in the `lxd` group (`sudo adduser $USER lxd`)
- SSH access configured (key-based authentication recommended)

**How it works:**
1. Creates an SSH tunnel: `ssh -L 18443:/var/snap/lxd/common/lxd/unix.socket host -N -f`
2. Sets `LXD_ENDPOINT=http://localhost:18443` (plain HTTP, since Unix socket speaks HTTP)
3. Runs pytest locally, which connects to remote LXD through the tunnel
4. Cleans up the tunnel on exit

### Alternative: LXD REST API (Port 8443)

If you prefer to use LXD's REST API directly (without SSH tunnel), you need to:

1. **Configure LXD to listen on the network** (on remote host):
   ```bash
   lxc config set core.https_address :8443
   lxc config set core.trust_password "your-password"
   ```

2. **Add the remote** (on local machine):
   ```bash
   lxc remote add myremote 192.168.42.106 --accept-certificate
   # Enter the trust password when prompted
   ```

3. **Run tests with host parameter:**
   ```bash
   just test-all-in-containers host=https://192.168.42.106:8443
   ```

Or set environment variables for direct pytest usage:

```bash
export LXD_ENDPOINT="https://remote-host:8443"
export LXD_CERT="~/.config/lxc/client.crt"
export LXD_KEY="~/.config/lxc/client.key"

cd tests/lxd
poetry run pytest -v
```

## Debugging

Keep containers after test failure for debugging:

```bash
LXD_KEEP_CONTAINERS=1 just test-template-in-container simple-python-1
```

Then connect to the container:
```bash
lxc exec test-simple-python-1-<timestamp> -- bash
```

## File Structure

```
tests/lxd/
├── lxd_tests/                    # Python package
│   ├── __init__.py
│   ├── cli.py                    # Click CLI (lxd-test command)
│   └── container_manager.py      # LXD container lifecycle management
├── conftest.py                   # Shared pytest fixtures
├── pyproject.toml                # Poetry dependencies & entry point
├── README.md                     # This file
├── test_full_template.py         # Playbook A tests (pytest)
└── test_initialized_template.py  # Playbook B tests (pytest)
```

## Workspace Integration

The `lxd-test` CLI is part of the unified workspace venv. After running `just setup`
from the repository root, the following CLIs are available:

| CLI | Source | Description |
|-----|--------|-------------|
| `lxd-test` | `tests/lxd/` | LXD container test framework |
| `monorepo-builder` | `scripts/monorepo-builder/` | Combine multiple templates |
| `spack-version-discovery` | `version-discovery/` | Version discovery for templates |

To activate: `eval $(poetry env activate)` from the repository root.
