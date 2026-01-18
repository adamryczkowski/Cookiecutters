"""Tests for NonInteractiveCommands class."""

from __future__ import annotations

from pathlib import Path

import pytest
from monorepo_builder.core.exceptions import InvalidConfigurationError
from monorepo_builder.noninteractive import (
    BuildMonorepoResult,
    MonorepoFileConfig,
    NonInteractiveCommands,
    SubprojectFileConfig,
)


class TestNonInteractiveCommands:
    """Tests for the NonInteractiveCommands class."""

    def test_init_monorepo_creates_directory(self, tmp_path: Path) -> None:
        """Should create the monorepo directory."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        result = commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        assert result == output_dir
        assert output_dir.exists()

    def test_init_monorepo_creates_metadata_file(self, tmp_path: Path) -> None:
        """Should create .monorepo.yaml file."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        commands.init_monorepo(
            directory=output_dir,
            name="test-monorepo",
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        metadata_path = output_dir / ".monorepo.yaml"
        assert metadata_path.exists()

        content = metadata_path.read_text()
        assert "test-monorepo" in content
        assert "python_version" in content

    def test_init_monorepo_creates_justfile(self, tmp_path: Path) -> None:
        """Should create justfile."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        assert (output_dir / "justfile").exists()

    def test_init_monorepo_creates_pre_commit_config(self, tmp_path: Path) -> None:
        """Should create .pre-commit-config.yaml."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        assert (output_dir / ".pre-commit-config.yaml").exists()

    def test_init_monorepo_creates_gitignore(self, tmp_path: Path) -> None:
        """Should create .gitignore."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        assert (output_dir / ".gitignore").exists()

    def test_init_monorepo_creates_editorconfig(self, tmp_path: Path) -> None:
        """Should create .editorconfig."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        assert (output_dir / ".editorconfig").exists()

    def test_init_monorepo_creates_readme(self, tmp_path: Path) -> None:
        """Should create README.md."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        assert (output_dir / "README.md").exists()

    def test_init_monorepo_creates_common_just(self, tmp_path: Path) -> None:
        """Should create scripts/common.just."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        assert (output_dir / "scripts" / "common.just").exists()

    def test_init_monorepo_uses_directory_name_as_default(self, tmp_path: Path) -> None:
        """Should use directory name as monorepo name when name is None."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "my-awesome-project"

        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        content = (output_dir / ".monorepo.yaml").read_text()
        assert "my-awesome-project" in content

    def test_init_monorepo_normalizes_name(self, tmp_path: Path) -> None:
        """Should normalize name to lowercase with hyphens."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "test-dir"

        commands.init_monorepo(
            directory=output_dir,
            name="My Cool Project",
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        content = (output_dir / ".monorepo.yaml").read_text()
        assert "my-cool-project" in content

    def test_init_monorepo_fails_if_exists(self, tmp_path: Path) -> None:
        """Should raise error if directory exists and force is False."""
        commands = NonInteractiveCommands()
        existing_dir = tmp_path / "existing"
        existing_dir.mkdir()

        with pytest.raises(InvalidConfigurationError) as exc_info:
            commands.init_monorepo(
                directory=existing_dir,
                name=None,
                python_version="3.12",
                use_spack=False,
                use_mise=True,
                templates_dir=None,
                force=False,
            )

        assert "exists" in exc_info.value.message.lower()

    def test_init_monorepo_overwrites_with_force(self, tmp_path: Path) -> None:
        """Should overwrite existing directory when force is True."""
        commands = NonInteractiveCommands()
        existing_dir = tmp_path / "existing"
        existing_dir.mkdir()
        (existing_dir / "old-file.txt").write_text("old content")

        commands.init_monorepo(
            directory=existing_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=True,
        )

        assert existing_dir.exists()
        assert (existing_dir / ".monorepo.yaml").exists()
        assert not (existing_dir / "old-file.txt").exists()

    def test_init_monorepo_sets_python_version(self, tmp_path: Path) -> None:
        """Should set the specified Python version in metadata."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.13",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        content = (output_dir / ".monorepo.yaml").read_text()
        assert "3.13" in content

    def test_init_monorepo_sets_use_spack(self, tmp_path: Path) -> None:
        """Should set use_spack in metadata."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=True,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        content = (output_dir / ".monorepo.yaml").read_text()
        assert "use_spack: true" in content

    def test_init_monorepo_sets_use_mise(self, tmp_path: Path) -> None:
        """Should set use_mise in metadata."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=False,
            templates_dir=None,
            force=False,
        )

        content = (output_dir / ".monorepo.yaml").read_text()
        assert "use_mise: false" in content

    def test_init_monorepo_stores_template_source(self, tmp_path: Path) -> None:
        """Should store template_source when templates_dir is provided."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"
        templates_dir = tmp_path / "templates"
        templates_dir.mkdir()

        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=templates_dir,
            force=False,
        )

        content = (output_dir / ".monorepo.yaml").read_text()
        assert "template_source" in content
        assert str(templates_dir) in content

    def test_init_monorepo_fails_with_invalid_name(self, tmp_path: Path) -> None:
        """Should raise error if name doesn't start with a letter."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "123-invalid"

        with pytest.raises(InvalidConfigurationError) as exc_info:
            commands.init_monorepo(
                directory=output_dir,
                name=None,  # Will use directory name "123-invalid"
                python_version="3.12",
                use_spack=False,
                use_mise=True,
                templates_dir=None,
                force=False,
            )

        assert "start with a letter" in exc_info.value.message.lower()

    def test_init_monorepo_creates_parent_directories(self, tmp_path: Path) -> None:
        """Should create parent directories if they don't exist."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "parent" / "child" / "new-monorepo"

        commands.init_monorepo(
            directory=output_dir,
            name=None,
            python_version="3.12",
            use_spack=False,
            use_mise=True,
            templates_dir=None,
            force=False,
        )

        assert output_dir.exists()
        assert (output_dir / ".monorepo.yaml").exists()


