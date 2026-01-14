"""mamba/micromamba environment manager implementation."""

from __future__ import annotations

import shutil
from pathlib import Path

from cookiecutter_hooks.core import run
from cookiecutter_hooks.env_managers.base import EnvManager

# mamba activation script template (no substitution needed, use as-is)
_ACTIVATION_SCRIPT = """\
# Auto-generated mamba activation script
# Source this file to activate the mamba environment

_PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
_ENV_DIR="$_PROJECT_DIR/.mamba-env"

# Find micromamba or mamba
if command -v micromamba >/dev/null 2>&1; then
    _MAMBA_CMD="micromamba"
elif command -v mamba >/dev/null 2>&1; then
    _MAMBA_CMD="mamba"
elif [[ -x "$HOME/.local/bin/micromamba" ]]; then
    _MAMBA_CMD="$HOME/.local/bin/micromamba"
else
    echo "Warning: mamba/micromamba not found" >&2
    unset _PROJECT_DIR _ENV_DIR _MAMBA_CMD
    return 1 2>/dev/null || exit 1
fi

# Activate the environment if it exists
if [[ -d "$_ENV_DIR" ]]; then
    eval "$($_MAMBA_CMD shell activate -p "$_ENV_DIR" 2>/dev/null)" || true
fi

unset _PROJECT_DIR _ENV_DIR _MAMBA_CMD
"""


def _get_ensure_script(readiness_check: str) -> str:
    """Generate the mamba ensure script with the given readiness check binary."""
    return f"""\
#!/usr/bin/env bash
# mamba-ensure.sh - Ensure mamba/micromamba is installed and the project environment is ready
# This script is called by the justfile to bootstrap mamba if needed.

set -euo pipefail

# Configuration
MICROMAMBA_VERSION="${{MICROMAMBA_VERSION:-latest}}"
ENV_DIR=".mamba-env"

# Colors for output (disabled if not a terminal)
if [[ -t 1 ]]; then
	RED='\\033[0;31m'
	GREEN='\\033[0;32m'
	YELLOW='\\033[0;33m'
	NC='\\033[0m' # No Color
else
	RED=''
	GREEN=''
	YELLOW=''
	NC=''
fi

function log_info() {{
	echo -e "${{GREEN}}[mamba-ensure]${{NC}} $*"
}}

function log_warn() {{
	echo -e "${{YELLOW}}[mamba-ensure]${{NC}} $*" >&2
}}

function log_error() {{
	echo -e "${{RED}}[mamba-ensure]${{NC}} $*" >&2
}}

# Find mamba or micromamba
function find_mamba() {{
	if command -v micromamba >/dev/null 2>&1; then
		echo "micromamba"
		return 0
	fi
	if command -v mamba >/dev/null 2>&1; then
		echo "mamba"
		return 0
	fi
	if [[ -x "$HOME/.local/bin/micromamba" ]]; then
		echo "$HOME/.local/bin/micromamba"
		return 0
	fi
	return 1
}}

# Install micromamba
function install_micromamba() {{
	log_info "Installing micromamba..."

	local install_dir="$HOME/.local/bin"
	mkdir -p "$install_dir"

	# Download and install micromamba
	if command -v curl >/dev/null 2>&1; then
		curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xvj -C "$install_dir" --strip-components=1 bin/micromamba
	elif command -v wget >/dev/null 2>&1; then
		wget -qO- https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xvj -C "$install_dir" --strip-components=1 bin/micromamba
	else
		log_error "Neither curl nor wget found. Please install micromamba manually:"
		log_error "  https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html"
		return 1
	fi

	# Add to PATH for this session
	export PATH="$install_dir:$PATH"

	if ! command -v micromamba >/dev/null 2>&1; then
		log_error "micromamba installation failed"
		return 1
	fi

	# Initialize micromamba
	micromamba shell init -s bash -p "$HOME/.local/share/mamba" 2>/dev/null || true

	log_info "micromamba installed successfully"
}}

# Check if environment is already set up
function is_environment_ready() {{
	local project_dir
	project_dir="$(cd "$(dirname "${{BASH_SOURCE[0]}}")/.." && pwd)"

	# Check for environment.yml or environment.yaml
	if [[ ! -f "$project_dir/environment.yml" ]] && [[ ! -f "$project_dir/environment.yaml" ]]; then
		return 1
	fi

	# Check if environment directory exists
	if [[ ! -d "$project_dir/$ENV_DIR" ]]; then
		return 1
	fi

	# Check if the readiness binary is available in the environment
	if [[ -x "$project_dir/$ENV_DIR/bin/{readiness_check}" ]]; then
		return 0
	fi

	return 1
}}

# Ensure project environment is set up
function ensure_project_env() {{
	local project_dir
	project_dir="$(cd "$(dirname "${{BASH_SOURCE[0]}}")/.." && pwd)"

	cd "$project_dir"

	# Find the environment file
	local env_file=""
	if [[ -f "environment.yml" ]]; then
		env_file="environment.yml"
	elif [[ -f "environment.yaml" ]]; then
		env_file="environment.yaml"
	else
		log_warn "No environment.yml found in project root, skipping environment setup"
		return 0
	fi

	local mamba_cmd
	mamba_cmd=$(find_mamba)

	# Create or update the environment
	if [[ -d "$ENV_DIR" ]]; then
		log_info "Updating mamba environment..."
		if ! $mamba_cmd update -p "$ENV_DIR" -f "$env_file" -y; then
			log_error "Failed to update mamba environment"
			return 1
		fi
	else
		log_info "Creating mamba environment..."
		if ! $mamba_cmd create -p "$ENV_DIR" -f "$env_file" -y; then
			log_error "Failed to create mamba environment"
			return 1
		fi
	fi

	log_info "mamba environment set up successfully"

	# Generate activation script
	generate_activation_script "$project_dir"
}}

# Generate activation script
function generate_activation_script() {{
	local project_dir="$1"
	local activate_script="$project_dir/.mamba-activate.sh"

	cat > "$activate_script" << 'EOF'
# Auto-generated mamba activation script
# Source this file to activate the mamba environment

_PROJECT_DIR="$(cd "$(dirname "${{BASH_SOURCE[0]}}")" && pwd)"
_ENV_DIR="$_PROJECT_DIR/.mamba-env"

# Find micromamba or mamba
if command -v micromamba >/dev/null 2>&1; then
    _MAMBA_CMD="micromamba"
elif command -v mamba >/dev/null 2>&1; then
    _MAMBA_CMD="mamba"
elif [[ -x "$HOME/.local/bin/micromamba" ]]; then
    _MAMBA_CMD="$HOME/.local/bin/micromamba"
else
    echo "Warning: mamba/micromamba not found" >&2
    unset _PROJECT_DIR _ENV_DIR _MAMBA_CMD
    return 1 2>/dev/null || exit 1
fi

# Activate the environment if it exists
if [[ -d "$_ENV_DIR" ]]; then
    eval "$($_MAMBA_CMD shell activate -p "$_ENV_DIR" 2>/dev/null)" || true
fi

unset _PROJECT_DIR _ENV_DIR _MAMBA_CMD
EOF

	chmod +x "$activate_script"
	log_info "Generated activation script: $activate_script"
}}

# Main entry point
function main() {{
	# Fast path: if environment is already set up, skip
	if is_environment_ready; then
		log_info "mamba environment already configured"
		return 0
	fi

	# Find or install mamba
	local mamba_cmd
	if mamba_cmd=$(find_mamba); then
		log_info "Found mamba: $mamba_cmd"
	else
		log_info "mamba/micromamba not found, installing micromamba..."
		install_micromamba
	fi

	# Ensure project environment
	ensure_project_env
}}

main "$@"
"""


