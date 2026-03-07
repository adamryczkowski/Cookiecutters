#!/usr/bin/env bash
# shellcheck disable=SC2034  # TOOL_OPTIONAL_WHEN reserved for future use
# pkg-ensure.sh -- Unified package manager dispatcher
#
# Reads packages.toml to discover tool requirements, resolves each tool to
# the best available backend based on .project-config preferences, delegates
# installation to backend scripts, and writes a unified prefix cache.
#
# Usage:
#   bash pkg-ensure.sh [--dry-run]
#
# Expects to run from the project root directory where packages.toml lives.
# Backend scripts must be in ./scripts/backends/ relative to pkg-ensure.sh.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# Colors (disabled if not a terminal on stderr)
if [[ -t 2 ]]; then
	GREEN='\033[0;32m'
	YELLOW='\033[0;33m'
	RED='\033[0;31m'
	CYAN='\033[0;36m'
	NC='\033[0m'
else
	GREEN='' YELLOW='' RED='' CYAN='' NC=''
fi

log_info() { echo -e "${GREEN}[pkg-ensure]${NC} $*" >&2; }
log_warn() { echo -e "${YELLOW}[pkg-ensure]${NC} $*" >&2; }
log_error() { echo -e "${RED}[pkg-ensure]${NC} $*" >&2; }
log_step() { echo -e "${CYAN}[pkg-ensure]${NC} $*" >&2; }

# ---------------------------------------------------------------------------
# Globals populated by parse_packages_toml
# ---------------------------------------------------------------------------

# Indexed by tool name. We use parallel arrays since bash 3 lacks nested
# associative arrays.
declare -a TOOL_NAMES=()
declare -A TOOL_VERSION=()
declare -A TOOL_BACKENDS=()
declare -A TOOL_BREW_FORMULA=()
declare -A TOOL_SPACK_SPEC=()
declare -A TOOL_MAMBA_PACKAGE=()
declare -A TOOL_MISE_PLUGIN=()
declare -A TOOL_VCPKG_PACKAGE=()
declare -A TOOL_VERSIONED=()
declare -A TOOL_VERSION_FORMAT=()
declare -A TOOL_OPTIONAL=()
declare -A TOOL_OPTIONAL_WHEN=()

# Preference order from .project-config or default
PACKAGE_MANAGER_PREFERENCE="brew,spack,mamba,mise,vcpkg"

# Flags
DRY_RUN="false"

# ---------------------------------------------------------------------------
# TOML Parser (constrained format)
# ---------------------------------------------------------------------------

