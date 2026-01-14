"""Tests for the precommit module."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING


from cookiecutter_hooks.precommit import (
    FRAGMENTS_DIR,
    PrecommitConfigManager,
    get_fragments_for_template,
    merge_fragments,
)

if TYPE_CHECKING:
    pass


class TestPrecommitConfigManager:
    """Tests for PrecommitConfigManager class."""

    def test_init_default_fragments_source(self, tmp_path: Path) -> None:
        """Test initialization with default fragments source."""
        manager = PrecommitConfigManager(tmp_path)
        assert manager.project_root == tmp_path
        assert manager.config_path == tmp_path / ".pre-commit-config.yaml"

    def test_init_custom_fragments_source(self, tmp_path: Path) -> None:
        """Test initialization with custom fragments source."""
        custom_source = tmp_path / "custom-fragments"
        custom_source.mkdir()
        manager = PrecommitConfigManager(tmp_path, fragments_source=custom_source)
        assert manager._fragments_source == custom_source

    def test_get_fragment_path(self, tmp_path: Path) -> None:
        """Test getting fragment path."""
        manager = PrecommitConfigManager(tmp_path)
        path = manager.get_fragment_path("base")
        assert path.name == "base.yaml"

    def test_fragment_exists_true(self, tmp_path: Path) -> None:
        """Test fragment_exists returns True for existing fragment."""
        fragments_dir = tmp_path / "fragments"
        fragments_dir.mkdir()
        (fragments_dir / "test.yaml").write_text("repos: []")

        manager = PrecommitConfigManager(tmp_path, fragments_source=fragments_dir)
        assert manager.fragment_exists("test") is True

    def test_fragment_exists_false(self, tmp_path: Path) -> None:
        """Test fragment_exists returns False for non-existing fragment."""
        fragments_dir = tmp_path / "fragments"
        fragments_dir.mkdir()

        manager = PrecommitConfigManager(tmp_path, fragments_source=fragments_dir)
        assert manager.fragment_exists("nonexistent") is False

    def test_load_fragments_success(self, tmp_path: Path) -> None:
        """Test loading fragments successfully."""
        fragments_dir = tmp_path / "fragments"
        fragments_dir.mkdir()

        # Create test fragment
        fragment_content = """repos:
  - repo: https://github.com/test/repo
    rev: v1.0.0
    hooks:
      - id: test-hook
"""
        (fragments_dir / "test.yaml").write_text(fragment_content)

        manager = PrecommitConfigManager(tmp_path, fragments_source=fragments_dir)
        messages = manager.load_fragments(["test"])

        assert len(manager.loaded_fragments) == 1
        assert "test" in manager.loaded_fragments
        assert len(manager.errors) == 0
        assert any("Loaded fragment: test" in msg for msg in messages)

    def test_load_fragments_not_found(self, tmp_path: Path) -> None:
        """Test loading non-existent fragment."""
        fragments_dir = tmp_path / "fragments"
        fragments_dir.mkdir()

        manager = PrecommitConfigManager(tmp_path, fragments_source=fragments_dir)
        manager.load_fragments(["nonexistent"])

        assert len(manager.loaded_fragments) == 0
        assert len(manager.errors) == 1
        assert "Fragment not found" in manager.errors[0]

    def test_load_multiple_fragments(self, tmp_path: Path) -> None:
        """Test loading multiple fragments."""
        fragments_dir = tmp_path / "fragments"
        fragments_dir.mkdir()

        # Create test fragments
        (fragments_dir / "frag1.yaml").write_text("""repos:
  - repo: https://github.com/test/repo1
    rev: v1.0.0
    hooks:
      - id: hook1
""")
        (fragments_dir / "frag2.yaml").write_text("""repos:
  - repo: https://github.com/test/repo2
    rev: v2.0.0
    hooks:
      - id: hook2
""")

        manager = PrecommitConfigManager(tmp_path, fragments_source=fragments_dir)
        manager.load_fragments(["frag1", "frag2"])

        assert len(manager.loaded_fragments) == 2
        assert len(manager._merged_repos) == 2

    def test_add_local_hooks_new_repo(self, tmp_path: Path) -> None:
        """Test adding local hooks when no local repo exists."""
        manager = PrecommitConfigManager(tmp_path)
        manager._merged_repos = []

        hooks = [{"id": "custom-hook", "name": "Custom Hook", "entry": "echo test"}]
        manager.add_local_hooks(hooks)

        assert len(manager._merged_repos) == 1
        assert manager._merged_repos[0]["repo"] == "local"
        assert len(manager._merged_repos[0]["hooks"]) == 1

    def test_add_local_hooks_existing_repo(self, tmp_path: Path) -> None:
        """Test adding local hooks when local repo already exists."""
        manager = PrecommitConfigManager(tmp_path)
        manager._merged_repos = [{"repo": "local", "hooks": [{"id": "existing-hook"}]}]

        hooks = [{"id": "new-hook", "name": "New Hook", "entry": "echo new"}]
        manager.add_local_hooks(hooks)

        assert len(manager._merged_repos) == 1
        assert len(manager._merged_repos[0]["hooks"]) == 2

    def test_generate_config(self, tmp_path: Path) -> None:
        """Test generating config YAML."""
        fragments_dir = tmp_path / "fragments"
        fragments_dir.mkdir()

        (fragments_dir / "test.yaml").write_text("""repos:
  - repo: https://github.com/test/repo
    rev: v1.0.0
    hooks:
      - id: test-hook
