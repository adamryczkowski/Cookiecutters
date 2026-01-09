"""Tests for the root files generator."""

from __future__ import annotations

from pathlib import Path

import pytest

from monorepo_builder.core.models import (
    EnvironmentConfig,
    MonorepoConfig,
    SubprojectConfig,
)
from monorepo_builder.output.root_files import GeneratedFiles, RootFileGenerator


@pytest.fixture
def generator() -> RootFileGenerator:
    """Create a RootFileGenerator instance."""
    return RootFileGenerator()


@pytest.fixture
def sample_config(tmp_path: Path) -> MonorepoConfig:
    """Create a sample MonorepoConfig for testing."""
    return MonorepoConfig(
        name="test-monorepo",
        path=tmp_path,
        subprojects=[
            SubprojectConfig(
                name="lib-core",
                template="simple-python-1",
                path=Path("lib-core"),
            ),
            SubprojectConfig(
                name="app-main",
                template="mcp-server-python",
                path=Path("app-main"),
                dependencies=["lib-core"],
            ),
        ],
        environment=EnvironmentConfig(
            python_version="3.12",
            use_mise=True,
        ),
    )


class TestGeneratedFiles:
    """Tests for GeneratedFiles dataclass."""

    def test_generated_files_creation(self, tmp_path: Path) -> None:
        """Test that GeneratedFiles can be created."""
        files = GeneratedFiles(
            justfile=tmp_path / "justfile",
            pre_commit_config=tmp_path / ".pre-commit-config.yaml",
            gitignore=tmp_path / ".gitignore",
            editorconfig=tmp_path / ".editorconfig",
            monorepo_yaml=tmp_path / ".monorepo.yaml",
            common_just=tmp_path / "scripts" / "common.just",
            readme=tmp_path / "README.md",
        )

        assert files.justfile == tmp_path / "justfile"
        assert files.pre_commit_config == tmp_path / ".pre-commit-config.yaml"
        assert files.gitignore == tmp_path / ".gitignore"
        assert files.editorconfig == tmp_path / ".editorconfig"
        assert files.monorepo_yaml == tmp_path / ".monorepo.yaml"
        assert files.common_just == tmp_path / "scripts" / "common.just"
        assert files.readme == tmp_path / "README.md"