# Parse a packages.toml file into the global arrays.
# Handles [tools.NAME] sections with simple key = "value" lines.
parse_packages_toml() {
	local toml_file="$1"

	if [[ ! -f "$toml_file" ]]; then
		log_error "packages.toml not found: $toml_file"
		return 1
	fi

	local current_tool=""

	while IFS= read -r line || [[ -n "$line" ]]; do
		# Strip leading/trailing whitespace
		line="${line#"${line%%[![:space:]]*}"}"
		line="${line%"${line##*[![:space:]]}"}"

		# Skip empty lines and comments
		[[ -z "$line" ]] && continue
		[[ "$line" == \#* ]] && continue

		# Section header: [tools.NAME] or [meta]
		if [[ "$line" =~ ^\[tools\.([a-zA-Z0-9_-]+)\]$ ]]; then
			current_tool="${BASH_REMATCH[1]}"
			TOOL_NAMES+=("$current_tool")
			# Set defaults
			TOOL_VERSIONED[$current_tool]="false"
			TOOL_VERSION_FORMAT[$current_tool]="major.minor"
			TOOL_OPTIONAL[$current_tool]="false"
			TOOL_OPTIONAL_WHEN[$current_tool]=""
			TOOL_BREW_FORMULA[$current_tool]=""
			TOOL_SPACK_SPEC[$current_tool]=""
			TOOL_MAMBA_PACKAGE[$current_tool]=""
			TOOL_MISE_PLUGIN[$current_tool]=""
			TOOL_VCPKG_PACKAGE[$current_tool]=""
			continue
		fi

		# [meta] section -- skip
		if [[ "$line" =~ ^\[meta\]$ ]]; then
			current_tool=""
			continue
		fi

		# Any other section header -- skip
		if [[ "$line" =~ ^\[.*\]$ ]]; then
			current_tool=""
			continue
		fi

		# Key-value pairs (only process inside a [tools.NAME] section)
		[[ -z "$current_tool" ]] && continue

		if [[ "$line" =~ ^([a-zA-Z_]+)[[:space:]]*=[[:space:]]*\"([^\"]*)\"$ ]]; then
			local key="${BASH_REMATCH[1]}"
			local value="${BASH_REMATCH[2]}"

			case "$key" in
			version) TOOL_VERSION[$current_tool]="$value" ;;
			brew_formula) TOOL_BREW_FORMULA[$current_tool]="$value" ;;
			spack_spec) TOOL_SPACK_SPEC[$current_tool]="$value" ;;
			mamba_package) TOOL_MAMBA_PACKAGE[$current_tool]="$value" ;;
			mise_plugin) TOOL_MISE_PLUGIN[$current_tool]="$value" ;;
			vcpkg_package) TOOL_VCPKG_PACKAGE[$current_tool]="$value" ;;
			optional_when) TOOL_OPTIONAL_WHEN[$current_tool]="$value" ;;
			version_format) TOOL_VERSION_FORMAT[$current_tool]="$value" ;;
			esac
		fi

		# Handle backends = ["brew", "spack"] -- array syntax
		if [[ "$line" =~ ^backends[[:space:]]*=[[:space:]]*\[(.+)\]$ ]]; then
			local raw="${BASH_REMATCH[1]}"
			# Strip quotes and spaces: "brew", "spack" -> brew,spack
			raw="${raw//\"/}"
			raw="${raw// /}"
			TOOL_BACKENDS[$current_tool]="$raw"
		fi

		# Handle boolean fields: versioned = true
		if [[ "$line" =~ ^(versioned|optional)[[:space:]]*=[[:space:]]*(true|false)$ ]]; then
			local key="${BASH_REMATCH[1]}"
			local value="${BASH_REMATCH[2]}"
			case "$key" in
			versioned) TOOL_VERSIONED[$current_tool]="$value" ;;
			optional) TOOL_OPTIONAL[$current_tool]="$value" ;;
			esac
		fi

	done <"$toml_file"
}

# Validate that all required fields are present.
validate_packages_toml() {
	local errors=0
	for tool in "${TOOL_NAMES[@]}"; do
		if [[ -z "${TOOL_VERSION[$tool]:-}" ]]; then
			log_error "Tool '$tool' is missing required field: version"
			((errors++))
		fi
		if [[ -z "${TOOL_BACKENDS[$tool]:-}" ]]; then
			log_error "Tool '$tool' is missing required field: backends"
			((errors++))
		fi
	done
	return $errors
}

# ---------------------------------------------------------------------------
# Backend resolution
# ---------------------------------------------------------------------------

# Check if a backend is available on this system.
backend_is_available() {
	local backend="$1"
	case "$backend" in
	brew) command -v brew >/dev/null 2>&1 ;;
	spack)
		command -v spack >/dev/null 2>&1 ||
			[[ -x "${HOME}/.local/share/spack/bin/spack" ]]
		;;
	mise) command -v mise >/dev/null 2>&1 ;;
	mamba) command -v micromamba >/dev/null 2>&1 || command -v mamba >/dev/null 2>&1 || command -v conda >/dev/null 2>&1 ;;
	vcpkg)
		command -v vcpkg >/dev/null 2>&1 ||
			{ [[ -n "${VCPKG_ROOT:-}" ]] && [[ -x "$VCPKG_ROOT/vcpkg" ]]; }
		;;
	*)
		log_warn "Unknown backend: $backend"
		return 1
		;;
	esac
}

# Resolve the best backend for a tool.
# Intersects the tool's backends list with the user's preference order,
# filtered by what is actually available.
resolve_backend() {
	local tool="$1"
	local tool_backends="${TOOL_BACKENDS[$tool]}"

	# Split preference order
	IFS=',' read -ra prefs <<<"$PACKAGE_MANAGER_PREFERENCE"

	for pref in "${prefs[@]}"; do
		pref="${pref// /}" # trim whitespace
		# Check if this preference is in the tool's backends list
		if [[ ",$tool_backends," == *",$pref,"* ]]; then
			# Check if this backend is available
			if backend_is_available "$pref"; then
				echo "$pref"
				return 0
			fi
		fi
	done

	# No available backend found
	return 1
}

