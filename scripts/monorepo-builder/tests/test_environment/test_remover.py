"""Tests for the environment remover module."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from monorepo_builder.core.models import (
    EnvironmentMetadata,
    EnvironmentToolInfo,
    MonorepoMetadata,
    ProjectMetadata,
)
from monorepo_builder.environment.remover import (
    EnvironmentRemover,
    RemovalResult,
)


# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def remover() -> EnvironmentRemover:
    """Create an EnvironmentRemover instance."""
    return EnvironmentRemover()


@pytest.fixture
def temp_monorepo(tmp_path: Path) -> Path:
    """Create a temporary monorepo directory."""
    monorepo_dir = tmp_path / "test-monorepo"
    monorepo_dir.mkdir()
    return monorepo_dir


@pytest.fixture
def sample_metadata() -> MonorepoMetadata:
    """Create sample monorepo metadata with multiple projects."""
    return MonorepoMetadata(
        version="1.0",
        name="test-monorepo",
        created_with="cookiecutters-monorepo-builder",
        created_at=datetime.now(),
        projects={
            "lib-core": ProjectMetadata(
                template="simple-python-1",
                path="lib-core",
                dependencies=[],
                environment=EnvironmentToolInfo(
                    tools=["spack"],
                    spack_specs=["python@3.12"],
                    mise_tools={},
                    mamba_packages=[],
                ),
            ),
            "lib-cpp": ProjectMetadata(
                template="simple-cpp23",
                path="lib-cpp",
                dependencies=[],
                environment=EnvironmentToolInfo(
                    tools=["spack"],
                    spack_specs=["gcc@15", "cmake@3.31"],
                    mise_tools={},
                    mamba_packages=[],
                ),
            ),
            "app-frontend": ProjectMetadata(
                template="slidev-presentation",
                path="app-frontend",
                dependencies=[],
                environment=EnvironmentToolInfo(
                    tools=["mise"],
                    spack_specs=[],
                    mise_tools={"node": "22", "pnpm": "latest"},
                    mamba_packages=[],
                ),
            ),
        },
        environment=EnvironmentMetadata(
            python_version="3.12",
            use_spack=True,
            use_mise=True,
        ),
    )


# =============================================================================
# RemovalResult Tests
# =============================================================================


class TestRemovalResult:
    """Tests for RemovalResult dataclass."""

    def test_default_values(self) -> None:
        """Test default values for RemovalResult."""
        result = RemovalResult(project_name="test")
        assert result.project_name == "test"
        assert result.removed_tools == ()
        assert result.deleted_spack_yaml is False
        assert result.deleted_mise_toml is False
        assert result.deleted_environment_yml is False
        assert result.errors == ()

    def test_has_errors_false(self) -> None:
        """Test has_errors when no errors."""
        result = RemovalResult(project_name="test")
        assert result.has_errors is False

    def test_has_errors_true(self) -> None:
        """Test has_errors when errors exist."""
        result = RemovalResult(
            project_name="test",
            errors=("Error 1", "Error 2"),
        )
        assert result.has_errors is True

    def test_any_files_deleted_false(self) -> None:
        """Test any_files_deleted when no files deleted."""
        result = RemovalResult(project_name="test")
        assert result.any_files_deleted is False

    def test_any_files_deleted_true_spack(self) -> None:
        """Test any_files_deleted when spack.yaml deleted."""
        result = RemovalResult(project_name="test", deleted_spack_yaml=True)
        assert result.any_files_deleted is True

    def test_any_files_deleted_true_mise(self) -> None:
        """Test any_files_deleted when mise.toml deleted."""
        result = RemovalResult(project_name="test", deleted_mise_toml=True)
        assert result.any_files_deleted is True

    def test_any_files_deleted_true_mamba(self) -> None:
        """Test any_files_deleted when environment.yml deleted."""
        result = RemovalResult(project_name="test", deleted_environment_yml=True)
        assert result.any_files_deleted is True

    def test_frozen_dataclass(self) -> None:
        """Test that RemovalResult is immutable."""
        result = RemovalResult(project_name="test")
        with pytest.raises(AttributeError):
            result.project_name = "other"  # type: ignore[misc]


# =============================================================================
# Orphan Detection Tests
# =============================================================================


class TestOrphanDetection:
    """Tests for orphan tool detection."""

    def test_check_orphaned_tools_none(
        self, remover: EnvironmentRemover, sample_metadata: MonorepoMetadata
    ) -> None:
        """Test when removing a project doesn't orphan any tools."""
        # lib-core uses spack, but lib-cpp also uses spack
        orphaned = remover.check_orphaned_tools(sample_metadata, "lib-core")
        assert orphaned == set()  # spack is still used by lib-cpp

    def test_check_orphaned_tools_mise(
        self, remover: EnvironmentRemover, sample_metadata: MonorepoMetadata
    ) -> None:
        """Test when removing a project orphans mise."""
        # app-frontend is the only project using mise
        orphaned = remover.check_orphaned_tools(sample_metadata, "app-frontend")
        assert orphaned == {"mise"}

    def test_check_orphaned_tools_nonexistent_project(
        self, remover: EnvironmentRemover, sample_metadata: MonorepoMetadata
    ) -> None:
        """Test checking orphaned tools for nonexistent project."""
        orphaned = remover.check_orphaned_tools(sample_metadata, "nonexistent")
        assert orphaned == set()

    def test_check_orphaned_tools_all_spack_projects(
        self, remover: EnvironmentRemover
    ) -> None:
        """Test when removing the last spack project orphans spack."""
        metadata = MonorepoMetadata(
            version="1.0",
            name="test-monorepo",
            created_with="cookiecutters-monorepo-builder",
            created_at=datetime.now(),
            projects={
                "only-spack": ProjectMetadata(
                    template="simple-python-1",
                    path="only-spack",
                    dependencies=[],
                    environment=EnvironmentToolInfo(
                        tools=["spack"],
                        spack_specs=["python@3.12"],
                    ),
                ),
            },
            environment=EnvironmentMetadata(),
        )

        orphaned = remover.check_orphaned_tools(metadata, "only-spack")
        assert orphaned == {"spack"}


