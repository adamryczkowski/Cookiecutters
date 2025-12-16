#!/usr/bin/env bash
# discover-build-tools.sh - Discover available CMake and Ninja installations
# Returns a list of tool installations with their paths and sources
#
# Usage:
#   ./discover-build-tools.sh <tool_type> <min_version> [mode]
#   tool_type: cmake or ninja
#   min_version: minimum version required (e.g., 3.28 for CMake, 1.11 for Ninja)
#   mode: interactive (default) or auto

set -euo pipefail

TOOL_TYPE="${1:-cmake}"
MIN_VERSION="${2:-3.28}"
MODE="${3:-interactive}"
SPACK_USER_DIR="${SPACK_USER_DIR:-$HOME/.local/share/spack}"

# Latest stable versions (as of December 2025)
LATEST_CMAKE_VERSION="4.2"
LATEST_NINJA_VERSION="1.13"

# Minimum versions for modern C++ builds
MIN_CMAKE_VERSION="3.28"
MIN_NINJA_VERSION="1.11"

# Validate tool type
if [[ "$TOOL_TYPE" != "cmake" ]] && [[ "$TOOL_TYPE" != "ninja" ]]; then
    echo "Error: tool_type must be 'cmake' or 'ninja'. Got: $TOOL_TYPE" >&2
    exit 1
fi

# Set minimum version based on tool type if not explicitly provided
if [[ "$TOOL_TYPE" == "cmake" ]]; then
    # Parse version for comparison (handle major.minor format)
    min_major=$(echo "$MIN_VERSION" | cut -d. -f1)
    min_minor=$(echo "$MIN_VERSION" | cut -d. -f2)
    req_major=$(echo "$MIN_CMAKE_VERSION" | cut -d. -f1)
    req_minor=$(echo "$MIN_CMAKE_VERSION" | cut -d. -f2)

    if [[ "$min_major" -lt "$req_major" ]] || { [[ "$min_major" -eq "$req_major" ]] && [[ "$min_minor" -lt "$req_minor" ]]; }; then
        echo "Warning: CMake version must be >= $MIN_CMAKE_VERSION for modern C++ builds. Using $MIN_CMAKE_VERSION." >&2
        MIN_VERSION="$MIN_CMAKE_VERSION"
    fi
fi

if [[ "$TOOL_TYPE" == "ninja" ]]; then
    min_major=$(echo "$MIN_VERSION" | cut -d. -f1)
    min_minor=$(echo "$MIN_VERSION" | cut -d. -f2)
    req_major=$(echo "$MIN_NINJA_VERSION" | cut -d. -f1)
    req_minor=$(echo "$MIN_NINJA_VERSION" | cut -d. -f2)

    if [[ "$min_major" -lt "$req_major" ]] || { [[ "$min_major" -eq "$req_major" ]] && [[ "$min_minor" -lt "$req_minor" ]]; }; then
        echo "Warning: Ninja version must be >= $MIN_NINJA_VERSION. Using $MIN_NINJA_VERSION." >&2
        MIN_VERSION="$MIN_NINJA_VERSION"
    fi
fi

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

declare -a TOOL_OPTIONS=()
declare -a TOOL_PATHS=()
declare -a TOOL_SOURCES=()

# Function to compare versions (returns 0 if v1 >= v2)
version_ge() {
    local v1="$1"
    local v2="$2"

    local v1_major v1_minor v2_major v2_minor
    v1_major=$(echo "$v1" | cut -d. -f1)
    v1_minor=$(echo "$v1" | cut -d. -f2)
    v2_major=$(echo "$v2" | cut -d. -f1)
    v2_minor=$(echo "$v2" | cut -d. -f2)

    # Handle missing minor version
    v1_minor=${v1_minor:-0}
    v2_minor=${v2_minor:-0}

    if [[ "$v1_major" -gt "$v2_major" ]]; then
        return 0
    elif [[ "$v1_major" -eq "$v2_major" ]] && [[ "$v1_minor" -ge "$v2_minor" ]]; then
        return 0
    fi
    return 1
}

