#!/usr/bin/env bash
# Check if the remote branch has commits not yet in the local branch.
# This script fetches from the remote and compares the local branch
# with its upstream tracking branch.
#
# Exit codes:
#   0 - Local branch is up-to-date or ahead of remote
#   1 - Remote has commits not in local branch (need to pull/rebase)
#   0 - No upstream tracking branch configured (warning only)
#   0 - No remotes configured (warning only, new repo)
#   0 - Network error during fetch (warning only, allows offline work)

set -euo pipefail

# Check if we're in a git repository
if ! git rev-parse --git-dir >/dev/null 2>&1; then
    echo "Warning: Not in a git repository. Skipping remote check."
    exit 0
fi

# Check if there are any remotes configured
if ! git remote | grep -q .; then
    echo "Warning: No remotes configured. Skipping remote check."
    echo "This is normal for newly created repositories."
    exit 0
fi

# Get the current branch name
current_branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || true)

if [[ -z "$current_branch" || "$current_branch" == "HEAD" ]]; then
    echo "Warning: Not on a branch (detached HEAD or no commits). Skipping remote check."
    exit 0
fi

# Get the upstream tracking branch (e.g., origin/main)
upstream=$(git rev-parse --abbrev-ref --symbolic-full-name "@{upstream}" 2>/dev/null || true)

if [[ -z "$upstream" ]]; then
    echo "Warning: No upstream tracking branch configured for '$current_branch'"
    echo "Skipping remote check. Set upstream with: git branch --set-upstream-to=origin/$current_branch"
    exit 0
fi

# Extract remote name from upstream (e.g., "origin" from "origin/main")
remote_name="${upstream%%/*}"

echo "Fetching from remote '$remote_name'..."
if ! git fetch "$remote_name" --quiet 2>&1; then
    echo "Warning: Could not fetch from remote '$remote_name' (network error?)"
    echo "Skipping remote check. You may be working offline."
    exit 0
fi

# Count commits that are in upstream but not in local branch
behind_count=$(git rev-list --count HEAD.."$upstream")

if [[ "$behind_count" -gt 0 ]]; then
    echo "ERROR: Your branch '$current_branch' is $behind_count commit(s) behind '$upstream'"
    echo ""
    echo "The remote has new commits that you need to integrate before committing."
    echo "Please run one of the following:"
    echo "  git pull --rebase    # Rebase your changes on top of remote"
    echo "  git pull             # Merge remote changes into your branch"
    echo ""
    exit 1
fi

echo "Branch '$current_branch' is up-to-date with '$upstream'"
exit 0