# =============================================================================
# Tool Usage Tests
# =============================================================================


class TestToolUsage:
    """Tests for tool usage mapping."""

    def test_get_tool_usage(
        self, remover: EnvironmentRemover, sample_metadata: MonorepoMetadata
    ) -> None:
        """Test getting tool usage mapping."""
        usage = remover.get_tool_usage(sample_metadata)

        assert "spack" in usage
        assert "mise" in usage
        assert set(usage["spack"]) == {"lib-core", "lib-cpp"}
        assert usage["mise"] == ["app-frontend"]

    def test_get_tool_usage_empty(self, remover: EnvironmentRemover) -> None:
        """Test getting tool usage for empty monorepo."""
        metadata = MonorepoMetadata(
            version="1.0",
            name="empty-monorepo",
            created_with="cookiecutters-monorepo-builder",
            created_at=datetime.now(),
            projects={},
            environment=EnvironmentMetadata(),
        )

        usage = remover.get_tool_usage(metadata)
        assert usage == {}


# =============================================================================
# Environment Removal Tests
# =============================================================================


class TestEnvironmentRemoval:
    """Tests for environment removal."""

    def test_remove_project_not_found(
        self,
        remover: EnvironmentRemover,
        temp_monorepo: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test removing a nonexistent project."""
        result = remover.remove_project_environment(
            temp_monorepo, "nonexistent", sample_metadata
        )

        assert result.project_name == "nonexistent"
        assert result.has_errors is True
        assert "not found" in result.errors[0]

    def test_remove_project_no_tools(
        self, remover: EnvironmentRemover, temp_monorepo: Path
    ) -> None:
        """Test removing a project with no environment tools."""
        metadata = MonorepoMetadata(
            version="1.0",
            name="test-monorepo",
            created_with="cookiecutters-monorepo-builder",
            created_at=datetime.now(),
            projects={
                "no-tools": ProjectMetadata(
                    template="bash",
                    path="no-tools",
                    dependencies=[],
                    environment=EnvironmentToolInfo(),
                ),
            },
            environment=EnvironmentMetadata(),
        )

        result = remover.remove_project_environment(temp_monorepo, "no-tools", metadata)

        assert result.project_name == "no-tools"
        assert result.has_errors is False
        assert result.any_files_deleted is False

    def test_remove_project_orphans_spack(
        self, remover: EnvironmentRemover, temp_monorepo: Path
    ) -> None:
        """Test removing a project that orphans spack."""
        # Create spack.yaml
        spack_yaml = temp_monorepo / "spack.yaml"
        spack_yaml.write_text("spack:\n  specs:\n    - python@3.12\n")

        metadata = MonorepoMetadata(
            version="1.0",
            name="test-monorepo",
            created_with="cookiecutters-monorepo-builder",
            created_at=datetime.now(),
            projects={
                "only-spack": ProjectMetadata(
                    template="simple-python-1",
                    path="only-spack",
                    dependencies=[],
                    environment=EnvironmentToolInfo(
                        tools=["spack"],
                        spack_specs=["python@3.12"],
                    ),
                ),
            },
            environment=EnvironmentMetadata(),
        )

        result = remover.remove_project_environment(
            temp_monorepo, "only-spack", metadata
        )

        assert result.project_name == "only-spack"
        assert result.has_errors is False
        assert result.deleted_spack_yaml is True
        assert "spack" in result.removed_tools
        assert not spack_yaml.exists()

    def test_remove_project_orphans_mise(
        self, remover: EnvironmentRemover, temp_monorepo: Path
    ) -> None:
        """Test removing a project that orphans mise."""
        # Create mise.toml
        mise_toml = temp_monorepo / "mise.toml"
        mise_toml.write_text("[tools]\nnode = '22'\n")

        metadata = MonorepoMetadata(
            version="1.0",
            name="test-monorepo",
            created_with="cookiecutters-monorepo-builder",
            created_at=datetime.now(),
            projects={
                "only-mise": ProjectMetadata(
                    template="slidev-presentation",
                    path="only-mise",
                    dependencies=[],
                    environment=EnvironmentToolInfo(
                        tools=["mise"],
                        mise_tools={"node": "22"},
                    ),
                ),
            },
            environment=EnvironmentMetadata(),
        )

        result = remover.remove_project_environment(
            temp_monorepo, "only-mise", metadata
        )

        assert result.project_name == "only-mise"
        assert result.has_errors is False
        assert result.deleted_mise_toml is True
        assert "mise" in result.removed_tools
        assert not mise_toml.exists()

    def test_remove_project_orphans_hidden_mise(
        self, remover: EnvironmentRemover, temp_monorepo: Path
    ) -> None:
        """Test removing a project that orphans .mise.toml (hidden)."""
        # Create .mise.toml (hidden)
        mise_hidden = temp_monorepo / ".mise.toml"
        mise_hidden.write_text("[tools]\nnode = '22'\n")

        metadata = MonorepoMetadata(
            version="1.0",
            name="test-monorepo",
            created_with="cookiecutters-monorepo-builder",
            created_at=datetime.now(),
            projects={
                "only-mise": ProjectMetadata(
                    template="slidev-presentation",
                    path="only-mise",
                    dependencies=[],
                    environment=EnvironmentToolInfo(
                        tools=["mise"],
                        mise_tools={"node": "22"},
                    ),
                ),
            },
            environment=EnvironmentMetadata(),
        )

        result = remover.remove_project_environment(
            temp_monorepo, "only-mise", metadata
        )

        assert result.deleted_mise_toml is True
        assert not mise_hidden.exists()

    def test_remove_project_orphans_mamba(
        self, remover: EnvironmentRemover, temp_monorepo: Path
    ) -> None:
        """Test removing a project that orphans mamba."""
        # Create environment.yml
        env_yml = temp_monorepo / "environment.yml"
        env_yml.write_text("name: test\ndependencies:\n  - python=3.12\n")

        metadata = MonorepoMetadata(
            version="1.0",
            name="test-monorepo",
            created_with="cookiecutters-monorepo-builder",
            created_at=datetime.now(),
            projects={
                "only-mamba": ProjectMetadata(
                    template="data-science",
                    path="only-mamba",
                    dependencies=[],
                    environment=EnvironmentToolInfo(
                        tools=["mamba"],
                        mamba_packages=["python=3.12"],
                    ),
                ),
            },
            environment=EnvironmentMetadata(),
        )

        result = remover.remove_project_environment(
            temp_monorepo, "only-mamba", metadata
        )

        assert result.project_name == "only-mamba"
        assert result.has_errors is False
        assert result.deleted_environment_yml is True
        assert "mamba" in result.removed_tools
        assert not env_yml.exists()

    def test_remove_project_no_orphans(
        self,
        remover: EnvironmentRemover,
        temp_monorepo: Path,
        sample_metadata: MonorepoMetadata,
    ) -> None:
        """Test removing a project when tools are still used by others."""
        # Create spack.yaml
        spack_yaml = temp_monorepo / "spack.yaml"
        spack_yaml.write_text("spack:\n  specs:\n    - python@3.12\n")

        # lib-core uses spack, but lib-cpp also uses spack
        result = remover.remove_project_environment(
            temp_monorepo, "lib-core", sample_metadata
        )

        assert result.project_name == "lib-core"
        assert result.has_errors is False
        assert result.deleted_spack_yaml is False  # Still used by lib-cpp
        assert result.removed_tools == ()
        assert spack_yaml.exists()  # File should still exist

    def test_remove_project_file_not_exists(
        self, remover: EnvironmentRemover, temp_monorepo: Path
    ) -> None:
        """Test removing when config file doesn't exist."""
        # Don't create spack.yaml
        metadata = MonorepoMetadata(
            version="1.0",
            name="test-monorepo",
            created_with="cookiecutters-monorepo-builder",
            created_at=datetime.now(),
            projects={
                "only-spack": ProjectMetadata(
                    template="simple-python-1",
                    path="only-spack",
                    dependencies=[],
                    environment=EnvironmentToolInfo(
                        tools=["spack"],
                        spack_specs=["python@3.12"],
                    ),
                ),
            },
            environment=EnvironmentMetadata(),
        )

        result = remover.remove_project_environment(
            temp_monorepo, "only-spack", metadata
        )

        # Should not error, just report nothing deleted
        assert result.has_errors is False
        assert result.deleted_spack_yaml is False


# =============================================================================
# Multiple Tools Tests
# =============================================================================


class TestMultipleToolsRemoval:
    """Tests for removing projects with multiple tools."""

    def test_remove_project_multiple_tools(
        self, remover: EnvironmentRemover, temp_monorepo: Path
    ) -> None:
        """Test removing a project with multiple tools."""
        # Create all config files
        (temp_monorepo / "spack.yaml").write_text("spack:\n  specs: []\n")
        (temp_monorepo / "mise.toml").write_text("[tools]\n")
        (temp_monorepo / "environment.yml").write_text("name: test\n")

        metadata = MonorepoMetadata(
            version="1.0",
            name="test-monorepo",
            created_with="cookiecutters-monorepo-builder",
            created_at=datetime.now(),
            projects={
                "multi-tool": ProjectMetadata(
                    template="complex",
                    path="multi-tool",
                    dependencies=[],
                    environment=EnvironmentToolInfo(
                        tools=["spack", "mise", "mamba"],
                    ),
                ),
            },
            environment=EnvironmentMetadata(),
        )

        result = remover.remove_project_environment(
            temp_monorepo, "multi-tool", metadata
        )

        assert result.has_errors is False
        assert result.deleted_spack_yaml is True
        assert result.deleted_mise_toml is True
        assert result.deleted_environment_yml is True
        assert set(result.removed_tools) == {"spack", "mise", "mamba"}

    def test_remove_project_partial_orphan(
        self, remover: EnvironmentRemover, temp_monorepo: Path
    ) -> None:
        """Test removing a project that orphans only some tools."""
        # Create all config files
        (temp_monorepo / "spack.yaml").write_text("spack:\n  specs: []\n")
        (temp_monorepo / "mise.toml").write_text("[tools]\n")

        metadata = MonorepoMetadata(
            version="1.0",
            name="test-monorepo",
            created_with="cookiecutters-monorepo-builder",
            created_at=datetime.now(),
            projects={
                "uses-both": ProjectMetadata(
                    template="complex",
                    path="uses-both",
                    dependencies=[],
                    environment=EnvironmentToolInfo(
                        tools=["spack", "mise"],
                    ),
                ),
                "uses-spack": ProjectMetadata(
                    template="simple-python-1",
                    path="uses-spack",
                    dependencies=[],
                    environment=EnvironmentToolInfo(
                        tools=["spack"],
                    ),
                ),
            },
            environment=EnvironmentMetadata(),
        )

        # Remove uses-both: spack still used by uses-spack, but mise is orphaned
        result = remover.remove_project_environment(
            temp_monorepo, "uses-both", metadata
        )

        assert result.has_errors is False
        assert result.deleted_spack_yaml is False  # Still used
        assert result.deleted_mise_toml is True  # Orphaned
        assert result.removed_tools == ("mise",)
        assert (temp_monorepo / "spack.yaml").exists()
        assert not (temp_monorepo / "mise.toml").exists()
