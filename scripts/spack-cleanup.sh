#!/bin/bash
# spack-cleanup.sh - Automated Spack disk cleanup
#
# This script performs systematic cleanup of Spack's disk usage by:
# 1. Pushing all installed packages to a binary cache (preserving binaries)
# 2. Running garbage collection to remove unused packages
# 3. Cleaning temporary files (build stages, downloads, caches)
#
# Usage:
#   ./spack-cleanup.sh [--cache-dir <path>] [--no-push] [--dry-run]
#
# Options:
#   --cache-dir <path>  Directory for binary cache (default: ~/spack-cache)
#   --no-push           Skip pushing packages to cache
#   --dry-run           Show what would be done without making changes
#
# Environment variables:
#   SPACK_CACHE         Default cache directory (overridden by --cache-dir)
#
# See docs/SPACK_DISK_MANAGEMENT.md for more information.

set -e

# Default values
CACHE_DIR="${SPACK_CACHE:-$HOME/spack-cache}"
DO_PUSH=true
DRY_RUN=false

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --cache-dir)
            CACHE_DIR="$2"
            shift 2
            ;;
        --no-push)
            DO_PUSH=false
            shift
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        -h|--help)
            echo "Usage: $0 [--cache-dir <path>] [--no-push] [--dry-run]"
            echo ""
            echo "Options:"
            echo "  --cache-dir <path>  Directory for binary cache (default: ~/spack-cache)"
            echo "  --no-push           Skip pushing packages to cache"
            echo "  --dry-run           Show what would be done without making changes"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Check if spack is available
if ! command -v spack &> /dev/null; then
    echo "Error: spack command not found. Please ensure Spack is installed and in your PATH."
    exit 1
fi

echo "=== Spack Disk Cleanup ==="
echo "Cache directory: $CACHE_DIR"
echo "Push to cache: $DO_PUSH"
echo "Dry run: $DRY_RUN"
echo ""

# Get initial disk usage
echo "=== Initial Disk Usage ==="
SPACK_ROOT=$(spack location -r 2>/dev/null || echo "")
if [ -n "$SPACK_ROOT" ] && [ -d "$SPACK_ROOT/opt" ]; then
    echo "Installed packages: $(du -sh "$SPACK_ROOT/opt" 2>/dev/null | cut -f1)"
fi
if [ -d "$CACHE_DIR" ]; then
    echo "Binary cache: $(du -sh "$CACHE_DIR" 2>/dev/null | cut -f1)"
fi
echo ""

# Step 1: Push all packages to cache
if [ "$DO_PUSH" = true ]; then
    echo "=== Step 1: Pushing packages to binary cache ==="

    # Create cache directory if it doesn't exist
    if [ ! -d "$CACHE_DIR" ]; then
        if [ "$DRY_RUN" = true ]; then
            echo "[DRY RUN] Would create directory: $CACHE_DIR"
        else
            mkdir -p "$CACHE_DIR"
            echo "Created cache directory: $CACHE_DIR"
        fi
    fi

    # Get list of installed package hashes
    HASHES=$(spack find --format '{hash}' 2>/dev/null | tr '\n' ' ')

    if [ -n "$HASHES" ]; then
        if [ "$DRY_RUN" = true ]; then
            echo "[DRY RUN] Would push packages to cache:"
            spack find --format '{name}@{version}/{hash:7}' 2>/dev/null || true
        else
            echo "Pushing packages to cache..."
            # Push packages (ignore errors for already-cached packages)
            spack buildcache push --unsigned "$CACHE_DIR" $HASHES 2>/dev/null || true

            echo "Updating cache index..."
            spack buildcache update-index "$CACHE_DIR"
        fi
    else
        echo "No packages installed to push."
    fi
    echo ""
fi

# Step 2: Garbage collection
echo "=== Step 2: Running garbage collection ==="
if [ "$DRY_RUN" = true ]; then
    echo "[DRY RUN] Would remove the following unused packages:"
    spack gc 2>/dev/null || echo "No unused packages to remove."
else
    spack gc -y 2>/dev/null || echo "No unused packages to remove."
fi
echo ""

# Step 3: Clean temporary files
echo "=== Step 3: Cleaning temporary files ==="
if [ "$DRY_RUN" = true ]; then
    echo "[DRY RUN] Would clean:"
    echo "  - Build stages"
    echo "  - Downloaded sources"
    echo "  - Misc caches"
    echo "  - Python cache files"
else
    spack clean -a
    echo "Temporary files cleaned."
fi
echo ""

# Step 4: Report final disk usage
echo "=== Final Disk Usage ==="
if [ -n "$SPACK_ROOT" ] && [ -d "$SPACK_ROOT/opt" ]; then
    echo "Installed packages: $(du -sh "$SPACK_ROOT/opt" 2>/dev/null | cut -f1)"
fi
if [ -d "$CACHE_DIR" ]; then
    echo "Binary cache: $(du -sh "$CACHE_DIR" 2>/dev/null | cut -f1)"
fi
echo ""

echo "=== Cleanup complete ==="
if [ "$DRY_RUN" = true ]; then
    echo "(This was a dry run - no changes were made)"
fi
