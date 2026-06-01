#!/usr/bin/env bats
# Tests for the packages.toml parser in pkg-ensure.sh
#
# We source the parser functions from pkg-ensure.sh and test them
# against fixture files.

REPO_ROOT="$(cd "$(dirname "$BATS_TEST_FILENAME")/.." && pwd)"

# Source pkg-ensure.sh functions (we need to extract just the parser).
# Since pkg-ensure.sh calls main() at the end, we override main to no-op.
setup() {
	# Reset global state before each test. TOOL_MAMBA_PACKAGE and
	# TOOL_VERSION_FORMAT are intentionally NOT redeclared here: the
	# ``eval $(sed ... pkg-ensure.sh)`` below re-runs pkg-ensure.sh's
	# top-level ``declare -A`` statements, which reset all parser-owned
	# arrays to empty. Listing them again here would be both redundant
	# and trigger shellcheck SC2034 (since the test file itself never
	# reads them — only the sourced parser does).
	TOOL_NAMES=()
	declare -gA TOOL_VERSION=()
	declare -gA TOOL_BACKENDS=()
	declare -gA TOOL_BREW_FORMULA=()
	declare -gA TOOL_SPACK_SPEC=()
	declare -gA TOOL_MISE_PLUGIN=()
	declare -gA TOOL_VERSIONED=()
	declare -gA TOOL_OPTIONAL=()
	declare -gA TOOL_OPTIONAL_WHEN=()

	# Source just the parser function by extracting it
	# We source the whole file but override main
	eval "$(sed 's/^main "$@"$//' "$REPO_ROOT/scripts/pkg-ensure.sh")"
}

# ---------------------------------------------------------------------------
# Simple Python fixture
# ---------------------------------------------------------------------------

@test "parse simple-python fixture: finds python tool" {
	parse_packages_toml "$REPO_ROOT/tests/fixtures/packages-simple-python.toml"
	[[ ${#TOOL_NAMES[@]} -eq 1 ]]
	[[ "${TOOL_NAMES[0]}" == "python" ]]
}

@test "parse simple-python fixture: python version" {
	parse_packages_toml "$REPO_ROOT/tests/fixtures/packages-simple-python.toml"
	[[ "${TOOL_VERSION[python]}" == "3.12.5" ]]
}

@test "parse simple-python fixture: python backends" {
	parse_packages_toml "$REPO_ROOT/tests/fixtures/packages-simple-python.toml"
	[[ "${TOOL_BACKENDS[python]}" == "brew,spack,mamba" ]]
}

@test "parse simple-python fixture: python brew formula" {
	parse_packages_toml "$REPO_ROOT/tests/fixtures/packages-simple-python.toml"
	[[ "${TOOL_BREW_FORMULA[python]}" == "python@3" ]]
}

@test "parse simple-python fixture: python spack spec" {
	parse_packages_toml "$REPO_ROOT/tests/fixtures/packages-simple-python.toml"
	[[ "${TOOL_SPACK_SPEC[python]}" == "python" ]]
}

@test "parse simple-python fixture: python versioned=true" {
	parse_packages_toml "$REPO_ROOT/tests/fixtures/packages-simple-python.toml"
	[[ "${TOOL_VERSIONED[python]}" == "true" ]]
}

# ---------------------------------------------------------------------------
# Asciidoc fixture
# ---------------------------------------------------------------------------

@test "parse asciidoc fixture: finds all tools" {
	parse_packages_toml "$REPO_ROOT/tests/fixtures/packages-asciidoc.toml"
	[[ ${#TOOL_NAMES[@]} -eq 6 ]]
}

@test "parse asciidoc fixture: ruby is mise-only" {
	parse_packages_toml "$REPO_ROOT/tests/fixtures/packages-asciidoc.toml"
	[[ "${TOOL_BACKENDS[ruby]}" == "mise" ]]
	[[ "${TOOL_MISE_PLUGIN[ruby]}" == "ruby" ]]
}

@test "parse asciidoc fixture: openjdk has brew and spack" {
	parse_packages_toml "$REPO_ROOT/tests/fixtures/packages-asciidoc.toml"
	[[ "${TOOL_BACKENDS[openjdk]}" == "brew,spack" ]]
	[[ "${TOOL_BREW_FORMULA[openjdk]}" == "openjdk" ]]
	[[ "${TOOL_SPACK_SPEC[openjdk]}" == "openjdk" ]]
}

@test "parse asciidoc fixture: texlive is optional" {
	parse_packages_toml "$REPO_ROOT/tests/fixtures/packages-asciidoc.toml"
	[[ "${TOOL_OPTIONAL[texlive]}" == "true" ]]
	[[ "${TOOL_OPTIONAL_WHEN[texlive]}" == "enable_tikz" ]]
}

@test "parse asciidoc fixture: graphviz is not optional" {
	parse_packages_toml "$REPO_ROOT/tests/fixtures/packages-asciidoc.toml"
	[[ "${TOOL_OPTIONAL[graphviz]}" == "false" ]]
}

# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

@test "validate detects missing version" {
	# Create a malformed fixture
	local tmpfile
	tmpfile=$(mktemp)
	cat >"$tmpfile" <<'EOF'
[tools.broken]
backends = ["brew"]
brew_formula = "broken"
EOF
	parse_packages_toml "$tmpfile"
	run validate_packages_toml
	[[ $status -ne 0 ]]
	rm -f "$tmpfile"
}

@test "validate detects missing backends" {
	local tmpfile
	tmpfile=$(mktemp)
	cat >"$tmpfile" <<'EOF'
[tools.broken]
version = "1.0"
EOF
	parse_packages_toml "$tmpfile"
	run validate_packages_toml
	[[ $status -ne 0 ]]
	rm -f "$tmpfile"
}

@test "validate passes for valid fixture" {
	parse_packages_toml "$REPO_ROOT/tests/fixtures/packages-simple-python.toml"
	run validate_packages_toml
	[[ $status -eq 0 ]]
}

# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------

@test "parse handles comments correctly" {
	local tmpfile
	tmpfile=$(mktemp)
	cat >"$tmpfile" <<'EOF'
# This is a comment
[tools.python]
# Another comment
version = "3.12"
backends = ["brew"]
brew_formula = "python@3"
EOF
	parse_packages_toml "$tmpfile"
	[[ "${TOOL_VERSION[python]}" == "3.12" ]]
	rm -f "$tmpfile"
}

@test "parse handles empty file gracefully" {
	local tmpfile
	tmpfile=$(mktemp)
	echo "" >"$tmpfile"
	parse_packages_toml "$tmpfile"
	[[ ${#TOOL_NAMES[@]} -eq 0 ]]
	rm -f "$tmpfile"
}

@test "parse ignores [meta] section" {
	local tmpfile
	tmpfile=$(mktemp)
	cat >"$tmpfile" <<'EOF'
[meta]
template = "test"

[tools.python]
version = "3.12"
backends = ["brew"]
EOF
	parse_packages_toml "$tmpfile"
	[[ ${#TOOL_NAMES[@]} -eq 1 ]]
	[[ "${TOOL_NAMES[0]}" == "python" ]]
	rm -f "$tmpfile"
}