# ---------------------------------------------------------------------------
# Installation dispatch
# ---------------------------------------------------------------------------

# Get the backend-specific identifier for a tool.
get_backend_identifier() {
	local tool="$1"
	local backend="$2"

	case "$backend" in
	brew) echo "${TOOL_BREW_FORMULA[$tool]:-$tool}" ;;
	spack) echo "${TOOL_SPACK_SPEC[$tool]:-$tool}" ;;
	mise) echo "${TOOL_MISE_PLUGIN[$tool]:-$tool}" ;;
	mamba) echo "${TOOL_MAMBA_PACKAGE[$tool]:-$tool}" ;;
	vcpkg) echo "${TOOL_VCPKG_PACKAGE[$tool]:-$tool}" ;;
	esac
}

# Install a single tool via its resolved backend.
# Returns the prefix path.
install_tool() {
	local tool="$1"
	local backend="$2"
	local version="${TOOL_VERSION[$tool]}"
	local identifier
	identifier=$(get_backend_identifier "$tool" "$backend")

	local backend_script="$SCRIPT_DIR/backends/${backend}-backend.sh"
	if [[ ! -f "$backend_script" ]]; then
		log_error "Backend script not found: $backend_script"
		return 1
	fi

	local result_file
	result_file=$(mktemp)

	local extra_flags=()
	if [[ "$DRY_RUN" == "true" ]]; then
		extra_flags+=("--dry-run")
	fi
	if [[ "${TOOL_VERSIONED[$tool]}" == "true" ]]; then
		extra_flags+=("--versioned")
	fi
	if [[ -n "${TOOL_VERSION_FORMAT[$tool]:-}" ]]; then
		extra_flags+=("--version-format=${TOOL_VERSION_FORMAT[$tool]}")
	fi

	log_step "Installing $tool via $backend (${identifier}@${version})..."

	if bash "$backend_script" install "$identifier" "$version" "$result_file" "${extra_flags[@]}"; then
		local prefix
		prefix=$(cat "$result_file")
		rm -f "$result_file"
		echo "$prefix"
		return 0
	else
		rm -f "$result_file"
		log_warn "Backend $backend failed for $tool"
		return 1
	fi
}

# ---------------------------------------------------------------------------
# Prefix cache
# ---------------------------------------------------------------------------

generate_prefix_cache() {
	local cache_file="$PROJECT_DIR/.pkg-prefixes.sh"

	{
		echo "# Auto-generated by pkg-ensure.sh -- do not edit"
		echo "# Regenerated when packages.toml or .project-config changes"
		echo "# Source this file for instant PATH/prefix setup"
		echo ""
		for tool in "${TOOL_NAMES[@]}"; do
			local var_name
			var_name="PKG_PREFIX_$(echo "$tool" | tr '[:lower:]-' '[:upper:]_')"
			local backend_var
			backend_var="PKG_BACKEND_$(echo "$tool" | tr '[:lower:]-' '[:upper:]_')"

			if [[ -n "${RESOLVED_PREFIXES[$tool]:-}" ]]; then
				echo "${var_name}=\"${RESOLVED_PREFIXES[$tool]}\""
				echo "${backend_var}=\"${RESOLVED_BACKENDS[$tool]}\""
			fi
		done
	} >"$cache_file"

	log_info "Wrote prefix cache: $cache_file"
}

