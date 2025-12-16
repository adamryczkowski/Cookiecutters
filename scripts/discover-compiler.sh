#!/usr/bin/env bash
# discover-compiler.sh - Discover available C++ compilers (GCC and Clang/LLVM)
# Returns a list of compiler installations with their paths and sources
#
# Usage:
#   ./discover-compiler.sh <compiler_type> <min_version> [mode]
#   compiler_type: gcc or llvm
#   min_version: minimum version required (e.g., 14 for GCC, 18 for LLVM)
#   mode: interactive (default) or auto

set -euo pipefail

COMPILER_TYPE="${1:-gcc}"
MIN_VERSION="${2:-14}"
MODE="${3:-interactive}"
SPACK_USER_DIR="${SPACK_USER_DIR:-$HOME/.local/share/spack}"

# Minimum versions for full C++23 support
MIN_GCC_VERSION=14
MIN_LLVM_VERSION=18

# Latest stable versions (as of December 2025)
LATEST_GCC_VERSION=15
LATEST_LLVM_VERSION=21

# Validate compiler type
if [[ "$COMPILER_TYPE" != "gcc" ]] && [[ "$COMPILER_TYPE" != "llvm" ]]; then
    echo "Error: compiler_type must be 'gcc' or 'llvm'. Got: $COMPILER_TYPE" >&2
    exit 1
fi

# Set minimum version based on compiler type if not explicitly provided
if [[ "$COMPILER_TYPE" == "gcc" ]] && [[ "$MIN_VERSION" -lt "$MIN_GCC_VERSION" ]]; then
    echo "Warning: GCC version must be >= $MIN_GCC_VERSION for full C++23 support. Using $MIN_GCC_VERSION." >&2
    MIN_VERSION="$MIN_GCC_VERSION"
fi

if [[ "$COMPILER_TYPE" == "llvm" ]] && [[ "$MIN_VERSION" -lt "$MIN_LLVM_VERSION" ]]; then
    echo "Warning: LLVM/Clang version must be >= $MIN_LLVM_VERSION for full C++23 support. Using $MIN_LLVM_VERSION." >&2
    MIN_VERSION="$MIN_LLVM_VERSION"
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

declare -a COMPILER_OPTIONS=()
declare -a COMPILER_PATHS=()
declare -a COMPILER_SOURCES=()

# Function to extract major version from compiler output
get_compiler_major_version() {
    local compiler_path="$1"
    local compiler_type="$2"

    if [[ ! -x "$compiler_path" ]]; then
        return 1
    fi

    local version_output
    version_output=$("$compiler_path" --version 2>&1 | head -1) || return 1

    local major_version
    if [[ "$compiler_type" == "gcc" ]]; then
        # GCC: "g++ (Ubuntu 14.2.0-4ubuntu2~24.04) 14.2.0" -> 14
        major_version=$(echo "$version_output" | grep -oP '\d+\.\d+\.\d+' | head -1 | cut -d. -f1)
    else
        # Clang: "Ubuntu clang version 18.1.3 (1ubuntu1)" -> 18
        major_version=$(echo "$version_output" | grep -oP 'version \K\d+' | head -1)
        if [[ -z "$major_version" ]]; then
            # Alternative format: "clang version 18.1.3"
            major_version=$(echo "$version_output" | grep -oP '\d+\.\d+' | head -1 | cut -d. -f1)
        fi
    fi

    if [[ -z "$major_version" ]]; then
        return 1
    fi

    echo "$major_version"
}

# Function to get full version string
get_compiler_full_version() {
    local compiler_path="$1"
    local compiler_type="$2"

    local version_output
    version_output=$("$compiler_path" --version 2>&1 | head -1) || echo "unknown"

    if [[ "$compiler_type" == "gcc" ]]; then
        echo "$version_output" | grep -oP '\d+\.\d+\.\d+' | head -1 || echo "unknown"
    else
        echo "$version_output" | grep -oP '\d+\.\d+\.\d+' | head -1 || echo "unknown"
    fi
}

