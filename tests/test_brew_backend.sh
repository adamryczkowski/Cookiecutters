#!/usr/bin/env bats
# Tests for the brew backend script (dry-run mode)

REPO_ROOT="$(cd "$(dirname "$BATS_TEST_FILENAME")/.." && pwd)"
BREW_BACKEND="$REPO_ROOT/scripts/backends/brew-backend.sh"

setup() {
	RESULT_FILE=$(mktemp)
}

teardown() {
	rm -f "$RESULT_FILE"
}

# ---------------------------------------------------------------------------
# Dry-run install tests
# ---------------------------------------------------------------------------

@test "brew-backend dry-run install produces a prefix" {
	run bash "$BREW_BACKEND" install "python@3" "3.12.5" "$RESULT_FILE" --dry-run
	[[ $status -eq 0 ]]
	[[ -f "$RESULT_FILE" ]]
	local prefix
	prefix=$(cat "$RESULT_FILE")
	[[ -n "$prefix" ]]
}

@test "brew-backend dry-run install with --versioned resolves formula" {
	run bash "$BREW_BACKEND" install "python@3" "3.12.5" "$RESULT_FILE" --versioned --dry-run
	[[ $status -eq 0 ]]
	local prefix
	prefix=$(cat "$RESULT_FILE")
	# Should contain python@3.12 (versioned formula)
	[[ "$prefix" == *"python@3.12"* ]]
}

@test "brew-backend dry-run install with major version format" {
	run bash "$BREW_BACKEND" install "node" "22.1.0" "$RESULT_FILE" --versioned --version-format=major --dry-run
	[[ $status -eq 0 ]]
	local prefix
	prefix=$(cat "$RESULT_FILE")
	[[ "$prefix" == *"node@22"* ]]
}

@test "brew-backend dry-run install non-versioned formula" {
	run bash "$BREW_BACKEND" install "graphviz" "12.2.1" "$RESULT_FILE" --dry-run
	[[ $status -eq 0 ]]
	local prefix
	prefix=$(cat "$RESULT_FILE")
	[[ "$prefix" == *"graphviz"* ]]
	# Should NOT contain version suffix
	[[ "$prefix" != *"graphviz@"* ]]
}

# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------

@test "brew-backend fails with no arguments" {
	run bash "$BREW_BACKEND"
	[[ $status -ne 0 ]]
}

@test "brew-backend fails with unknown action" {
	run bash "$BREW_BACKEND" unknown-action
	[[ $status -ne 0 ]]
}

# ---------------------------------------------------------------------------
# resolve_formula tests (via dry-run install)
# ---------------------------------------------------------------------------

@test "brew-backend versioned python@3 + 3.11.8 -> python@3.11" {
	run bash "$BREW_BACKEND" install "python@3" "3.11.8" "$RESULT_FILE" --versioned --dry-run
	[[ $status -eq 0 ]]
	local prefix
	prefix=$(cat "$RESULT_FILE")
	[[ "$prefix" == *"python@3.11"* ]]
}
