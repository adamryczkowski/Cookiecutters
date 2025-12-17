#!/usr/bin/env bash
# discover-nodejs.sh - Discover available Node.js installations
# Returns a list of Node.js installations with their paths and sources
#
# Usage:
#   ./scripts/discover-nodejs.sh <version> [mode]
#   version: e.g., "20", "22", "24"
#   mode: "interactive" (default) or "auto"

set -euo pipefail

NODE_VERSION="${1:-22}"
MODE="${2:-interactive}"
SPACK_USER_DIR="${SPACK_USER_DIR:-$HOME/.local/share/spack}"

# Minimum version for Slidev (Node.js 18+)
MIN_NODE_MAJOR=18

# Latest stable LTS versions (as of December 2025)
# v24 = Active LTS (Krypton), v22 = Maintenance LTS (Jod), v20 = Maintenance LTS (Iron)
LATEST_NODE_VERSION=24

# Validate minimum Node.js version
validate_min_version() {
    local version="$1"
    local major="${version%%.*}"

    if [[ "$major" -lt "$MIN_NODE_MAJOR" ]]; then
        echo "Error: Node.js version must be >= ${MIN_NODE_MAJOR}. Got: $version" >&2
        exit 1
    fi
}

# Validate the requested version
validate_min_version "$NODE_VERSION"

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

declare -a NODE_OPTIONS=()
declare -a NODE_PATHS=()
declare -a NODE_SOURCES=()

# Function to check if a Node.js matches the required version
check_node_version() {
    local node_path="$1"
    local required_version="$2"

    if [[ ! -x "$node_path" ]]; then
        return 1
    fi

    local version
    version=$("$node_path" --version 2>&1 | grep -oP 'v\K\d+' | head -1) || return 1

    if [[ "$version" == "$required_version" ]]; then
        return 0
    fi
    return 1
}

# Function to get full Node.js version
get_node_full_version() {
    local node_path="$1"
    "$node_path" --version 2>&1 | grep -oP 'v\K[\d.]+' | head -1 || echo "unknown"
}

# Function to get Node.js major version
get_node_major_version() {
    local node_path="$1"
    "$node_path" --version 2>&1 | grep -oP 'v\K\d+' | head -1 || echo "0"
}

# 1. Check system Node.js in PATH
discover_system_node() {
    local node_cmd
    for node_cmd in "node" "nodejs"; do
        if command -v "$node_cmd" >/dev/null 2>&1; then
            local node_path
            node_path=$(command -v "$node_cmd")
            if check_node_version "$node_path" "$NODE_VERSION"; then
                local full_version
                full_version=$(get_node_full_version "$node_path")
                NODE_OPTIONS+=("System Node.js $full_version")
                NODE_PATHS+=("$node_path")
                NODE_SOURCES+=("system")
                return 0
            fi
        fi
    done
    return 1
}


# 3. Check nvm installations
discover_nvm_node() {
    local nvm_dir="${NVM_DIR:-$HOME/.nvm}"

    if [[ ! -d "$nvm_dir/versions/node" ]]; then
        return 1
    fi

    local found=0
    for version_dir in "$nvm_dir/versions/node"/v"${NODE_VERSION}".*; do
        if [[ -d "$version_dir" ]] && [[ -x "$version_dir/bin/node" ]]; then
            local full_version
            full_version=$(get_node_full_version "$version_dir/bin/node")
            NODE_OPTIONS+=("nvm Node.js $full_version ($version_dir)")
            NODE_PATHS+=("$version_dir/bin/node")
            NODE_SOURCES+=("nvm")
            found=1
        fi
    done

    [[ $found -eq 1 ]] && return 0 || return 1
}

# 4. Check fnm installations
discover_fnm_node() {
    local fnm_dir="${FNM_DIR:-$HOME/.local/share/fnm}"

    if [[ ! -d "$fnm_dir/node-versions" ]]; then
        return 1
    fi

    local found=0
    for version_dir in "$fnm_dir/node-versions"/v"${NODE_VERSION}".*; do
        if [[ -d "$version_dir" ]] && [[ -x "$version_dir/installation/bin/node" ]]; then
            local full_version
            full_version=$(get_node_full_version "$version_dir/installation/bin/node")
            NODE_OPTIONS+=("fnm Node.js $full_version ($version_dir)")
            NODE_PATHS+=("$version_dir/installation/bin/node")
            NODE_SOURCES+=("fnm")
            found=1
        fi
    done

    [[ $found -eq 1 ]] && return 0 || return 1
}