class TestBuildMonorepo:
    """Tests for the build_monorepo method."""

    def test_build_monorepo_dry_run_returns_success(self, tmp_path: Path) -> None:
        """Dry run should return success without creating files."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        config = MonorepoFileConfig(
            name="test-monorepo",
            output_directory=output_dir,
            subprojects=[
                SubprojectFileConfig(template="simple-python-1", name="lib-a"),
                SubprojectFileConfig(
                    template="simple-python-1", name="lib-b", dependencies=["lib-a"]
                ),
            ],
        )

        result = commands.build_monorepo(
            config=config,
            output_dir=None,
            templates_dir=None,
            force=False,
            dry_run=True,
        )

        assert result.success is True
        assert result.monorepo_path == output_dir
        assert len(result.subprojects_created) == 2
        assert "lib-a" in result.subprojects_created
        assert "lib-b" in result.subprojects_created
        # Directory should NOT be created in dry run
        assert not output_dir.exists()

    def test_build_monorepo_dry_run_respects_build_order(self, tmp_path: Path) -> None:
        """Dry run should show subprojects in dependency order."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        config = MonorepoFileConfig(
            name="test-monorepo",
            output_directory=output_dir,
            subprojects=[
                SubprojectFileConfig(
                    template="simple-python-1", name="app", dependencies=["lib-a", "lib-b"]
                ),
                SubprojectFileConfig(
                    template="simple-python-1", name="lib-b", dependencies=["lib-a"]
                ),
                SubprojectFileConfig(template="simple-python-1", name="lib-a"),
            ],
        )

        result = commands.build_monorepo(
            config=config,
            output_dir=None,
            templates_dir=None,
            force=False,
            dry_run=True,
        )

        assert result.success is True
        # lib-a should come before lib-b, and both before app
        assert result.subprojects_created.index("lib-a") < result.subprojects_created.index("lib-b")
        assert result.subprojects_created.index("lib-b") < result.subprojects_created.index("app")

    def test_build_monorepo_validates_circular_dependencies(self, tmp_path: Path) -> None:
        """Should fail validation for circular dependencies."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        config = MonorepoFileConfig(
            name="test-monorepo",
            output_directory=output_dir,
            subprojects=[
                SubprojectFileConfig(
                    template="simple-python-1", name="lib-a", dependencies=["lib-b"]
                ),
                SubprojectFileConfig(
                    template="simple-python-1", name="lib-b", dependencies=["lib-a"]
                ),
            ],
        )

        result = commands.build_monorepo(
            config=config,
            output_dir=None,
            templates_dir=None,
            force=False,
            dry_run=False,
        )

        assert result.success is False
        assert len(result.errors) > 0
        assert any("circular" in error.lower() for error in result.errors)

    def test_build_monorepo_uses_output_override(self, tmp_path: Path) -> None:
        """Should use output_dir parameter over config value."""
        commands = NonInteractiveCommands()
        config_output = tmp_path / "config-output"
        override_output = tmp_path / "override-output"

        config = MonorepoFileConfig(
            name="test-monorepo",
            output_directory=config_output,
            subprojects=[],
        )

        result = commands.build_monorepo(
            config=config,
            output_dir=override_output,
            templates_dir=None,
            force=False,
            dry_run=True,
        )

        assert result.monorepo_path == override_output

    def test_build_monorepo_result_dataclass(self) -> None:
        """BuildMonorepoResult should have correct default values."""
        result = BuildMonorepoResult(success=True)

        assert result.success is True
        assert result.monorepo_path is None
        assert result.subprojects_created == []
        assert result.subprojects_failed == []
        assert result.errors == []

    def test_build_monorepo_empty_subprojects_dry_run(self, tmp_path: Path) -> None:
        """Should handle empty subprojects list in dry run."""
        commands = NonInteractiveCommands()
        output_dir = tmp_path / "new-monorepo"

        config = MonorepoFileConfig(
            name="test-monorepo",
            output_directory=output_dir,
            subprojects=[],
        )

        result = commands.build_monorepo(
            config=config,
            output_dir=None,
            templates_dir=None,
            force=False,
            dry_run=True,
        )

        assert result.success is True
        assert result.subprojects_created == []
