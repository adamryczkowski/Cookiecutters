#!/usr/bin/env bash
# discover-python.sh - Discover available Python installations
# Returns a list of Python installations with their paths and sources

set -euo pipefail

PYTHON_VERSION="${1:-3.12}"
SPACK_USER_DIR="${SPACK_USER_DIR:-$HOME/.local/share/spack}"
MIN_PYTHON_MAJOR=3
MIN_PYTHON_MINOR=12

# Validate minimum Python version
validate_min_version() {
    local version="$1"
    local major="${version%%.*}"
    local minor="${version#*.}"
    minor="${minor%%.*}"

    if [[ "$major" -lt "$MIN_PYTHON_MAJOR" ]] || { [[ "$major" -eq "$MIN_PYTHON_MAJOR" ]] && [[ "$minor" -lt "$MIN_PYTHON_MINOR" ]]; }; then
        echo "Error: Python version must be >= ${MIN_PYTHON_MAJOR}.${MIN_PYTHON_MINOR}. Got: $version" >&2
        exit 1
    fi
}

# Validate the requested version
validate_min_version "$PYTHON_VERSION"

# Colors for output (disabled if not a terminal)
if [[ -t 1 ]]; then
    GREEN='\033[0;32m'
    YELLOW='\033[0;33m'
    CYAN='\033[0;36m'
    NC='\033[0m'
else
    GREEN=''
    YELLOW=''
    CYAN=''
    NC=''
fi

declare -a PYTHON_OPTIONS=()
declare -a PYTHON_PATHS=()
declare -a PYTHON_SOURCES=()

# Function to check if a Python matches the required version
check_python_version() {
    local python_path="$1"
    local required_version="$2"

    if [[ ! -x "$python_path" ]]; then
        return 1
    fi

    local version
    version=$("$python_path" --version 2>&1 | grep -oP '\d+\.\d+' | head -1) || return 1

    if [[ "$version" == "$required_version" ]]; then
        return 0
    fi
    return 1
}

# Function to get full Python version
get_python_full_version() {
    local python_path="$1"
    "$python_path" --version 2>&1 | grep -oP '\d+\.\d+\.\d+' | head -1 || echo "unknown"
}

# 1. Check system Python in PATH
discover_system_python() {
    local python_cmd
    for python_cmd in "python${PYTHON_VERSION}" "python3" "python"; do
        if command -v "$python_cmd" >/dev/null 2>&1; then
            local python_path
            python_path=$(command -v "$python_cmd")
            if check_python_version "$python_path" "$PYTHON_VERSION"; then
                local full_version
                full_version=$(get_python_full_version "$python_path")
                PYTHON_OPTIONS+=("System Python $full_version")
                PYTHON_PATHS+=("$python_path")
                PYTHON_SOURCES+=("system")
                return 0
            fi
        fi
    done
    return 1
}

# 2. Check Spack installations
discover_spack_python() {
    local spack_setup="$SPACK_USER_DIR/share/spack/setup-env.sh"

    if [[ ! -f "$spack_setup" ]]; then
        return 1
    fi

    # Source Spack to get access to spack command
    # shellcheck disable=SC1090
    source "$spack_setup" 2>/dev/null || return 1

    # Find all installed Python versions matching the required version
    local python_specs
    python_specs=$(spack find --format "{name}@{version} {prefix}" python@"${PYTHON_VERSION}" 2>/dev/null || true)

    if [[ -z "$python_specs" ]]; then
        return 1
    fi

    local found=0
    while IFS= read -r line; do
        if [[ -z "$line" ]]; then
            continue
        fi
        local spec prefix
        spec=$(echo "$line" | awk '{print $1}')
        prefix=$(echo "$line" | awk '{print $2}')

        if [[ -x "$prefix/bin/python3" ]]; then
            local full_version
            full_version=$(get_python_full_version "$prefix/bin/python3")
            PYTHON_OPTIONS+=("Spack Python $full_version ($prefix)")
            PYTHON_PATHS+=("$prefix/bin/python3")
            PYTHON_SOURCES+=("spack")
            found=1
        fi
    done <<< "$python_specs"

    [[ $found -eq 1 ]] && return 0 || return 1
}

