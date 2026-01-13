#!/usr/bin/env bash
# Test helper functions for bats tests
# shellcheck disable=SC2154  # $output and $status are set by bats

# Get the project root directory
get_project_root() {
  local test_dir
  test_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  dirname "$test_dir"
}

# Setup function called before each test
setup() {
  # Set up test environment
  export PROJECT_ROOT
  PROJECT_ROOT="$(get_project_root)"
  export PATH="${PROJECT_ROOT}/bin:${PATH}"

  # Create a temporary directory for test artifacts
  export TEST_TEMP_DIR
  TEST_TEMP_DIR="$(mktemp -d)"
}

# Teardown function called after each test
teardown() {
  # Clean up temporary directory
  if [[ -n "${TEST_TEMP_DIR:-}" && -d "$TEST_TEMP_DIR" ]]; then
    rm -rf "$TEST_TEMP_DIR"
  fi
}

# Assert that a file exists
assert_file_exists() {
  local file="$1"
  if [[ ! -f "$file" ]]; then
    echo "Expected file to exist: $file" >&2
    return 1
  fi
}

# Assert that a directory exists
assert_dir_exists() {
  local dir="$1"
  if [[ ! -d "$dir" ]]; then
    echo "Expected directory to exist: $dir" >&2
    return 1
  fi
}

# Assert that output contains a string
assert_output_contains() {
  local expected="$1"
  if [[ "$output" != *"$expected"* ]]; then
    echo "Expected output to contain: $expected" >&2
    echo "Actual output: $output" >&2
    return 1
  fi
}

# Assert that output does not contain a string
assert_output_not_contains() {
  local unexpected="$1"
  if [[ "$output" == *"$unexpected"* ]]; then
    echo "Expected output NOT to contain: $unexpected" >&2
    echo "Actual output: $output" >&2
    return 1
  fi
}

# Assert that a command succeeds
assert_success() {
  if [[ "$status" -ne 0 ]]; then
    echo "Expected command to succeed, but it failed with status: $status" >&2
    echo "Output: $output" >&2
    return 1
  fi
}

# Assert that a command fails
assert_failure() {
  if [[ "$status" -eq 0 ]]; then
    echo "Expected command to fail, but it succeeded" >&2
    echo "Output: $output" >&2
    return 1
  fi
}

# Assert that status equals expected value
assert_status() {
  local expected="$1"
  if [[ "$status" -ne "$expected" ]]; then
    echo "Expected status: $expected, got: $status" >&2
    echo "Output: $output" >&2
    return 1
  fi
}