class TestRootFileGenerator:
    """Tests for RootFileGenerator."""

    def test_generate_all_creates_all_files(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that generate_all creates all expected files."""
        files = generator.generate_all(sample_config, tmp_path)

        assert files.justfile.exists()
        assert files.pre_commit_config.exists()
        assert files.gitignore.exists()
        assert files.editorconfig.exists()
        assert files.monorepo_yaml.exists()
        assert files.common_just.exists()
        assert files.readme.exists()

    def test_generate_all_returns_correct_paths(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that generate_all returns correct file paths."""
        files = generator.generate_all(sample_config, tmp_path)

        assert files.justfile == tmp_path / "justfile"
        assert files.pre_commit_config == tmp_path / ".pre-commit-config.yaml"
        assert files.gitignore == tmp_path / ".gitignore"
        assert files.editorconfig == tmp_path / ".editorconfig"
        assert files.monorepo_yaml == tmp_path / ".monorepo.yaml"
        assert files.common_just == tmp_path / "scripts" / "common.just"
        assert files.readme == tmp_path / "README.md"

    def test_generate_all_creates_output_directory(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that generate_all creates output directory if needed."""
        output_dir = tmp_path / "new-monorepo"
        config = MonorepoConfig(
            name=sample_config.name,
            path=output_dir,
            subprojects=sample_config.subprojects,
            environment=sample_config.environment,
        )

        generator.generate_all(config, output_dir)

        assert output_dir.exists()


class TestJustfileGeneration:
    """Tests for justfile generation."""

    def test_justfile_includes_shell_setting(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that justfile includes shell setting."""
        files = generator.generate_all(sample_config, tmp_path)
        content = files.justfile.read_text(encoding="utf-8")

        assert 'set shell := ["bash", "-euo", "pipefail", "-c"]' in content

    def test_justfile_includes_import(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that justfile includes import statement."""
        files = generator.generate_all(sample_config, tmp_path)
        content = files.justfile.read_text(encoding="utf-8")

        assert "import 'scripts/common.just'" in content

    def test_justfile_includes_modules(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that justfile includes module declarations."""
        files = generator.generate_all(sample_config, tmp_path)
        content = files.justfile.read_text(encoding="utf-8")

        assert "mod lib-core" in content
        assert "mod app-main" in content

    def test_justfile_includes_recipes(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that justfile includes common recipes."""
        files = generator.generate_all(sample_config, tmp_path)
        content = files.justfile.read_text(encoding="utf-8")

        assert "setup:" in content
        assert "test:" in content
        assert "format:" in content
        assert "validate:" in content
        assert "clean:" in content


class TestPreCommitConfigGeneration:
    """Tests for pre-commit config generation."""

    def test_pre_commit_config_is_valid_yaml(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that pre-commit config is valid YAML."""
        import yaml

        files = generator.generate_all(sample_config, tmp_path)
        content = files.pre_commit_config.read_text(encoding="utf-8")

        # Should not raise
        data = yaml.safe_load(content)
        assert "repos" in data

    def test_pre_commit_config_includes_pre_commit_hooks(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that pre-commit config includes pre-commit-hooks repo."""
        import yaml

        files = generator.generate_all(sample_config, tmp_path)
        content = files.pre_commit_config.read_text(encoding="utf-8")
        data = yaml.safe_load(content)

        repos = [r["repo"] for r in data["repos"]]
        assert "https://github.com/pre-commit/pre-commit-hooks" in repos

    def test_pre_commit_config_includes_ruff(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that pre-commit config includes ruff repo."""
        import yaml

        files = generator.generate_all(sample_config, tmp_path)
        content = files.pre_commit_config.read_text(encoding="utf-8")
        data = yaml.safe_load(content)

        repos = [r["repo"] for r in data["repos"]]
        assert "https://github.com/astral-sh/ruff-pre-commit" in repos


class TestGitignoreGeneration:
    """Tests for .gitignore generation."""

    def test_gitignore_includes_common_patterns(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that .gitignore includes common patterns."""
        files = generator.generate_all(sample_config, tmp_path)
        content = files.gitignore.read_text(encoding="utf-8")

        assert ".vscode/" in content
        assert ".idea/" in content
        assert ".DS_Store" in content


class TestEditorconfigGeneration:
    """Tests for .editorconfig generation."""

    def test_editorconfig_includes_root_setting(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that .editorconfig includes root = true."""
        files = generator.generate_all(sample_config, tmp_path)
        content = files.editorconfig.read_text(encoding="utf-8")

        assert "root = true" in content

    def test_editorconfig_includes_python_settings(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that .editorconfig includes Python settings."""
        files = generator.generate_all(sample_config, tmp_path)
        content = files.editorconfig.read_text(encoding="utf-8")

        assert "[*.{py,pyi}]" in content

    def test_editorconfig_includes_justfile_settings(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that .editorconfig includes justfile settings."""
        files = generator.generate_all(sample_config, tmp_path)
        content = files.editorconfig.read_text(encoding="utf-8")

        assert "[justfile]" in content
        assert "[*.just]" in content


class TestMonorepoYamlGeneration:
    """Tests for .monorepo.yaml generation."""

    def test_monorepo_yaml_is_valid_yaml(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that .monorepo.yaml is valid YAML."""
        import yaml

        files = generator.generate_all(sample_config, tmp_path)
        content = files.monorepo_yaml.read_text(encoding="utf-8")

        # Should not raise
        data = yaml.safe_load(content)
        assert "name" in data
        assert "projects" in data

    def test_monorepo_yaml_includes_projects(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that .monorepo.yaml includes all projects."""
        import yaml

        files = generator.generate_all(sample_config, tmp_path)
        content = files.monorepo_yaml.read_text(encoding="utf-8")
        data = yaml.safe_load(content)

        assert "lib-core" in data["projects"]
        assert "app-main" in data["projects"]


class TestUpdateJustfileModules:
    """Tests for update_justfile_modules method."""

    def test_update_justfile_modules_adds_missing(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that update_justfile_modules adds missing modules."""
        # Create a justfile with only one module
        justfile_path = tmp_path / "justfile"
        justfile_path.write_text("mod lib-core\n", encoding="utf-8")

        generator.update_justfile_modules(sample_config, justfile_path)

        content = justfile_path.read_text(encoding="utf-8")
        assert "mod lib-core" in content
        assert "mod app-main" in content

    def test_update_justfile_modules_removes_extra(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that update_justfile_modules removes extra modules."""
        # Create a justfile with an extra module
        justfile_path = tmp_path / "justfile"
        justfile_path.write_text(
            "mod lib-core\nmod app-main\nmod extra-module\n", encoding="utf-8"
        )

        generator.update_justfile_modules(sample_config, justfile_path)

        content = justfile_path.read_text(encoding="utf-8")
        assert "mod lib-core" in content
        assert "mod app-main" in content
        assert "mod extra-module" not in content


class TestAddSubprojectToRoot:
    """Tests for add_subproject_to_root method."""

    def test_add_subproject_updates_justfile(
        self,
        generator: RootFileGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that add_subproject_to_root updates the justfile."""
        # First generate all files
        generator.generate_all(sample_config, tmp_path)

        # Create updated config with new subproject
        new_subprojects = list(sample_config.subprojects) + [
            SubprojectConfig(
                name="new-project",
                template="simple-python-1",
                path=Path("new-project"),
            )
        ]
        updated_config = MonorepoConfig(
            name=sample_config.name,
            path=tmp_path,
            subprojects=new_subprojects,
            environment=sample_config.environment,
        )

        generator.add_subproject_to_root(updated_config, "new-project", tmp_path)

        justfile_content = (tmp_path / "justfile").read_text(encoding="utf-8")
        assert "mod new-project" in justfile_content