# Function to check if compiler meets minimum version
check_compiler_version() {
    local compiler_path="$1"
    local compiler_type="$2"
    local required_min="$3"

    local major_version
    major_version=$(get_compiler_major_version "$compiler_path" "$compiler_type") || return 1

    if [[ "$major_version" -ge "$required_min" ]]; then
        return 0
    fi
    return 1
}

# 1. Check system compilers in PATH
discover_system_compiler() {
    local compiler_type="$1"
    local min_ver="$2"

    local -a compiler_cmds
    if [[ "$compiler_type" == "gcc" ]]; then
        # Try versioned commands first, then generic
        compiler_cmds=("g++-${min_ver}" "g++-$((min_ver+1))" "g++-$((min_ver+2))" "g++" "gcc")
    else
        compiler_cmds=("clang++-${min_ver}" "clang++-$((min_ver+1))" "clang++-$((min_ver+2))" "clang++" "clang")
    fi

    for compiler_cmd in "${compiler_cmds[@]}"; do
        if command -v "$compiler_cmd" >/dev/null 2>&1; then
            local compiler_path
            compiler_path=$(command -v "$compiler_cmd")
            if check_compiler_version "$compiler_path" "$compiler_type" "$min_ver"; then
                local full_version
                full_version=$(get_compiler_full_version "$compiler_path" "$compiler_type")
                local display_name
                if [[ "$compiler_type" == "gcc" ]]; then
                    display_name="System GCC $full_version"
                else
                    display_name="System Clang/LLVM $full_version"
                fi
                COMPILER_OPTIONS+=("$display_name")
                COMPILER_PATHS+=("$compiler_path")
                COMPILER_SOURCES+=("system")
                return 0
            fi
        fi
    done
    return 1
}

# 2. Check Spack installations
discover_spack_compiler() {
    local compiler_type="$1"
    local min_ver="$2"
    local spack_setup="$SPACK_USER_DIR/share/spack/setup-env.sh"

    if [[ ! -f "$spack_setup" ]]; then
        return 1
    fi

    # Source Spack to get access to spack command
    # shellcheck disable=SC1090
    source "$spack_setup" 2>/dev/null || return 1

    local spack_pkg
    if [[ "$compiler_type" == "gcc" ]]; then
        spack_pkg="gcc"
    else
        spack_pkg="llvm"
    fi

    # Find all installed compiler versions
    local compiler_specs
    compiler_specs=$(spack find --format "{name}@{version} {prefix}" "$spack_pkg" 2>/dev/null || true)

    if [[ -z "$compiler_specs" ]]; then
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

        # Extract version from spec (e.g., "gcc@14.2.0" -> "14")
        local version_str
        version_str=$(echo "$spec" | grep -oP '@\K\d+' | head -1)

        if [[ -z "$version_str" ]] || [[ "$version_str" -lt "$min_ver" ]]; then
            continue
        fi

        local compiler_bin
        if [[ "$compiler_type" == "gcc" ]]; then
            compiler_bin="$prefix/bin/g++"
        else
            compiler_bin="$prefix/bin/clang++"
        fi

        if [[ -x "$compiler_bin" ]]; then
            local full_version
            full_version=$(get_compiler_full_version "$compiler_bin" "$compiler_type")
            local display_name
            if [[ "$compiler_type" == "gcc" ]]; then
                display_name="Spack GCC $full_version ($prefix)"
            else
                display_name="Spack Clang/LLVM $full_version ($prefix)"
            fi
            COMPILER_OPTIONS+=("$display_name")
            COMPILER_PATHS+=("$compiler_bin")
            COMPILER_SOURCES+=("spack")
            found=1
        fi
    done <<< "$compiler_specs"

    [[ $found -eq 1 ]] && return 0 || return 1
}

# 3. Offer Spack installation option
offer_spack_install() {
    local compiler_type="$1"
    local min_ver="$2"

    local target_version
    if [[ "$compiler_type" == "gcc" ]]; then
        target_version="$LATEST_GCC_VERSION"
    else
        target_version="$LATEST_LLVM_VERSION"
    fi

    local display_name
    if [[ "$compiler_type" == "gcc" ]]; then
        display_name="Install GCC $target_version via Spack (recommended)"
    else
        display_name="Install LLVM/Clang $target_version via Spack (recommended)"
    fi

    COMPILER_OPTIONS+=("$display_name")
    COMPILER_PATHS+=("spack-install")
    COMPILER_SOURCES+=("spack-install")

    return 0
}

