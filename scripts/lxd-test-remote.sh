#!/usr/bin/env bash
# Run LXD template tests on a remote host via SSH tunnel
#
# This script creates an SSH tunnel to forward the remote LXD Unix socket
# to a local port, then runs the Python test framework locally which
# connects to the remote LXD through the tunnel.
#
# Usage: ./scripts/lxd-test-remote.sh <ssh_host> <test_type> <template_name> [image]
#
# Arguments:
#   ssh_host      - SSH destination (e.g., adam@192.168.42.106)
#   test_type     - "full" for Playbook A, "initialized" for Playbook B
#   template_name - Name of the template to test (e.g., simple-python-1)
#   image         - Container image (default: ubuntu:24.04)
#
# Example:
#   ./scripts/lxd-test-remote.sh adam@192.168.42.106 full simple-python-1

set -euo pipefail

if [[ $# -lt 3 ]]; then
	echo "Usage: $0 <ssh_host> <test_type> <template_name> [image]"
	echo ""
	echo "Arguments:"
	echo "  ssh_host      - SSH destination (e.g., adam@192.168.42.106)"
	echo "  test_type     - 'full' for Playbook A, 'initialized' for Playbook B"
	echo "  template_name - Name of the template to test (e.g., simple-python-1)"
	echo "  image         - Container image (default: ubuntu:24.04)"
	echo ""
	echo "This script creates an SSH tunnel to the remote LXD socket and runs"
	echo "tests inside LXD containers on the remote host."
	exit 1
fi

SSH_HOST="$1"
TEST_TYPE="$2"
TEMPLATE_NAME="$3"
IMAGE="${4:-ubuntu:24.04}"

# Local port for the SSH tunnel (use a high port to avoid conflicts)
LOCAL_PORT=18443

# Remote LXD socket path (standard location for snap-installed LXD)
REMOTE_LXD_SOCKET="/var/snap/lxd/common/lxd/unix.socket"

# Get the repository root (parent of scripts/)
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "=== LXD Remote Test via SSH Tunnel ==="
echo "Host: $SSH_HOST"
echo "Test type: $TEST_TYPE"
echo "Template: $TEMPLATE_NAME"
echo "Image: $IMAGE"
echo "Local tunnel port: $LOCAL_PORT"
echo ""

# Function to clean up the SSH tunnel
cleanup() {
	if [[ -n "${TUNNEL_PID:-}" ]]; then
		echo ""
		echo "==> Cleaning up SSH tunnel (PID: $TUNNEL_PID)..."
		kill "$TUNNEL_PID" 2>/dev/null || true
	fi
}
trap cleanup EXIT

# Step 1: Create SSH tunnel to forward local port to remote LXD socket
echo "==> Creating SSH tunnel to remote LXD..."
ssh -L "$LOCAL_PORT:$REMOTE_LXD_SOCKET" "$SSH_HOST" -N -f -o ExitOnForwardFailure=yes
TUNNEL_PID=$(pgrep -f "ssh -L $LOCAL_PORT:$REMOTE_LXD_SOCKET $SSH_HOST" | head -1)

if [[ -z "$TUNNEL_PID" ]]; then
	echo "ERROR: Failed to create SSH tunnel"
	exit 1
fi

echo "SSH tunnel established (PID: $TUNNEL_PID)"

# Wait a moment for the tunnel to be ready
sleep 1

# Step 2: Run the Python test framework with the tunnel endpoint
echo ""
echo "==> Running tests via tunnel..."

# Set environment variables for the test framework
# Use http:// since the Unix socket speaks plain HTTP, not HTTPS
export LXD_ENDPOINT="http://localhost:$LOCAL_PORT"
export LXD_IMAGE="$IMAGE"

cd "$REPO_ROOT/tests/lxd"

# Ensure dependencies are installed
if [[ ! -d ".venv" ]]; then
	echo "Installing test dependencies..."
	poetry install
fi

# Run the appropriate test
if [[ "$TEST_TYPE" == "full" ]]; then
	poetry run pytest test_full_template.py -k "$TEMPLATE_NAME" -v
elif [[ "$TEST_TYPE" == "initialized" ]]; then
	poetry run pytest test_initialized_template.py -k "$TEMPLATE_NAME" -v
else
	echo "ERROR: Unknown test type '$TEST_TYPE'. Use 'full' or 'initialized'."
	exit 1
fi

echo ""
echo "=== Test completed ==="
