#!/usr/bin/env bash
{% raw %}
# Common library functions for {% endraw %}{{ cookiecutter.project_name }}{% raw %}
# Source this file in your scripts: source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

set -euo pipefail

# ------------------------------------------------------------------------------
# Logging functions
# ------------------------------------------------------------------------------

# Log levels
readonly LOG_LEVEL_DEBUG=0
readonly LOG_LEVEL_INFO=1
readonly LOG_LEVEL_WARN=2
readonly LOG_LEVEL_ERROR=3

# Current log level (can be overridden by setting LOG_LEVEL env var)
LOG_LEVEL="${LOG_LEVEL:-$LOG_LEVEL_INFO}"

# Colors for terminal output
if [[ -t 1 ]]; then
  readonly COLOR_RESET='\033[0m'
  readonly COLOR_RED='\033[0;31m'
  readonly COLOR_GREEN='\033[0;32m'
  readonly COLOR_YELLOW='\033[0;33m'
  readonly COLOR_BLUE='\033[0;34m'
  readonly COLOR_GRAY='\033[0;90m'
else
  readonly COLOR_RESET=''
  readonly COLOR_RED=''
  readonly COLOR_GREEN=''
  readonly COLOR_YELLOW=''
  readonly COLOR_BLUE=''
  readonly COLOR_GRAY=''
fi

# Log a debug message
log_debug() {
  if [[ "$LOG_LEVEL" -le "$LOG_LEVEL_DEBUG" ]]; then
    echo -e "${COLOR_GRAY}[DEBUG]${COLOR_RESET} $*" >&2
  fi
}

# Log an info message
log_info() {
  if [[ "$LOG_LEVEL" -le "$LOG_LEVEL_INFO" ]]; then
    echo -e "${COLOR_BLUE}[INFO]${COLOR_RESET} $*" >&2
  fi
}

# Log a warning message
log_warn() {
  if [[ "$LOG_LEVEL" -le "$LOG_LEVEL_WARN" ]]; then
    echo -e "${COLOR_YELLOW}[WARN]${COLOR_RESET} $*" >&2
  fi
}

# Log an error message
log_error() {
  if [[ "$LOG_LEVEL" -le "$LOG_LEVEL_ERROR" ]]; then
    echo -e "${COLOR_RED}[ERROR]${COLOR_RESET} $*" >&2
  fi
}

# Log a success message
log_success() {
  echo -e "${COLOR_GREEN}[OK]${COLOR_RESET} $*" >&2
}

# Die with an error message
die() {
  log_error "$@"
  exit 1
}

# ------------------------------------------------------------------------------
# Utility functions
# ------------------------------------------------------------------------------

# Check if a command exists
command_exists() {
  command -v "$1" >/dev/null 2>&1
}

# Require a command to exist, die if not found
require_command() {
  local cmd="$1"
  local install_hint="${2:-}"
  if ! command_exists "$cmd"; then
    if [[ -n "$install_hint" ]]; then
      die "Required command '$cmd' not found. $install_hint"
    else
      die "Required command '$cmd' not found."
    fi
  fi
}

# Get the directory of the current script
get_script_dir() {
  local source="${BASH_SOURCE[1]:-${BASH_SOURCE[0]}}"
  local dir
  while [[ -L "$source" ]]; do
    dir="$(cd -P "$(dirname "$source")" && pwd)"
    source="$(readlink "$source")"
    [[ "$source" != /* ]] && source="$dir/$source"
  done
  cd -P "$(dirname "$source")" && pwd
}

# Get the project root directory (assumes lib/ is one level below root)
get_project_root() {
  local script_dir
  script_dir="$(get_script_dir)"
  dirname "$script_dir"
}

# Trim whitespace from a string
trim() {
  local var="$*"
  # Remove leading whitespace
  var="${var#"${var%%[![:space:]]*}"}"
  # Remove trailing whitespace
  var="${var%"${var##*[![:space:]]}"}"
  echo -n "$var"
}

# Check if running as root
is_root() {
  [[ "$(id -u)" -eq 0 ]]
}

# Require root privileges
require_root() {
  if ! is_root; then
    die "This script must be run as root"
  fi
}

# Create a temporary directory and register cleanup
create_temp_dir() {
  local prefix="${1:-{% endraw %}{{ cookiecutter.project_slug }}{% raw %}}"
  local temp_dir
  temp_dir="$(mktemp -d -t "${prefix}.XXXXXX")"
  # Register cleanup trap
  trap 'rm -rf "$temp_dir"' EXIT
  echo "$temp_dir"
}

# Confirm an action with the user
confirm() {
  local prompt="${1:-Are you sure?}"
  local default="${2:-n}"

  local yn
  if [[ "$default" =~ ^[Yy] ]]; then
    read -r -p "$prompt [Y/n] " yn
    yn="${yn:-y}"
  else
    read -r -p "$prompt [y/N] " yn
    yn="${yn:-n}"
  fi

  [[ "$yn" =~ ^[Yy] ]]
}

# ------------------------------------------------------------------------------
# Version comparison
# ------------------------------------------------------------------------------

# Compare two version strings
# Returns: 0 if equal, 1 if first > second, 2 if first < second
version_compare() {
  if [[ "$1" == "$2" ]]; then
    return 0
  fi

  local i
  local -a ver1 ver2

  # Split version strings into arrays using read -a
  IFS='.' read -ra ver1 <<<"$1"
  IFS='.' read -ra ver2 <<<"$2"

  # Fill empty fields with zeros
  for ((i = ${#ver1[@]}; i < ${#ver2[@]}; i++)); do
    ver1[i]=0
  done
  for ((i = ${#ver2[@]}; i < ${#ver1[@]}; i++)); do
    ver2[i]=0
  done

  for ((i = 0; i < ${#ver1[@]}; i++)); do
    if ((10#${ver1[i]} > 10#${ver2[i]})); then
      return 1
    fi
    if ((10#${ver1[i]} < 10#${ver2[i]})); then
      return 2
    fi
  done

  return 0
}

# Check if version meets minimum requirement
version_gte() {
  local version="$1"
  local required="$2"
  version_compare "$version" "$required"
  local result=$?
  [[ $result -eq 0 || $result -eq 1 ]]
}
{% endraw %}
