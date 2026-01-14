"""mise environment manager implementation."""

from __future__ import annotations

import shutil
from pathlib import Path
from string import Template

from cookiecutter_hooks.core import run
from cookiecutter_hooks.env_managers.base import EnvManager

# mise activation script template
_ACTIVATION_SCRIPT = """\
# Auto-generated mise activation script
# Source this file to activate the mise environment

# Activate mise if available
if command -v mise >/dev/null 2>&1; then
    eval "$(mise activate bash 2>/dev/null)" || true
fi
"""

# mise ensure script template
_ENSURE_SCRIPT_TEMPLATE = """\
#!/usr/bin/env bash
# mise-ensure.sh - Ensure mise is installed and the project environment is ready
# This script is called by the justfile to bootstrap mise if needed.

set -euo pipefail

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

function log_info() {
	echo -e "$${GREEN}[mise-ensure]$${NC} $$*"
}

function log_warn() {
	echo -e "$${YELLOW}[mise-ensure]$${NC} $$*" >&2
}

function log_error() {
	echo -e "$${RED}[mise-ensure]$${NC} $$*" >&2
}

# Check if mise is installed
function find_mise() {
	if command -v mise >/dev/null 2>&1; then
		return 0
	fi
	return 1
}

# Install mise
function install_mise() {
	log_info "Installing mise..."

	if command -v curl >/dev/null 2>&1; then
		curl https://mise.run | sh
	elif command -v wget >/dev/null 2>&1; then
		wget -qO- https://mise.run | sh
	else
		log_error "Neither curl nor wget found. Please install mise manually:"
		log_error "  https://mise.jdx.dev/getting-started.html"
		return 1
	fi

	# Add mise to PATH for this session
	export PATH="$$HOME/.local/bin:$$PATH"

	if ! command -v mise >/dev/null 2>&1; then
		log_error "mise installation failed"
		return 1
	fi

	log_info "mise installed successfully"
}

# Check if environment is already set up
function is_environment_ready() {
	local project_dir
	project_dir="$$(cd "$$(dirname "$${BASH_SOURCE[0]}")/.." && pwd)"

	# Check for mise config file
	if [[ ! -f "$$project_dir/mise.toml" ]] && [[ ! -f "$$project_dir/.mise.toml" ]]; then
		return 1
	fi

	# Check if mise is available and tools are installed
	if command -v mise >/dev/null 2>&1; then
		cd "$$project_dir"
		# Check if all tools are installed (mise ls returns 0 if all tools are available)
		if mise ls --missing 2>/dev/null | grep -q .; then
			return 1
		fi
		return 0
	fi

	return 1
}

# Ensure project environment is set up
function ensure_project_env() {
	local project_dir
	project_dir="$$(cd "$$(dirname "$${BASH_SOURCE[0]}")/.." && pwd)"

	cd "$$project_dir"

	# Check for mise config file
	if [[ ! -f "mise.toml" ]] && [[ ! -f ".mise.toml" ]]; then
		log_warn "No mise.toml found in project root, skipping environment setup"
		return 0
	fi

	# Trust the mise config
	log_info "Trusting mise configuration..."
	mise trust 2>/dev/null || true

	# Install tools
	log_info "Installing tools via mise..."
	if ! mise install; then
		log_error "Failed to install tools via mise"
		return 1
	fi

	log_info "mise environment set up successfully"

	# Generate activation script
	generate_activation_script "$$project_dir"
}

# Generate activation script
function generate_activation_script() {
	local project_dir="$$1"
	local activate_script="$$project_dir/.mise-activate.sh"

	cat > "$$activate_script" << 'EOF'
# Auto-generated mise activation script
# Source this file to activate the mise environment

# Activate mise if available
if command -v mise >/dev/null 2>&1; then
    eval "$$(mise activate bash 2>/dev/null)" || true
fi
EOF

	chmod +x "$$activate_script"
	log_info "Generated activation script: $$activate_script"
}

# Main entry point
function main() {
	# Fast path: if environment is already set up, skip
	if is_environment_ready; then
		log_info "mise environment already configured"
		return 0
	fi

	# Find or install mise
	if find_mise; then
		log_info "Found mise: $$(command -v mise)"
	else
		log_info "mise not found, installing..."
		install_mise
	fi

	# Ensure project environment
	ensure_project_env
}

main "$$@"
"""


class MiseManager(EnvManager):
    """mise environment manager.

    mise (formerly rtx) is a polyglot tool version manager that supports
    many languages and tools. It's simpler and faster than Spack for
    managing tool versions.
    """

    name = "mise"

    def is_available(self) -> bool:
        """Check if mise is installed on the system."""
        return shutil.which("mise") is not None

    def is_environment_ready(self, project_dir: Path) -> bool:
        """Check if the mise environment is fully set up."""
        # Check for mise config file
        mise_toml = project_dir / "mise.toml"
        dot_mise_toml = project_dir / ".mise.toml"

        if not mise_toml.exists() and not dot_mise_toml.exists():
            return False

        # Check if mise is available
        if not self.is_available():
            return False

        # Check if all tools are installed
        code, output = run(["mise", "ls", "--missing"], env={"PWD": str(project_dir)})
        if code != 0:
            return False

        # If output is empty, all tools are installed
        return not output.strip()

    def get_config_files(self) -> list[str]:
        """Return list of mise config files."""
        return ["mise.toml", ".mise.toml"]

    def get_activation_script_content(self) -> str:
        """Return the content for the mise activation script."""
        return _ACTIVATION_SCRIPT

    def get_ensure_script_content(self, **kwargs: str) -> str:
        """Return the content for the mise ensure script."""
        template = Template(_ENSURE_SCRIPT_TEMPLATE)
        return template.substitute()

    def generate_activation_script(self, project_dir: Path) -> Path:
        """Generate the activation script in the project directory."""
        script_path = project_dir / ".mise-activate.sh"
        script_path.write_text(self.get_activation_script_content())
        script_path.chmod(0o755)
        return script_path

    def generate_ensure_script(self, project_dir: Path, **kwargs: str) -> Path:
        """Generate the ensure script in the project's scripts directory."""
        scripts_dir = project_dir / "scripts"
        scripts_dir.mkdir(exist_ok=True)
        script_path = scripts_dir / "mise-ensure.sh"
        script_path.write_text(self.get_ensure_script_content(**kwargs))
        script_path.chmod(0o755)
        return script_path

    def setup_environment(self, project_dir: Path) -> tuple[bool, str]:
        """Set up the mise environment for the project."""
        ensure_script = project_dir / "scripts" / "mise-ensure.sh"
        if not ensure_script.exists():
            return False, "mise-ensure.sh not found"

        code, output = run(["bash", str(ensure_script)])
        if code == 0:
            return True, "mise environment set up successfully"
        return False, f"Failed to set up mise environment: {output}"