class MambaManager(EnvManager):
    """mamba/micromamba environment manager.

    mamba is a fast, cross-platform package manager that is compatible with conda.
    micromamba is a minimal, standalone version of mamba.
    """

    name = "mamba"

    def __init__(self, readiness_check: str = "python3"):
        """Initialize the Mamba manager.

        Args:
            readiness_check: Binary to check in the environment to determine if
                environment is ready. Defaults to "python3".
        """
        self._readiness_check = readiness_check

    def is_available(self) -> bool:
        """Check if mamba or micromamba is installed on the system."""
        if shutil.which("micromamba"):
            return True
        if shutil.which("mamba"):
            return True
        # Check user-local installation
        micromamba_local = Path.home() / ".local" / "bin" / "micromamba"
        return micromamba_local.exists()

    def is_environment_ready(self, project_dir: Path) -> bool:
        """Check if the mamba environment is fully set up."""
        # Check for environment file
        env_yml = project_dir / "environment.yml"
        env_yaml = project_dir / "environment.yaml"

        if not env_yml.exists() and not env_yaml.exists():
            return False

        # Check if environment directory exists
        env_dir = project_dir / ".mamba-env"
        if not env_dir.exists():
            return False

        # Check if the readiness indicator binary exists and is executable
        check_bin = env_dir / "bin" / self._readiness_check
        return check_bin.exists() and bool(check_bin.stat().st_mode & 0o111)

    def get_config_files(self) -> list[str]:
        """Return list of mamba config files."""
        return ["environment.yml", "environment.yaml"]

    def get_activation_script_content(self) -> str:
        """Return the content for the mamba activation script."""
        return _ACTIVATION_SCRIPT

    def get_ensure_script_content(self, **kwargs: str) -> str:
        """Return the content for the mamba ensure script.

        Args:
            **kwargs: Template variables. Supports:
                - readiness_check: Binary to check (default: "python3")
        """
        readiness_check = kwargs.get("readiness_check", self._readiness_check)
        return _get_ensure_script(readiness_check)

    def generate_activation_script(self, project_dir: Path) -> Path:
        """Generate the activation script in the project directory."""
        script_path = project_dir / ".mamba-activate.sh"
        script_path.write_text(self.get_activation_script_content())
        script_path.chmod(0o755)
        return script_path

    def generate_ensure_script(self, project_dir: Path, **kwargs: str) -> Path:
        """Generate the ensure script in the project's scripts directory."""
        scripts_dir = project_dir / "scripts"
        scripts_dir.mkdir(exist_ok=True)
        script_path = scripts_dir / "mamba-ensure.sh"
        script_path.write_text(self.get_ensure_script_content(**kwargs))
        script_path.chmod(0o755)
        return script_path

    def setup_environment(self, project_dir: Path) -> tuple[bool, str]:
        """Set up the mamba environment for the project."""
        ensure_script = project_dir / "scripts" / "mamba-ensure.sh"
        if not ensure_script.exists():
            return False, "mamba-ensure.sh not found"

        code, output = run(["bash", str(ensure_script)])
        if code == 0:
            return True, "mamba environment set up successfully"
        return False, f"Failed to set up mamba environment: {output}"
