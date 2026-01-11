"""Tests for the environment config generator module."""

from __future__ import annotations

from pathlib import Path

import pytest

from monorepo_builder.core.models import (
    EnvironmentMetadata,
    EnvironmentToolInfo,
    MonorepoMetadata,
    ProjectMetadata,
)
from monorepo_builder.environment.config_generator import (
    EnvironmentCompatibilityChecker,
    EnvironmentConfigGenerator,
    EnvironmentToolConflict,
)


# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def generator() -> EnvironmentConfigGenerator:
    """Create an EnvironmentConfigGenerator instance."""
    return EnvironmentConfigGenerator()


@pytest.fixture
def checker() -> EnvironmentCompatibilityChecker:
    """Create an EnvironmentCompatibilityChecker instance."""
    return EnvironmentCompatibilityChecker()


@pytest.fixture
def temp_monorepo(tmp_path: Path) -> Path:
    """Create a temporary monorepo directory."""
    monorepo_dir = tmp_path / "test-monorepo"
    monorepo_dir.mkdir()
    return monorepo_dir


@pytest.fixture
def metadata_with_mise() -> MonorepoMetadata:
    """Create metadata with a project using mise."""
    return MonorepoMetadata(
        name="test-monorepo",
        projects={
            "lib-core": ProjectMetadata(
                template="simple-python-1",
                path="lib-core",
                dependencies=[],
                environment=EnvironmentToolInfo(
                    tools=["mise"],
                    mise_tools={"python": "3.12"},
                ),
            ),
        },
        environment=EnvironmentMetadata(
            python_version="3.12",
            use_mise=True,
            use_spack=False,
        ),
    )


@pytest.fixture
def metadata_with_spack() -> MonorepoMetadata:
    """Create metadata with a project using spack."""
    return MonorepoMetadata(
        name="test-monorepo",
        projects={
            "native-lib": ProjectMetadata(
                template="simple-cpp23",
                path="native-lib",
                dependencies=[],
                environment=EnvironmentToolInfo(
                    tools=["spack"],
                    spack_specs=["gcc@15", "cmake@3.31"],
                ),
            ),
        },
        environment=EnvironmentMetadata(
            python_version="3.12",
            use_mise=False,
            use_spack=True,
        ),
    )


@pytest.fixture
def metadata_empty() -> MonorepoMetadata:
    """Create metadata with no projects."""
    return MonorepoMetadata(
        name="test-monorepo",
        projects={},
        environment=EnvironmentMetadata(
            python_version="3.12",
            use_mise=True,
            use_spack=False,
        ),
    )


# =============================================================================
# EnvironmentToolConflict Tests
# =============================================================================


class TestEnvironmentToolConflict:
    """Tests for EnvironmentToolConflict dataclass."""

    def test_creation_with_new_tools(self) -> None:
        """Test creating a conflict with new tools."""
        conflict = EnvironmentToolConflict(
            new_tools={"spack"},
            existing_tools={"mise"},
            required_actions=["Create root spack.yaml"],
        )

        assert conflict.new_tools == {"spack"}
        assert conflict.existing_tools == {"mise"}
        assert conflict.required_actions == ["Create root spack.yaml"]

    def test_has_conflicts_property(self) -> None:
        """Test has_conflicts property."""
        conflict_with = EnvironmentToolConflict(
            new_tools={"spack"},
            existing_tools={"mise"},
            required_actions=["Create root spack.yaml"],
        )
        conflict_without = EnvironmentToolConflict(
            new_tools=set(),
            existing_tools={"mise"},
            required_actions=[],
        )

        assert conflict_with.has_conflicts is True
        assert conflict_without.has_conflicts is False


# =============================================================================
# EnvironmentCompatibilityChecker Tests
# =============================================================================