# Check if the prefix cache is up-to-date.
cache_is_fresh() {
	local cache_file="$PROJECT_DIR/.pkg-prefixes.sh"
	local toml_file="$PROJECT_DIR/packages.toml"
	local config_file="$PROJECT_DIR/.project-config"

	# Cache must exist
	[[ -f "$cache_file" ]] || return 1

	# packages.toml must not be newer
	if [[ "$toml_file" -nt "$cache_file" ]]; then
		return 1
	fi

	# .project-config must not be newer (if it exists)
	if [[ -f "$config_file" ]] && [[ "$config_file" -nt "$cache_file" ]]; then
		return 1
	fi

	return 0
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

main() {
	# Parse flags
	while [[ $# -gt 0 ]]; do
		case "$1" in
		--dry-run) DRY_RUN="true" ;;
		*) log_warn "Unknown flag: $1" ;;
		esac
		shift
	done

	cd "$PROJECT_DIR"

	local toml_file="$PROJECT_DIR/packages.toml"

	# Fast path: if cache is fresh, skip everything
	if [[ "$DRY_RUN" != "true" ]] && cache_is_fresh; then
		log_info "Prefix cache is up-to-date, skipping installation"
		return 0
	fi

	# Parse packages.toml
	log_step "Parsing packages.toml..."
	parse_packages_toml "$toml_file" || return 1
	validate_packages_toml || return 1

	# Load preferences from .project-config if available
	if [[ -f "$PROJECT_DIR/.project-config" ]]; then
		# shellcheck disable=SC1091
		source "$PROJECT_DIR/.project-config"
		# Support the new PACKAGE_MANAGER_PREFERENCE field
		if [[ -n "${PACKAGE_MANAGER_PREFERENCE:-}" ]]; then
			log_info "Using package manager preference: $PACKAGE_MANAGER_PREFERENCE"
		else
			# Derive preference from legacy USE_* flags
			local derived_prefs=""
			if [[ "${USE_BREW:-}" == "true" ]]; then
				derived_prefs="brew"
			fi
			if [[ "${USE_SPACK:-}" == "true" ]]; then
				derived_prefs="${derived_prefs:+${derived_prefs},}spack"
			fi
			if [[ "${USE_MAMBA:-}" == "true" ]]; then
				derived_prefs="${derived_prefs:+${derived_prefs},}mamba"
			fi
			if [[ "${USE_MISE:-}" == "true" ]]; then
				derived_prefs="${derived_prefs:+${derived_prefs},}mise"
			fi
			if [[ "${USE_VCPKG:-}" == "true" ]]; then
				derived_prefs="${derived_prefs:+${derived_prefs},}vcpkg"
			fi
			if [[ -n "$derived_prefs" ]]; then
				PACKAGE_MANAGER_PREFERENCE="$derived_prefs"
				log_info "Derived preference from USE_* flags: $PACKAGE_MANAGER_PREFERENCE"
			fi
		fi
	fi

	# Resolve and install each tool
	declare -A RESOLVED_PREFIXES=()
	declare -A RESOLVED_BACKENDS=()
	local failed_tools=()

	for tool in "${TOOL_NAMES[@]}"; do
		# Skip optional tools (simple skip for now; full conditional logic is Phase B)
		if [[ "${TOOL_OPTIONAL[$tool]}" == "true" ]]; then
			log_info "Skipping optional tool: $tool"
			continue
		fi

		local backend
		backend=$(resolve_backend "$tool") || {
			log_warn "No available backend for $tool (tried: ${TOOL_BACKENDS[$tool]})"
			failed_tools+=("$tool")
			continue
		}

		local prefix
		prefix=$(install_tool "$tool" "$backend") || {
			# Try remaining backends as fallback
			local tool_backends="${TOOL_BACKENDS[$tool]}"
			local found_fallback="false"
			IFS=',' read -ra all_backends <<<"$tool_backends"
			for fb in "${all_backends[@]}"; do
				fb="${fb// /}"
				[[ "$fb" == "$backend" ]] && continue
				if backend_is_available "$fb"; then
					log_info "Trying fallback backend $fb for $tool..."
					prefix=$(install_tool "$tool" "$fb") && {
						backend="$fb"
						found_fallback="true"
						break
					}
				fi
			done
			if [[ "$found_fallback" != "true" ]]; then
				failed_tools+=("$tool")
				continue
			fi
		}

		RESOLVED_PREFIXES[$tool]="$prefix"
		RESOLVED_BACKENDS[$tool]="$backend"
		log_info "$tool -> $backend @ $prefix"
	done

	# Generate prefix cache
	generate_prefix_cache

	# Report results
	echo "" >&2
	log_info "=== Package Manager Summary ==="
	for tool in "${TOOL_NAMES[@]}"; do
		if [[ -n "${RESOLVED_PREFIXES[$tool]:-}" ]]; then
			log_info "  $tool: ${RESOLVED_BACKENDS[$tool]} -> ${RESOLVED_PREFIXES[$tool]}"
		fi
	done

	if [[ ${#failed_tools[@]} -gt 0 ]]; then
		log_warn "Failed to install: ${failed_tools[*]}"
		return 1
	fi

	log_info "All tools installed successfully"
}

main "$@"