# Function to extract version from tool output
get_tool_version() {
    local tool_path="$1"
    local tool_type="$2"

    if [[ ! -x "$tool_path" ]]; then
        return 1
    fi

    local version_output
    version_output=$("$tool_path" --version 2>&1 | head -1) || return 1

    local version
    if [[ "$tool_type" == "cmake" ]]; then
        # CMake: "cmake version 3.28.1" -> "3.28.1"
        version=$(echo "$version_output" | grep -oP 'version \K[\d.]+' | head -1)
        if [[ -z "$version" ]]; then
            # Alternative: "cmake version 4.2.0"
            version=$(echo "$version_output" | grep -oP '[\d]+\.[\d]+\.[\d]+' | head -1)
        fi
    else
        # Ninja: "1.11.1" or "1.13.1.git.kitware.jobserver-1"
        version=$(echo "$version_output" | grep -oP '^[\d]+\.[\d]+' | head -1)
        if [[ -z "$version" ]]; then
            version=$(echo "$version_output" | grep -oP '[\d]+\.[\d]+' | head -1)
        fi
    fi

    if [[ -z "$version" ]]; then
        return 1
    fi

    echo "$version"
}

# Function to check if tool meets minimum version
check_tool_version() {
    local tool_path="$1"
    local tool_type="$2"
    local required_min="$3"

    local version
    version=$(get_tool_version "$tool_path" "$tool_type") || return 1

    if version_ge "$version" "$required_min"; then
        return 0
    fi
    return 1
}

# 1. Check system tools in PATH
discover_system_tool() {
    local tool_type="$1"
    local min_ver="$2"

    local tool_cmd="$tool_type"

    if command -v "$tool_cmd" >/dev/null 2>&1; then
        local tool_path
        tool_path=$(command -v "$tool_cmd")
        if check_tool_version "$tool_path" "$tool_type" "$min_ver"; then
            local full_version
            full_version=$(get_tool_version "$tool_path" "$tool_type")
            local display_name
            if [[ "$tool_type" == "cmake" ]]; then
                display_name="System CMake $full_version"
            else
                display_name="System Ninja $full_version"
            fi
            TOOL_OPTIONS+=("$display_name")
            TOOL_PATHS+=("$tool_path")
            TOOL_SOURCES+=("system")
            return 0
        fi
    fi
    return 1
}

# 2. Check Spack installations
discover_spack_tool() {
    local tool_type="$1"
    local min_ver="$2"
    local spack_setup="$SPACK_USER_DIR/share/spack/setup-env.sh"

    if [[ ! -f "$spack_setup" ]]; then
        return 1
    fi

    # Source Spack to get access to spack command
    # shellcheck disable=SC1090
    source "$spack_setup" 2>/dev/null || return 1

    # Find all installed tool versions
    local tool_specs
    tool_specs=$(spack find --format "{name}@{version} {prefix}" "$tool_type" 2>/dev/null || true)

    if [[ -z "$tool_specs" ]]; then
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

        # Extract version from spec (e.g., "cmake@3.28.1" -> "3.28")
        local version_str
        version_str=$(echo "$spec" | grep -oP '@\K[\d.]+' | head -1)

        if [[ -z "$version_str" ]]; then
            continue
        fi

        # Check if version meets minimum
        if ! version_ge "$version_str" "$min_ver"; then
            continue
        fi

        local tool_bin="$prefix/bin/$tool_type"

        if [[ -x "$tool_bin" ]]; then
            local full_version
            full_version=$(get_tool_version "$tool_bin" "$tool_type")
            local display_name
            if [[ "$tool_type" == "cmake" ]]; then
                display_name="Spack CMake $full_version ($prefix)"
            else
                display_name="Spack Ninja $full_version ($prefix)"
            fi
            TOOL_OPTIONS+=("$display_name")
            TOOL_PATHS+=("$tool_bin")
            TOOL_SOURCES+=("spack")
            found=1
        fi
    done <<< "$tool_specs"

    [[ $found -eq 1 ]] && return 0 || return 1
}