class TestEnvironmentCompatibilityChecker:
    """Tests for EnvironmentCompatibilityChecker."""

    def test_check_no_new_tools(
        self,
        checker: EnvironmentCompatibilityChecker,
        temp_monorepo: Path,
        metadata_with_mise: MonorepoMetadata,
    ) -> None:
        """Test checking when new subproject uses same tools as existing."""
        new_env_info = EnvironmentToolInfo(
            tools=["mise"],
            mise_tools={"node": "22"},
        )

        result = checker.check(temp_monorepo, metadata_with_mise, new_env_info)

        assert result is None  # No conflict

    def test_check_new_spack_tool(
        self,
        checker: EnvironmentCompatibilityChecker,
        temp_monorepo: Path,
        metadata_with_mise: MonorepoMetadata,
    ) -> None:
        """Test checking when new subproject requires spack."""
        new_env_info = EnvironmentToolInfo(
            tools=["spack"],
            spack_specs=["gcc@15"],
        )

        result = checker.check(temp_monorepo, metadata_with_mise, new_env_info)

        assert result is not None
        assert "spack" in result.new_tools
        assert any("spack.yaml" in action.lower() for action in result.required_actions)

    def test_check_new_mamba_tool(
        self,
        checker: EnvironmentCompatibilityChecker,
        temp_monorepo: Path,
        metadata_with_mise: MonorepoMetadata,
    ) -> None:
        """Test checking when new subproject requires mamba."""
        new_env_info = EnvironmentToolInfo(
            tools=["mamba"],
            mamba_packages=["numpy", "pandas"],
        )

        result = checker.check(temp_monorepo, metadata_with_mise, new_env_info)

        assert result is not None
        assert "mamba" in result.new_tools
        assert any(
            "environment.yml" in action.lower() for action in result.required_actions
        )

    def test_check_new_mise_tool(
        self,
        checker: EnvironmentCompatibilityChecker,
        temp_monorepo: Path,
        metadata_with_spack: MonorepoMetadata,
    ) -> None:
        """Test checking when new subproject requires mise."""
        new_env_info = EnvironmentToolInfo(
            tools=["mise"],
            mise_tools={"node": "22"},
        )

        result = checker.check(temp_monorepo, metadata_with_spack, new_env_info)

        assert result is not None
        assert "mise" in result.new_tools
        assert any("mise.toml" in action.lower() for action in result.required_actions)

    def test_check_existing_config_file_present(
        self,
        checker: EnvironmentCompatibilityChecker,
        temp_monorepo: Path,
        metadata_with_mise: MonorepoMetadata,
    ) -> None:
        """Test that existing config files are detected."""
        # Create existing spack.yaml
        (temp_monorepo / "spack.yaml").write_text("spack:\n  specs: []\n")

        new_env_info = EnvironmentToolInfo(
            tools=["spack"],
            spack_specs=["gcc@15"],
        )

        result = checker.check(temp_monorepo, metadata_with_mise, new_env_info)

        # Should still report new tool, but no action to create spack.yaml
        assert result is not None
        assert "spack" in result.new_tools
        # The action should mention updating, not creating
        assert not any(
            "create" in action.lower() and "spack.yaml" in action.lower()
            for action in result.required_actions
        )

    def test_check_empty_env_info(
        self,
        checker: EnvironmentCompatibilityChecker,
        temp_monorepo: Path,
        metadata_with_mise: MonorepoMetadata,
    ) -> None:
        """Test checking with empty environment info."""
        new_env_info = EnvironmentToolInfo()

        result = checker.check(temp_monorepo, metadata_with_mise, new_env_info)

        assert result is None  # No conflict


# =============================================================================
# EnvironmentConfigGenerator Tests - Spack
# =============================================================================


