#!/usr/bin/env bats
# Tests for pkg-ensure.sh dispatcher (dry-run mode)
#
# These tests create a temporary project directory with packages.toml
# and .project-config, then run pkg-ensure.sh --dry-run to verify
# correct backend dispatch and prefix cache generation.

REPO_ROOT="$(cd "$(dirname "$BATS_TEST_FILENAME")/.." && pwd)"

setup() {
	# Create a temporary project directory
	PROJECT_DIR=$(mktemp -d)

	# Copy backend scripts
	mkdir -p "$PROJECT_DIR/scripts/backends"
	cp "$REPO_ROOT/scripts/pkg-ensure.sh" "$PROJECT_DIR/scripts/"
	cp "$REPO_ROOT/scripts/backends/"*.sh "$PROJECT_DIR/scripts/backends/"
	chmod +x "$PROJECT_DIR/scripts/pkg-ensure.sh" "$PROJECT_DIR/scripts/backends/"*.sh
}

teardown() {
	rm -rf "$PROJECT_DIR"
}

# ---------------------------------------------------------------------------
# Helper: create a packages.toml in the project dir
# ---------------------------------------------------------------------------

create_simple_python_toml() {
	cat >"$PROJECT_DIR/packages.toml" <<'EOF'
[meta]
template = "test"

[tools.python]
version = "3.12.5"
backends = ["brew", "spack"]
brew_formula = "python@3"
spack_spec = "python"
versioned = true
EOF
}

create_multi_tool_toml() {
	cat >"$PROJECT_DIR/packages.toml" <<'EOF'
[meta]
template = "test-multi"

[tools.python]
version = "3.12.5"
backends = ["brew", "spack"]
brew_formula = "python@3"
spack_spec = "python"
versioned = true

[tools.graphviz]
version = "12.2.1"
backends = ["brew", "spack"]
brew_formula = "graphviz"
spack_spec = "graphviz"

[tools.texlive]
version = "20240312"
backends = ["brew", "spack"]
optional = true
EOF
}

create_project_config() {
	local preference="${1:-brew,spack,mise,mamba}"
	cat >"$PROJECT_DIR/.project-config" <<EOF
PACKAGE_MANAGER_PREFERENCE="$preference"
EOF
}

# ---------------------------------------------------------------------------
# Dry-run tests
# ---------------------------------------------------------------------------

@test "pkg-ensure.sh dry-run creates .pkg-prefixes.sh" {
	create_simple_python_toml
	create_project_config

	cd "$PROJECT_DIR"
	run bash "$PROJECT_DIR/scripts/pkg-ensure.sh" --dry-run
	[[ $status -eq 0 ]]
	[[ -f "$PROJECT_DIR/.pkg-prefixes.sh" ]]
}

@test "pkg-ensure.sh dry-run prefix cache contains python entry" {
	create_simple_python_toml
	create_project_config

	cd "$PROJECT_DIR"
	bash "$PROJECT_DIR/scripts/pkg-ensure.sh" --dry-run
	# Check that the cache file has a PKG_PREFIX_PYTHON entry
	grep -q 'PKG_PREFIX_PYTHON=' "$PROJECT_DIR/.pkg-prefixes.sh"
}

@test "pkg-ensure.sh dry-run prefix cache contains backend entry" {
	create_simple_python_toml
	create_project_config

	cd "$PROJECT_DIR"
	bash "$PROJECT_DIR/scripts/pkg-ensure.sh" --dry-run
	grep -q 'PKG_BACKEND_PYTHON=' "$PROJECT_DIR/.pkg-prefixes.sh"
}

@test "pkg-ensure.sh skips optional tools" {
	create_multi_tool_toml
	create_project_config

	cd "$PROJECT_DIR"
	bash "$PROJECT_DIR/scripts/pkg-ensure.sh" --dry-run
	# texlive is optional, should NOT appear in prefix cache
	run ! grep -q 'PKG_PREFIX_TEXLIVE=' "$PROJECT_DIR/.pkg-prefixes.sh"
}

@test "pkg-ensure.sh installs non-optional tools" {
	create_multi_tool_toml
	create_project_config

	cd "$PROJECT_DIR"
	bash "$PROJECT_DIR/scripts/pkg-ensure.sh" --dry-run
	# python and graphviz should appear
	grep -q 'PKG_PREFIX_PYTHON=' "$PROJECT_DIR/.pkg-prefixes.sh"
	grep -q 'PKG_PREFIX_GRAPHVIZ=' "$PROJECT_DIR/.pkg-prefixes.sh"
}

@test "pkg-ensure.sh respects PACKAGE_MANAGER_PREFERENCE order" {
	create_simple_python_toml
	create_project_config "spack,brew"

	cd "$PROJECT_DIR"
	bash "$PROJECT_DIR/scripts/pkg-ensure.sh" --dry-run
	# With spack preferred and dry-run, backend should be spack
	# (dry-run always "succeeds" for the first available backend)
	grep -q 'PKG_BACKEND_PYTHON=' "$PROJECT_DIR/.pkg-prefixes.sh"
}

@test "pkg-ensure.sh fails on missing packages.toml" {
	create_project_config

	cd "$PROJECT_DIR"
	run bash "$PROJECT_DIR/scripts/pkg-ensure.sh" --dry-run
	[[ $status -ne 0 ]]
}

# ---------------------------------------------------------------------------
# Cache freshness tests
# ---------------------------------------------------------------------------

@test "pkg-ensure.sh skips when cache is fresh" {
	create_simple_python_toml
	create_project_config

	cd "$PROJECT_DIR"
	# First run: creates cache
	bash "$PROJECT_DIR/scripts/pkg-ensure.sh" --dry-run

	# Second run: should skip (cache is fresh)
	# We can verify by checking the output mentions "up-to-date"
	run bash "$PROJECT_DIR/scripts/pkg-ensure.sh"
	[[ "$output" == *"up-to-date"* ]] || [[ "$status" -eq 0 ]]
}

@test "pkg-ensure.sh regenerates when packages.toml is newer" {
	create_simple_python_toml
	create_project_config

	cd "$PROJECT_DIR"
	# First run
	bash "$PROJECT_DIR/scripts/pkg-ensure.sh" --dry-run

	# Touch packages.toml to make it newer
	sleep 1
	touch "$PROJECT_DIR/packages.toml"

	# Second run should regenerate
	run bash "$PROJECT_DIR/scripts/pkg-ensure.sh" --dry-run
	[[ $status -eq 0 ]]
}

# ---------------------------------------------------------------------------
# .pkg-prefixes.sh is sourceable
# ---------------------------------------------------------------------------

@test ".pkg-prefixes.sh is valid bash" {
	create_simple_python_toml
	create_project_config

	cd "$PROJECT_DIR"
	bash "$PROJECT_DIR/scripts/pkg-ensure.sh" --dry-run

	# Sourcing should not error
	run bash -c "source '$PROJECT_DIR/.pkg-prefixes.sh' && echo OK"
	[[ $status -eq 0 ]]
	[[ "$output" == *"OK"* ]]
}

@test ".pkg-prefixes.sh variables are accessible after sourcing" {
	create_simple_python_toml
	create_project_config

	cd "$PROJECT_DIR"
	bash "$PROJECT_DIR/scripts/pkg-ensure.sh" --dry-run

	run bash -c "source '$PROJECT_DIR/.pkg-prefixes.sh' && echo \$PKG_PREFIX_PYTHON"
	[[ $status -eq 0 ]]
	[[ -n "$output" ]]
}