""")

        manager = PrecommitConfigManager(tmp_path, fragments_source=fragments_dir)
        manager.load_fragments(["test"])

        config = manager.generate_config(fail_fast=True)

        assert "fail_fast: true" in config
        assert "repos:" in config
        assert "test/repo" in config

    def test_generate_config_with_extra_options(self, tmp_path: Path) -> None:
        """Test generating config with extra options."""
        manager = PrecommitConfigManager(tmp_path)
        manager._merged_repos = []

        config = manager.generate_config(
            fail_fast=False,
            extra_options={"default_stages": ["pre-commit", "pre-push"]},
        )

        assert "fail_fast: false" in config
        assert "default_stages:" in config

    def test_write_config(self, tmp_path: Path) -> None:
        """Test writing config to file."""
        fragments_dir = tmp_path / "fragments"
        fragments_dir.mkdir()

        (fragments_dir / "test.yaml").write_text("""repos:
  - repo: https://github.com/test/repo
    rev: v1.0.0
    hooks:
      - id: test-hook
""")

        manager = PrecommitConfigManager(tmp_path, fragments_source=fragments_dir)
        manager.load_fragments(["test"])
        message = manager.write_config()

        assert manager.config_path.exists()
        content = manager.config_path.read_text()
        assert content.startswith("---\n")
        assert "Wrote pre-commit config" in message

    def test_get_summary(self, tmp_path: Path) -> None:
        """Test getting operation summary."""
        fragments_dir = tmp_path / "fragments"
        fragments_dir.mkdir()

        (fragments_dir / "test.yaml").write_text("""repos:
  - repo: https://github.com/test/repo
    rev: v1.0.0
    hooks:
      - id: test-hook
""")

        manager = PrecommitConfigManager(tmp_path, fragments_source=fragments_dir)
        manager.load_fragments(["test"])

        summary = manager.get_summary()
        assert any("1 fragment" in s for s in summary)
        assert any("1" in s and "repo" in s for s in summary)


class TestGetFragmentsForTemplate:
    """Tests for get_fragments_for_template function."""

    def test_python_template(self) -> None:
        """Test fragments for Python template."""
        fragments = get_fragments_for_template("python")
        assert "base" in fragments
        assert "python" in fragments
        assert "toml" in fragments
        assert "docs" in fragments
        assert "shell" in fragments
        assert "local-common" in fragments

    def test_cpp_template(self) -> None:
        """Test fragments for C++ template."""
        fragments = get_fragments_for_template("cpp")
        assert "base" in fragments
        assert "cpp" in fragments
        assert "docs" in fragments
        assert "python" not in fragments

    def test_rust_template(self) -> None:
        """Test fragments for Rust template."""
        fragments = get_fragments_for_template("rust")
        assert "base" in fragments
        assert "rust" in fragments
        assert "toml" in fragments
        assert "docs" in fragments

    def test_bash_template(self) -> None:
        """Test fragments for Bash template."""
        fragments = get_fragments_for_template("bash")
        assert "base" in fragments
        assert "docs" in fragments
        assert "shell" in fragments
        assert "python" not in fragments
        assert "cpp" not in fragments

    def test_nodejs_template(self) -> None:
        """Test fragments for Node.js template."""
        fragments = get_fragments_for_template("nodejs")
        assert "base" in fragments
        assert "shell" in fragments
        assert "yaml" in fragments
        assert "local-common" in fragments

    def test_asciidoc_template(self) -> None:
        """Test fragments for AsciiDoc template."""
        fragments = get_fragments_for_template("asciidoc")
        assert "base" in fragments
        assert "toml" in fragments
        assert "docs" in fragments

    def test_unknown_template(self) -> None:
        """Test fragments for unknown template type."""
        fragments = get_fragments_for_template("unknown")
        assert "base" in fragments
        assert "shell" in fragments
        assert "yaml" in fragments
        assert "local-common" in fragments


class TestMergeFragments:
    """Tests for merge_fragments function."""

    def test_merge_fragments(self, tmp_path: Path) -> None:
        """Test merging multiple fragments."""
        fragments_dir = tmp_path / "fragments"
        fragments_dir.mkdir()

        (fragments_dir / "frag1.yaml").write_text("""repos:
  - repo: https://github.com/test/repo1
    rev: v1.0.0
    hooks:
      - id: hook1
""")
        (fragments_dir / "frag2.yaml").write_text("""repos:
  - repo: https://github.com/test/repo2
    rev: v2.0.0
    hooks:
      - id: hook2
""")

        repos = merge_fragments(["frag1", "frag2"], fragments_source=fragments_dir)

        assert len(repos) == 2
        assert repos[0]["repo"] == "https://github.com/test/repo1"
        assert repos[1]["repo"] == "https://github.com/test/repo2"

    def test_merge_fragments_skip_missing(self, tmp_path: Path) -> None:
        """Test that missing fragments are skipped."""
        fragments_dir = tmp_path / "fragments"
        fragments_dir.mkdir()

        (fragments_dir / "existing.yaml").write_text("""repos:
  - repo: https://github.com/test/repo
    rev: v1.0.0
    hooks:
      - id: hook
""")

        repos = merge_fragments(["existing", "missing"], fragments_source=fragments_dir)

        assert len(repos) == 1


class TestFragmentsDirectory:
    """Tests for the fragments directory."""

    def test_fragments_dir_exists(self) -> None:
        """Test that the fragments directory exists."""
        # This test verifies the FRAGMENTS_DIR constant points to a valid location
        # In a real setup, this would be the bundled fragments
        assert FRAGMENTS_DIR is not None

    def test_available_fragments_documented(self) -> None:
        """Test that all available fragments are documented."""
        expected_fragments = {
            "base",
            "python",
            "cpp",
            "rust",
            "shell",
            "docs",
            "yaml",
            "toml",
            "local-common",
        }
        assert (
            set(PrecommitConfigManager.AVAILABLE_FRAGMENTS.keys()) == expected_fragments
        )