# 3. Offer Spack installation option
offer_spack_install() {
    local tool_type="$1"
    local target_version

    if [[ "$tool_type" == "cmake" ]]; then
        target_version="$LATEST_CMAKE_VERSION"
    else
        target_version="$LATEST_NINJA_VERSION"
    fi

    local display_name
    if [[ "$tool_type" == "cmake" ]]; then
        display_name="Install CMake $target_version via Spack (recommended)"
    else
        display_name="Install Ninja $target_version via Spack (recommended)"
    fi

    TOOL_OPTIONS+=("$display_name")
    TOOL_PATHS+=("spack-install")
    TOOL_SOURCES+=("spack-install")

    return 0
}

# Main discovery
main() {
    local tool_type_display
    if [[ "$TOOL_TYPE" == "cmake" ]]; then
        tool_type_display="CMake"
    else
        tool_type_display="Ninja"
    fi

    echo -e "${CYAN}Discovering $tool_type_display $MIN_VERSION+ installations...${NC}" >&2

    # Discover all sources
    discover_system_tool "$TOOL_TYPE" "$MIN_VERSION" || true
    discover_spack_tool "$TOOL_TYPE" "$MIN_VERSION" || true
    offer_spack_install "$TOOL_TYPE" || true

    # Add custom option for interactive mode
    if [[ "$MODE" == "interactive" ]]; then
        TOOL_OPTIONS+=("Specify custom $tool_type_display path")
        TOOL_PATHS+=("custom")
        TOOL_SOURCES+=("custom")
    fi

    # Output results
    if [[ ${#TOOL_OPTIONS[@]} -eq 0 ]]; then
        echo -e "${YELLOW}No $tool_type_display $MIN_VERSION+ installations found.${NC}" >&2
        echo "spack-install:spack-install"  # Default to Spack installation
        return 0
    fi

    if [[ "$MODE" == "auto" ]]; then
        # For auto mode (tests), prefer system, then Spack, then spack-install
        for i in "${!TOOL_SOURCES[@]}"; do
            if [[ "${TOOL_SOURCES[$i]}" == "system" ]]; then
                echo "${TOOL_PATHS[$i]}:system"
                return 0
            fi
        done
        for i in "${!TOOL_SOURCES[@]}"; do
            if [[ "${TOOL_SOURCES[$i]}" == "spack" ]]; then
                echo "${TOOL_PATHS[$i]}:spack"
                return 0
            fi
        done
        # Fall back to spack-install if no suitable tool found
        echo "spack-install:spack-install"
        return 0
    fi

    # Interactive mode - show menu
    echo "" >&2
    echo -e "${GREEN}Available $tool_type_display $MIN_VERSION+ options:${NC}" >&2
    echo "" >&2

    for i in "${!TOOL_OPTIONS[@]}"; do
        local num=$((i + 1))
        echo -e "  ${CYAN}[$num]${NC} ${TOOL_OPTIONS[$i]}" >&2
    done

    echo "" >&2
    read -r -p "Select option [1-${#TOOL_OPTIONS[@]}]: " choice

    if [[ -z "$choice" ]]; then
        choice=1
    fi

    local idx=$((choice - 1))

    if [[ $idx -lt 0 ]] || [[ $idx -ge ${#TOOL_OPTIONS[@]} ]]; then
        echo -e "${YELLOW}Invalid choice, defaulting to option 1${NC}" >&2
        idx=0
    fi

    local selected_path="${TOOL_PATHS[$idx]}"
    local selected_source="${TOOL_SOURCES[$idx]}"

    if [[ "$selected_source" == "custom" ]]; then
        read -r -p "Enter path to $TOOL_TYPE $MIN_VERSION+ executable: " custom_path
        if [[ -x "$custom_path" ]] && check_tool_version "$custom_path" "$TOOL_TYPE" "$MIN_VERSION"; then
            echo "$custom_path:custom"
        else
            echo -e "${YELLOW}Invalid tool path or version mismatch. Falling back to Spack install.${NC}" >&2
            echo "spack-install:spack-install"
        fi
    else
        echo "$selected_path:$selected_source"
    fi
}

main "$@"