# 2. Check Spack installations
discover_spack_node() {
    local spack_setup="$SPACK_USER_DIR/share/spack/setup-env.sh"

    if [[ ! -f "$spack_setup" ]]; then
        return 1
    fi

    # Source Spack to get access to spack command
    # shellcheck disable=SC1090
    source "$spack_setup" 2>/dev/null || return 1

    # Find all installed Node.js versions matching the required version
    local node_specs
    node_specs=$(spack find --format "{name}@{version} {prefix}" node-js@"${NODE_VERSION}" 2>/dev/null || true)

    if [[ -z "$node_specs" ]]; then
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

        if [[ -x "$prefix/bin/node" ]]; then
            local full_version
            full_version=$(get_node_full_version "$prefix/bin/node")
            NODE_OPTIONS+=("Spack Node.js $full_version ($prefix)")
            NODE_PATHS+=("$prefix/bin/node")
            NODE_SOURCES+=("spack")
            found=1
        fi
    done <<< "$node_specs"

    [[ $found -eq 1 ]] && return 0 || return 1
}

# 3. Offer Spack installation option (recommended for Node.js)
offer_spack_install() {
    NODE_OPTIONS+=("Install Node.js $NODE_VERSION via Spack (recommended)")
    NODE_PATHS+=("spack-install")
    NODE_SOURCES+=("spack-install")
    return 0
}

# Main discovery
main() {
    echo -e "${CYAN}Discovering Node.js $NODE_VERSION installations...${NC}" >&2

    # Discover all sources
    discover_system_node || true
    discover_spack_node || true
    discover_nvm_node || true
    discover_fnm_node || true
    offer_spack_install || true

    # Add custom option for interactive mode
    if [[ "$MODE" == "interactive" ]]; then
        NODE_OPTIONS+=("Specify custom Node.js path")
        NODE_PATHS+=("custom")
        NODE_SOURCES+=("custom")
    fi

    # Output results
    if [[ ${#NODE_OPTIONS[@]} -eq 0 ]]; then
        echo -e "${YELLOW}No Node.js $NODE_VERSION installations found.${NC}" >&2
        echo "spack-install:spack-install"  # Default to Spack installation
        return 0
    fi

    if [[ "$MODE" == "auto" ]]; then
        # For auto mode (tests), prefer system, then Spack, then nvm, then spack-install
        for i in "${!NODE_SOURCES[@]}"; do
            if [[ "${NODE_SOURCES[$i]}" == "system" ]]; then
                echo "${NODE_PATHS[$i]}:system"
                return 0
            fi
        done
        for i in "${!NODE_SOURCES[@]}"; do
            if [[ "${NODE_SOURCES[$i]}" == "spack" ]]; then
                echo "${NODE_PATHS[$i]}:spack"
                return 0
            fi
        done
        for i in "${!NODE_SOURCES[@]}"; do
            if [[ "${NODE_SOURCES[$i]}" == "nvm" ]]; then
                echo "${NODE_PATHS[$i]}:nvm"
                return 0
            fi
        done
        # Fall back to spack-install if no suitable Node.js found
        echo "spack-install:spack-install"
        return 0
    fi

    # Interactive mode - show menu
    echo "" >&2
    echo -e "${GREEN}Available Node.js $NODE_VERSION options:${NC}" >&2
    echo "" >&2

    for i in "${!NODE_OPTIONS[@]}"; do
        local num=$((i + 1))
        echo -e "  ${CYAN}[$num]${NC} ${NODE_OPTIONS[$i]}" >&2
    done

    echo "" >&2
    read -r -p "Select option [1-${#NODE_OPTIONS[@]}]: " choice

    if [[ -z "$choice" ]]; then
        choice=1
    fi

    local idx=$((choice - 1))

    if [[ $idx -lt 0 ]] || [[ $idx -ge ${#NODE_OPTIONS[@]} ]]; then
        echo -e "${YELLOW}Invalid choice, defaulting to option 1${NC}" >&2
        idx=0
    fi

    local selected_path="${NODE_PATHS[$idx]}"
    local selected_source="${NODE_SOURCES[$idx]}"

    if [[ "$selected_source" == "custom" ]]; then
        read -r -p "Enter path to Node.js $NODE_VERSION executable: " custom_path
        if [[ -x "$custom_path" ]]; then
            local major_version
            major_version=$(get_node_major_version "$custom_path")
            if [[ "$major_version" == "$NODE_VERSION" ]]; then
                echo "$custom_path:custom"
            else
                echo -e "${YELLOW}Version mismatch (got v$major_version, expected v$NODE_VERSION). Falling back to Spack install.${NC}" >&2
                echo "spack-install:spack-install"
            fi
        else
            echo -e "${YELLOW}Invalid Node.js path. Falling back to Spack install.${NC}" >&2
            echo "spack-install:spack-install"
        fi
    else
        echo "$selected_path:$selected_source"
    fi
}

main "$@"