class TestSpackConfigGeneration:
    """Tests for Spack configuration generation."""

    def test_create_spack_config(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test creating minimal spack.yaml."""
        generator.create_spack_config(temp_monorepo)

        spack_yaml = temp_monorepo / "spack.yaml"
        assert spack_yaml.exists()

        content = spack_yaml.read_text()
        assert "spack:" in content
        assert "specs:" in content

    def test_create_spack_config_does_not_overwrite(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test that existing spack.yaml is not overwritten."""
        existing_content = "# My custom spack config\nspack:\n  specs:\n    - gcc@15\n"
        spack_yaml = temp_monorepo / "spack.yaml"
        spack_yaml.write_text(existing_content)

        generator.create_spack_config(temp_monorepo)

        assert spack_yaml.read_text() == existing_content

    def test_create_spack_config_with_force(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test that force=True overwrites existing config."""
        existing_content = "# Old config"
        spack_yaml = temp_monorepo / "spack.yaml"
        spack_yaml.write_text(existing_content)

        generator.create_spack_config(temp_monorepo, force=True)

        content = spack_yaml.read_text()
        assert content != existing_content
        assert "spack:" in content


# =============================================================================
# EnvironmentConfigGenerator Tests - mise
# =============================================================================


class TestMiseConfigGeneration:
    """Tests for mise configuration generation."""

    def test_create_mise_config(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test creating minimal mise.toml."""
        generator.create_mise_config(temp_monorepo)

        mise_toml = temp_monorepo / "mise.toml"
        assert mise_toml.exists()

        content = mise_toml.read_text()
        assert "[tools]" in content

    def test_create_mise_config_does_not_overwrite(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test that existing mise.toml is not overwritten."""
        existing_content = '# My custom mise config\n[tools]\npython = "3.12"\n'
        mise_toml = temp_monorepo / "mise.toml"
        mise_toml.write_text(existing_content)

        generator.create_mise_config(temp_monorepo)

        assert mise_toml.read_text() == existing_content

    def test_create_mise_config_with_force(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test that force=True overwrites existing config."""
        existing_content = "# Old config"
        mise_toml = temp_monorepo / "mise.toml"
        mise_toml.write_text(existing_content)

        generator.create_mise_config(temp_monorepo, force=True)

        content = mise_toml.read_text()
        assert content != existing_content
        assert "[tools]" in content

    def test_create_mise_config_with_python_version(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test creating mise.toml with specific Python version."""
        generator.create_mise_config(temp_monorepo, python_version="3.11")

        content = (temp_monorepo / "mise.toml").read_text()
        assert 'python = "3.11"' in content


# =============================================================================
# EnvironmentConfigGenerator Tests - mamba
# =============================================================================


class TestMambaConfigGeneration:
    """Tests for mamba/conda configuration generation."""

    def test_create_mamba_config(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test creating minimal environment.yml."""
        generator.create_mamba_config(temp_monorepo)

        env_yml = temp_monorepo / "environment.yml"
        assert env_yml.exists()

        content = env_yml.read_text()
        assert "name:" in content
        assert "dependencies:" in content
        assert "channels:" in content

    def test_create_mamba_config_does_not_overwrite(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test that existing environment.yml is not overwritten."""
        existing_content = "# My custom env\nname: my-env\ndependencies:\n  - numpy\n"
        env_yml = temp_monorepo / "environment.yml"
        env_yml.write_text(existing_content)

        generator.create_mamba_config(temp_monorepo)

        assert env_yml.read_text() == existing_content

    def test_create_mamba_config_with_force(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test that force=True overwrites existing config."""
        existing_content = "# Old config"
        env_yml = temp_monorepo / "environment.yml"
        env_yml.write_text(existing_content)

        generator.create_mamba_config(temp_monorepo, force=True)

        content = env_yml.read_text()
        assert content != existing_content
        assert "name:" in content

    def test_create_mamba_config_with_env_name(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test creating environment.yml with specific environment name."""
        generator.create_mamba_config(temp_monorepo, env_name="my-project")

        content = (temp_monorepo / "environment.yml").read_text()
        assert "name: my-project" in content


# =============================================================================
# EnvironmentConfigGenerator Tests - Batch Creation
# =============================================================================


class TestBatchConfigGeneration:
    """Tests for batch configuration generation."""

    def test_create_configs_for_tools(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test creating configs for multiple tools at once."""
        tools = {"spack", "mise", "mamba"}

        generator.create_configs_for_tools(temp_monorepo, tools)

        assert (temp_monorepo / "spack.yaml").exists()
        assert (temp_monorepo / "mise.toml").exists()
        assert (temp_monorepo / "environment.yml").exists()

    def test_create_configs_for_tools_partial(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test creating configs for subset of tools."""
        tools = {"spack"}

        generator.create_configs_for_tools(temp_monorepo, tools)

        assert (temp_monorepo / "spack.yaml").exists()
        assert not (temp_monorepo / "mise.toml").exists()
        assert not (temp_monorepo / "environment.yml").exists()

    def test_create_configs_for_tools_empty(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test creating configs with empty tools set."""
        tools: set[str] = set()

        generator.create_configs_for_tools(temp_monorepo, tools)

        assert not (temp_monorepo / "spack.yaml").exists()
        assert not (temp_monorepo / "mise.toml").exists()
        assert not (temp_monorepo / "environment.yml").exists()

    def test_create_configs_respects_existing(
        self, generator: EnvironmentConfigGenerator, temp_monorepo: Path
    ) -> None:
        """Test that batch creation respects existing files."""
        existing_content = "# My custom spack config"
        (temp_monorepo / "spack.yaml").write_text(existing_content)

        tools = {"spack", "mise"}
        generator.create_configs_for_tools(temp_monorepo, tools)

        # spack.yaml should not be overwritten
        assert (temp_monorepo / "spack.yaml").read_text() == existing_content
        # mise.toml should be created
        assert (temp_monorepo / "mise.toml").exists()


# =============================================================================
# Integration Tests
# =============================================================================


class TestConfigGeneratorIntegration:
    """Integration tests for config generator with compatibility checker."""

    def test_full_workflow_new_spack_project(
        self,
        checker: EnvironmentCompatibilityChecker,
        generator: EnvironmentConfigGenerator,
        temp_monorepo: Path,
        metadata_with_mise: MonorepoMetadata,
    ) -> None:
        """Test full workflow: check compatibility, then generate configs."""
        # New project requires spack
        new_env_info = EnvironmentToolInfo(
            tools=["spack"],
            spack_specs=["gcc@15", "cmake@3.31"],
        )

        # Check compatibility
        conflict = checker.check(temp_monorepo, metadata_with_mise, new_env_info)
        assert conflict is not None
        assert "spack" in conflict.new_tools

        # Generate configs for new tools
        generator.create_configs_for_tools(temp_monorepo, conflict.new_tools)

        # Verify config was created
        assert (temp_monorepo / "spack.yaml").exists()
        content = (temp_monorepo / "spack.yaml").read_text()
        assert "spack:" in content

    def test_full_workflow_no_new_tools(
        self,
        checker: EnvironmentCompatibilityChecker,
        generator: EnvironmentConfigGenerator,
        temp_monorepo: Path,
        metadata_with_mise: MonorepoMetadata,
    ) -> None:
        """Test workflow when no new tools are needed."""
        # New project uses same tools
        new_env_info = EnvironmentToolInfo(
            tools=["mise"],
            mise_tools={"node": "22"},
        )

        # Check compatibility - should return None
        conflict = checker.check(temp_monorepo, metadata_with_mise, new_env_info)
        assert conflict is None

        # No configs should be created
        assert not (temp_monorepo / "spack.yaml").exists()
        assert not (temp_monorepo / "environment.yml").exists()
