#!/usr/bin/env bash
# Ensure shellcheck is available for pre-commit hooks.
# Uses the version-discovery Python tool to detect and select shellcheck.
#
# Usage: ./scripts/ensure-shellcheck.sh [--auto]
#
# --auto: Auto-select highest matching version without prompting
#         Also auto-detects non-interactive environment (no TTY, CI)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"

# Parse arguments
AUTO_MODE=false
while [[ $# -gt 0 ]]; do
	case $1 in
	--auto)
		AUTO_MODE=true
		shift
		;;
	*)
		shift
		;;
	esac
done

# TTY detection - auto mode if stdin/stdout not TTY
if [[ ! -t 0 ]] || [[ ! -t 1 ]]; then
	AUTO_MODE=true
fi

# CI environment detection
if [[ -n "${CI:-}" ]] || [[ -n "${GITHUB_ACTIONS:-}" ]] || [[ -n "${GITLAB_CI:-}" ]]; then
	AUTO_MODE=true
fi

if [[ "$AUTO_MODE" == "true" ]]; then
	echo "[ensure-shellcheck] Running in non-interactive mode"
fi

# Check if shellcheck is already available in PATH
if command -v shellcheck >/dev/null 2>&1; then
	version=$(shellcheck --version 2>/dev/null | grep -oE 'version: [0-9.]+' | cut -d' ' -f2 || echo "unknown")
	echo "shellcheck is already available: version $version"
	exit 0
fi

echo ""
echo "=== ShellCheck Setup ==="
echo ""
echo "ShellCheck is required for shell script linting in pre-commit hooks."
echo ""

# Ensure version-discovery is installed
if [ ! -d "$REPO_ROOT/version-discovery/.venv" ]; then
	echo "Installing version-discovery dependencies..."
	(cd "$REPO_ROOT/version-discovery" && poetry install --quiet)
fi

# Use the Python version selector to select shellcheck
echo "Searching for available shellcheck versions..."
echo ""

# Build the select command with optional --auto flag
SELECT_ARGS=("spack-version-discovery" "select" "shellcheck" "-c" ">=0.9")
if [[ "$AUTO_MODE" == "true" ]]; then
	SELECT_ARGS+=("--auto")
fi

# Run the select command - it will show available versions and prompt for selection
# (or auto-select in non-interactive mode)
# The output format is: path:source:version
result_file=$(mktemp)
trap 'rm -f "$result_file"' EXIT

# Capture exit code - don't fail immediately on error (graceful degradation)
set +e
(cd "$REPO_ROOT/version-discovery" && poetry run "${SELECT_ARGS[@]}") | tail -1 >"$result_file"
select_exit_code=$?
set -e

result=$(cat "$result_file")
rm -f "$result_file"

# Handle version discovery failure gracefully
if [[ $select_exit_code -ne 0 ]] && [[ -z "$result" ]]; then
	echo ""
	echo "⚠️  WARNING: No shellcheck versions found."
	echo "   Pre-commit hooks that use shellcheck will fail until it's installed."
	echo "   You can install shellcheck manually:"
	echo "     - Ubuntu/Debian: sudo apt install shellcheck"
	echo "     - macOS: brew install shellcheck"
	echo "     - mise: mise use -g shellcheck"
	echo ""
	# Graceful degradation: exit 0 to allow setup to continue
	exit 0
fi

if [[ -z "$result" ]] || [[ "$result" == *"Cancelled"* ]]; then
	echo ""
	echo "ShellCheck selection cancelled."
	echo "Note: Pre-commit hooks that use shellcheck will fail."
	exit 0
fi

# Parse the result (format: path:source:version)
shellcheck_path="${result%%:*}"
rest="${result#*:}"
shellcheck_source="${rest%%:*}"
shellcheck_version="${rest##*:}"

echo ""
echo "Selected ShellCheck: $shellcheck_version (source: $shellcheck_source)"