# Main discovery
main() {
    local compiler_type_display
    if [[ "$COMPILER_TYPE" == "gcc" ]]; then
        compiler_type_display="GCC"
    else
        compiler_type_display="Clang/LLVM"
    fi

    echo -e "${CYAN}Discovering $compiler_type_display $MIN_VERSION+ installations...${NC}" >&2

    # Discover all sources
    discover_system_compiler "$COMPILER_TYPE" "$MIN_VERSION" || true
    discover_spack_compiler "$COMPILER_TYPE" "$MIN_VERSION" || true
    offer_spack_install "$COMPILER_TYPE" "$MIN_VERSION" || true

    # Add custom option for interactive mode
    if [[ "$MODE" == "interactive" ]]; then
        COMPILER_OPTIONS+=("Specify custom compiler path")
        COMPILER_PATHS+=("custom")
        COMPILER_SOURCES+=("custom")
    fi

    # Output results
    if [[ ${#COMPILER_OPTIONS[@]} -eq 0 ]]; then
        echo -e "${YELLOW}No $compiler_type_display $MIN_VERSION+ installations found.${NC}" >&2
        echo "spack-install:spack-install"  # Default to Spack installation
        return 0
    fi

    if [[ "$MODE" == "auto" ]]; then
        # For auto mode (tests), prefer system, then Spack, then spack-install
        for i in "${!COMPILER_SOURCES[@]}"; do
            if [[ "${COMPILER_SOURCES[$i]}" == "system" ]]; then
                echo "${COMPILER_PATHS[$i]}:system"
                return 0
            fi
        done
        for i in "${!COMPILER_SOURCES[@]}"; do
            if [[ "${COMPILER_SOURCES[$i]}" == "spack" ]]; then
                echo "${COMPILER_PATHS[$i]}:spack"
                return 0
            fi
        done
        # Fall back to spack-install if no suitable compiler found
        echo "spack-install:spack-install"
        return 0
    fi

    # Interactive mode - show menu
    echo "" >&2
    echo -e "${GREEN}Available $compiler_type_display $MIN_VERSION+ options:${NC}" >&2
    echo "" >&2

    for i in "${!COMPILER_OPTIONS[@]}"; do
        local num=$((i + 1))
        echo -e "  ${CYAN}[$num]${NC} ${COMPILER_OPTIONS[$i]}" >&2
    done

    echo "" >&2
    read -r -p "Select option [1-${#COMPILER_OPTIONS[@]}]: " choice

    if [[ -z "$choice" ]]; then
        choice=1
    fi

    local idx=$((choice - 1))

    if [[ $idx -lt 0 ]] || [[ $idx -ge ${#COMPILER_OPTIONS[@]} ]]; then
        echo -e "${YELLOW}Invalid choice, defaulting to option 1${NC}" >&2
        idx=0
    fi

    local selected_path="${COMPILER_PATHS[$idx]}"
    local selected_source="${COMPILER_SOURCES[$idx]}"

    if [[ "$selected_source" == "custom" ]]; then
        local compiler_name
        if [[ "$COMPILER_TYPE" == "gcc" ]]; then
            compiler_name="g++"
        else
            compiler_name="clang++"
        fi
        read -r -p "Enter path to $compiler_name $MIN_VERSION+ executable: " custom_path
        if [[ -x "$custom_path" ]] && check_compiler_version "$custom_path" "$COMPILER_TYPE" "$MIN_VERSION"; then
            echo "$custom_path:custom"
        else
            echo -e "${YELLOW}Invalid compiler path or version mismatch. Falling back to Spack install.${NC}" >&2
            echo "spack-install:spack-install"
        fi
    else
        echo "$selected_path:$selected_source"
    fi
}

main "$@"
