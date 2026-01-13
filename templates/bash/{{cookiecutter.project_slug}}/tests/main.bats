#!/usr/bin/env bats
# Tests for {{ cookiecutter.project_name }}

# Load test helper
load 'test_helper'

# ------------------------------------------------------------------------------
# Main CLI tests
# ------------------------------------------------------------------------------

@test "main script exists and is executable" {
  assert_file_exists "${PROJECT_ROOT}/bin/{{ cookiecutter.project_slug }}"
  [[ -x "${PROJECT_ROOT}/bin/{{ cookiecutter.project_slug }}" ]]
}

@test "main script runs without errors" {
  run {{ cookiecutter.project_slug }}
  assert_success
}

@test "main script shows help with -h flag" {
  run {{ cookiecutter.project_slug }} -h
  assert_success
  assert_output_contains "Usage:"
  assert_output_contains "--help"
}

@test "main script shows help with --help flag" {
  run {{ cookiecutter.project_slug }} --help
  assert_success
  assert_output_contains "Usage:"
}

@test "main script shows version with version command" {
  run {{ cookiecutter.project_slug }} version
  assert_success
  assert_output_contains "version"
}

@test "main script shows version with --version flag" {
  run {{ cookiecutter.project_slug }} --version
  assert_success
  assert_output_contains "version"
}

@test "hello command outputs greeting" {
  run {{ cookiecutter.project_slug }} hello
  assert_success
  assert_output_contains "Hello, World!"
}

@test "hello command with name argument" {
  run {{ cookiecutter.project_slug }} hello Alice
  assert_success
  assert_output_contains "Hello, Alice!"
}

@test "default command is hello" {
  run {{ cookiecutter.project_slug }}
  assert_success
  assert_output_contains "Hello, World!"
}

@test "unknown option fails" {
  run {{ cookiecutter.project_slug }} --unknown-option
  assert_failure
}

# ------------------------------------------------------------------------------
# Library tests
# ------------------------------------------------------------------------------

@test "common.sh library exists" {
  assert_file_exists "${PROJECT_ROOT}/lib/common.sh"
}

@test "common.sh can be sourced" {
  run bash -c "source '${PROJECT_ROOT}/lib/common.sh'"
  assert_success
}

@test "log_info function works" {
  run bash -c "source '${PROJECT_ROOT}/lib/common.sh' && log_info 'test message'"
  assert_success
  assert_output_contains "test message"
}

@test "log_error function works" {
  run bash -c "source '${PROJECT_ROOT}/lib/common.sh' && log_error 'error message'"
  assert_success
  assert_output_contains "error message"
}

@test "command_exists returns true for existing command" {
  run bash -c "source '${PROJECT_ROOT}/lib/common.sh' && command_exists bash && echo 'found'"
  assert_success
  assert_output_contains "found"
}

@test "command_exists returns false for non-existing command" {
  run bash -c "source '${PROJECT_ROOT}/lib/common.sh' && command_exists nonexistent_command_xyz"
  assert_failure
}

@test "trim function removes whitespace" {
  run bash -c "source '${PROJECT_ROOT}/lib/common.sh' && trim '  hello world  '"
  assert_success
  [[ "$output" == "hello world" ]]
}

@test "version_compare returns 0 for equal versions" {
  run bash -c "source '${PROJECT_ROOT}/lib/common.sh' && version_compare '1.2.3' '1.2.3'"
  assert_status 0
}

@test "version_compare returns 1 when first > second" {
  run bash -c "source '${PROJECT_ROOT}/lib/common.sh' && version_compare '2.0.0' '1.9.9'"
  assert_status 1
}

@test "version_compare returns 2 when first < second" {
  run bash -c "source '${PROJECT_ROOT}/lib/common.sh' && version_compare '1.0.0' '2.0.0'"
  assert_status 2
}

@test "version_gte returns true for equal version" {
  run bash -c "source '${PROJECT_ROOT}/lib/common.sh' && version_gte '1.0.0' '1.0.0' && echo 'ok'"
  assert_success
  assert_output_contains "ok"
}

@test "version_gte returns true for greater version" {
  run bash -c "source '${PROJECT_ROOT}/lib/common.sh' && version_gte '2.0.0' '1.0.0' && echo 'ok'"
  assert_success
  assert_output_contains "ok"
}

@test "version_gte returns false for lesser version" {
  run bash -c "source '${PROJECT_ROOT}/lib/common.sh' && version_gte '1.0.0' '2.0.0' && echo 'ok'"
  assert_failure
}