# Handle installation based on source
case "$shellcheck_source" in
mise)
	echo "ShellCheck $shellcheck_version is installed via mise."
	echo "Path: $shellcheck_path"
	echo ""
	echo "To use it, ensure mise is activated in your shell:"
	# shellcheck disable=SC2016 # Intentionally showing literal command
	echo '  eval "$(mise activate bash)"'
	;;
mise-install | mise_remote)
	echo ""
	echo "Installing ShellCheck $shellcheck_version via mise..."
	if mise use -g "shellcheck@$shellcheck_version"; then
		echo ""
		echo "ShellCheck installed successfully!"
		echo "You may need to restart your shell or run 'eval \$(mise activate bash)' to use it."
	else
		echo ""
		echo "⚠️  WARNING: Failed to install ShellCheck via mise."
		echo "   Pre-commit hooks that use shellcheck will fail until it's installed."
		echo "   You can try again later with: mise use -g shellcheck@$shellcheck_version"
		# Graceful degradation: continue without failing
	fi
	;;
spack_installed)
	echo "ShellCheck $shellcheck_version is installed via Spack."
	echo "Path: $shellcheck_path"
	# Create symlink in ~/.local/bin for pre-commit hooks to find it
	if [[ -n "$shellcheck_path" ]] && [[ -x "$shellcheck_path" ]]; then
		mkdir -p "${HOME}/.local/bin"
		if [[ ! -e "${HOME}/.local/bin/shellcheck" ]] || [[ -L "${HOME}/.local/bin/shellcheck" ]]; then
			ln -sf "$shellcheck_path" "${HOME}/.local/bin/shellcheck"
			echo "Created symlink: ~/.local/bin/shellcheck -> $shellcheck_path"
		fi
	fi
	;;
spack-install | spack_repository | spack_buildcache)
	echo ""
	echo "Installing ShellCheck $shellcheck_version via Spack..."
	echo "This may take a while as Spack may need to build from source."
	SPACK_DIR="${HOME}/.local/share/spack"
	if [ -x "$SPACK_DIR/bin/spack" ]; then
		# shellcheck source=/dev/null
		. "$SPACK_DIR/share/spack/setup-env.sh"
		if spack install "shellcheck@$shellcheck_version"; then
			echo ""
			echo "ShellCheck installed successfully!"
			# Find the installed shellcheck binary and create symlink
			installed_path=$(spack location -i shellcheck 2>/dev/null)/bin/shellcheck
			if [[ -x "$installed_path" ]]; then
				mkdir -p "${HOME}/.local/bin"
				ln -sf "$installed_path" "${HOME}/.local/bin/shellcheck"
				echo "Created symlink: ~/.local/bin/shellcheck -> $installed_path"
			else
				echo "Note: Run 'spack load shellcheck' to use it, or create a symlink manually."
			fi
		else
			echo ""
			echo "⚠️  WARNING: Failed to install ShellCheck via Spack."
			echo "   Pre-commit hooks that use shellcheck will fail until it's installed."
			echo "   You can try again later with: spack install shellcheck@$shellcheck_version"
			# Graceful degradation: exit 0 to allow setup to continue
		fi
	else
		echo ""
		echo "⚠️  WARNING: Spack is not installed at $SPACK_DIR"
		echo "   ShellCheck cannot be installed via Spack."
		echo "   Pre-commit hooks that use shellcheck will fail until it's installed."
		echo "   Run 'just setup' to install Spack, then try again."
		# Graceful degradation: exit 0 to allow setup to continue
	fi
	;;
system_path)
	echo "ShellCheck $shellcheck_version is available in system PATH."
	echo "Path: $shellcheck_path"
	;;
*)
	echo "ShellCheck $shellcheck_version selected from source: $shellcheck_source"
	[[ -n "$shellcheck_path" ]] && echo "Path: $shellcheck_path"
	;;
esac