# 3. Check for Spack environment Python (newest available)
discover_spack_newest() {
    local spack_setup="$SPACK_USER_DIR/share/spack/setup-env.sh"

    if [[ ! -f "$spack_setup" ]]; then
        # Spack not installed - offer to install
        PYTHON_OPTIONS+=("Install Python $PYTHON_VERSION via Spack (recommended)")
        PYTHON_PATHS+=("spack-install")
        PYTHON_SOURCES+=("spack-install")
        return 0
    fi

    # Spack is installed but Python might not be
    # shellcheck disable=SC1090
    source "$spack_setup" 2>/dev/null || return 1

    # Check if Python is available in Spack
    if ! spack find python@"${PYTHON_VERSION}" >/dev/null 2>&1; then
        PYTHON_OPTIONS+=("Install Python $PYTHON_VERSION via Spack (recommended)")
        PYTHON_PATHS+=("spack-install")
        PYTHON_SOURCES+=("spack-install")
    fi

    return 0
}

# Main discovery
main() {
    local mode="${2:-interactive}"  # interactive or auto

    echo -e "${CYAN}Discovering Python $PYTHON_VERSION installations...${NC}" >&2

    # Discover all sources
    discover_system_python || true
    discover_spack_python || true
    discover_spack_newest || true

    # Add custom option for interactive mode
    if [[ "$mode" == "interactive" ]]; then
        PYTHON_OPTIONS+=("Specify custom Python path")
        PYTHON_PATHS+=("custom")
        PYTHON_SOURCES+=("custom")
    fi

    # Output results
    if [[ ${#PYTHON_OPTIONS[@]} -eq 0 ]]; then
        echo -e "${YELLOW}No Python $PYTHON_VERSION installations found.${NC}" >&2
        echo "spack-install:spack-install"  # Default to Spack installation
        return 0
    fi

    if [[ "$mode" == "auto" ]]; then
        # For auto mode (tests), prefer Spack, then system
        for i in "${!PYTHON_SOURCES[@]}"; do
            if [[ "${PYTHON_SOURCES[$i]}" == "spack" ]]; then
                echo "${PYTHON_PATHS[$i]}:spack"
                return 0
            fi
        done
        # Fall back to spack-install if no Spack Python found
        echo "spack-install:spack-install"
        return 0
    fi

    # Interactive mode - show menu
    echo "" >&2
    echo -e "${GREEN}Available Python $PYTHON_VERSION options:${NC}" >&2
    echo "" >&2

    for i in "${!PYTHON_OPTIONS[@]}"; do
        local num=$((i + 1))
        echo -e "  ${CYAN}[$num]${NC} ${PYTHON_OPTIONS[$i]}" >&2
    done

    echo "" >&2
    read -r -p "Select option [1-${#PYTHON_OPTIONS[@]}]: " choice

    if [[ -z "$choice" ]]; then
        choice=1
    fi

    local idx=$((choice - 1))

    if [[ $idx -lt 0 ]] || [[ $idx -ge ${#PYTHON_OPTIONS[@]} ]]; then
        echo -e "${YELLOW}Invalid choice, defaulting to option 1${NC}" >&2
        idx=0
    fi

    local selected_path="${PYTHON_PATHS[$idx]}"
    local selected_source="${PYTHON_SOURCES[$idx]}"

    if [[ "$selected_source" == "custom" ]]; then
        read -r -p "Enter path to Python $PYTHON_VERSION executable: " custom_path
        if [[ -x "$custom_path" ]] && check_python_version "$custom_path" "$PYTHON_VERSION"; then
            echo "$custom_path:custom"
        else
            echo -e "${YELLOW}Invalid Python path or version mismatch. Falling back to Spack install.${NC}" >&2
            echo "spack-install:spack-install"
        fi
    else
        echo "$selected_path:$selected_source"
    fi
}

main "$@"
