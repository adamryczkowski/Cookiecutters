"""Tests for the environment inference module."""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent

import pytest

from monorepo_builder.environment.inference import (
    MonorepoEnvironmentInference,
    MonorepoEnvironmentState,
)


# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def inference() -> MonorepoEnvironmentInference:
    """Create a MonorepoEnvironmentInference instance."""
    return MonorepoEnvironmentInference()


@pytest.fixture
def temp_monorepo(tmp_path: Path) -> Path:
    """Create a temporary monorepo directory."""
    monorepo_dir = tmp_path / "test-monorepo"
    monorepo_dir.mkdir()
    return monorepo_dir


# =============================================================================
# MonorepoEnvironmentState Tests
# =============================================================================


class TestMonorepoEnvironmentState:
    """Tests for MonorepoEnvironmentState dataclass."""

    def test_default_values(self) -> None:
        """Test default values for MonorepoEnvironmentState."""
        state = MonorepoEnvironmentState()
        assert state.has_spack is False
        assert state.has_mise is False
        assert state.has_mamba is False
        assert state.spack_yaml_path is None
        assert state.mise_toml_path is None
        assert state.environment_yml_path is None
        assert state.all_spack_specs == ()
        assert state.all_mise_tools == ()
        assert state.all_mamba_packages == ()

    def test_mise_tools_dict_property(self) -> None:
        """Test mise_tools_dict property converts tuple to dict."""
        state = MonorepoEnvironmentState(
            all_mise_tools=(("node", "22"), ("pnpm", "latest")),
        )
        assert state.mise_tools_dict == {"node": "22", "pnpm": "latest"}

    def test_has_any_environment_tools_true(self) -> None:
        """Test has_any_environment_tools when tools are present."""
        state_spack = MonorepoEnvironmentState(has_spack=True)
        state_mise = MonorepoEnvironmentState(has_mise=True)
        state_mamba = MonorepoEnvironmentState(has_mamba=True)

        assert state_spack.has_any_environment_tools is True
        assert state_mise.has_any_environment_tools is True
        assert state_mamba.has_any_environment_tools is True

    def test_has_any_environment_tools_false(self) -> None:
        """Test has_any_environment_tools when no tools are present."""
        state = MonorepoEnvironmentState()
        assert state.has_any_environment_tools is False

    def test_frozen_dataclass(self) -> None:
        """Test that MonorepoEnvironmentState is immutable."""
        state = MonorepoEnvironmentState()
        with pytest.raises(AttributeError):
            state.has_spack = True  # type: ignore[misc]


# =============================================================================
# Spack Inference Tests
# =============================================================================


class TestSpackInference:
    """Tests for Spack configuration inference."""

    def test_infer_spack_present(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring Spack when spack.yaml exists."""
        spack_yaml = temp_monorepo / "spack.yaml"
        spack_yaml.write_text(
            dedent("""
            spack:
              specs:
                - python@3.12
                - numpy
            """)
        )

        state = inference.infer(temp_monorepo)

        assert state.has_spack is True
        assert state.spack_yaml_path == spack_yaml
        assert state.all_spack_specs == ("python@3.12", "numpy")

    def test_infer_spack_absent(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring when spack.yaml doesn't exist."""
        state = inference.infer(temp_monorepo)

        assert state.has_spack is False
        assert state.spack_yaml_path is None
        assert state.all_spack_specs == ()

    def test_infer_spack_empty_specs(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring Spack with empty specs."""
        spack_yaml = temp_monorepo / "spack.yaml"
        spack_yaml.write_text(
            dedent("""
            spack:
              specs: []
            """)
        )

        state = inference.infer(temp_monorepo)

        assert state.has_spack is True
        assert state.all_spack_specs == ()

    def test_infer_spack_invalid_yaml(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring Spack with invalid YAML."""
        spack_yaml = temp_monorepo / "spack.yaml"
        spack_yaml.write_text("invalid: yaml: content:")

        state = inference.infer(temp_monorepo)

        assert state.has_spack is True  # File exists
        assert state.all_spack_specs == ()  # But parsing failed


# =============================================================================
# mise Inference Tests
# =============================================================================


class TestMiseInference:
    """Tests for mise configuration inference."""

    def test_infer_mise_visible(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring mise when mise.toml exists."""
        mise_toml = temp_monorepo / "mise.toml"
        mise_toml.write_text(
            dedent("""
            [tools]
            node = "22"
            pnpm = "latest"
            """)
        )

        state = inference.infer(temp_monorepo)

        assert state.has_mise is True
        assert state.mise_toml_path == mise_toml
        assert state.mise_tools_dict == {"node": "22", "pnpm": "latest"}

    def test_infer_mise_hidden(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring mise when .mise.toml exists."""
        mise_hidden = temp_monorepo / ".mise.toml"
        mise_hidden.write_text(
            dedent("""
            [tools]
            node = "20"
            """)
        )

        state = inference.infer(temp_monorepo)

        assert state.has_mise is True
        assert state.mise_toml_path == mise_hidden
        assert state.mise_tools_dict == {"node": "20"}

    def test_infer_mise_prefers_visible(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test that mise.toml is preferred over .mise.toml."""
        mise_visible = temp_monorepo / "mise.toml"
        mise_visible.write_text(
            dedent("""
            [tools]
            node = "22"
            """)
        )

        mise_hidden = temp_monorepo / ".mise.toml"
        mise_hidden.write_text(
            dedent("""
            [tools]
            node = "20"
            """)
        )

        state = inference.infer(temp_monorepo)

        assert state.mise_toml_path == mise_visible
        assert state.mise_tools_dict == {"node": "22"}

    def test_infer_mise_absent(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring when mise.toml doesn't exist."""
        state = inference.infer(temp_monorepo)

        assert state.has_mise is False
        assert state.mise_toml_path is None
        assert state.all_mise_tools == ()

    def test_infer_mise_numeric_version(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring mise with numeric version values."""
        mise_toml = temp_monorepo / "mise.toml"
        mise_toml.write_text(
            dedent("""
            [tools]
            node = 22
            python = 3.12
            """)
        )

        state = inference.infer(temp_monorepo)

        assert state.mise_tools_dict == {"node": "22", "python": "3.12"}


# =============================================================================
# mamba/conda Inference Tests
# =============================================================================


class TestMambaInference:
    """Tests for mamba/conda configuration inference."""

    def test_infer_mamba_present(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring mamba when environment.yml exists."""
        env_yml = temp_monorepo / "environment.yml"
        env_yml.write_text(
            dedent("""
            name: my-env
            dependencies:
              - python=3.12
              - numpy
              - pandas
            """)
        )

        state = inference.infer(temp_monorepo)

        assert state.has_mamba is True
        assert state.environment_yml_path == env_yml
        assert state.all_mamba_packages == ("python=3.12", "numpy", "pandas")

    def test_infer_mamba_absent(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring when environment.yml doesn't exist."""
        state = inference.infer(temp_monorepo)

        assert state.has_mamba is False
        assert state.environment_yml_path is None
        assert state.all_mamba_packages == ()

    def test_infer_mamba_with_pip(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring mamba with pip dependencies."""
        env_yml = temp_monorepo / "environment.yml"
        env_yml.write_text(
            dedent("""
            name: my-env
            dependencies:
              - python=3.12
              - pip:
                  - requests
                  - flask
            """)
        )

        state = inference.infer(temp_monorepo)

        assert state.all_mamba_packages == ("python=3.12", "requests", "flask")


# =============================================================================
# Combined Inference Tests
# =============================================================================


class TestCombinedInference:
    """Tests for inferring multiple environment tools."""

    def test_infer_all_tools(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring when all tools are present."""
        # Create spack.yaml
        spack_yaml = temp_monorepo / "spack.yaml"
        spack_yaml.write_text(
            dedent("""
            spack:
              specs:
                - "gcc@15"
            """)
        )

        # Create mise.toml
        mise_toml = temp_monorepo / "mise.toml"
        mise_toml.write_text(
            dedent("""
            [tools]
            node = "22"
            """)
        )

        # Create environment.yml
        env_yml = temp_monorepo / "environment.yml"
        env_yml.write_text(
            dedent("""
            name: my-env
            dependencies:
              - python=3.12
            """)
        )

        state = inference.infer(temp_monorepo)

        assert state.has_spack is True
        assert state.has_mise is True
        assert state.has_mamba is True
        assert state.has_any_environment_tools is True

    def test_infer_no_tools(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test inferring when no tools are present."""
        # Create an empty monorepo
        (temp_monorepo / "README.md").write_text("# My Monorepo")

        state = inference.infer(temp_monorepo)

        assert state.has_spack is False
        assert state.has_mise is False
        assert state.has_mamba is False
        assert state.has_any_environment_tools is False


# =============================================================================
# has_environment_config Tests
# =============================================================================


class TestHasEnvironmentConfig:
    """Tests for has_environment_config method."""

    def test_has_spack(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test detecting spack.yaml."""
        (temp_monorepo / "spack.yaml").write_text("spack: {}")
        assert inference.has_environment_config(temp_monorepo) is True

    def test_has_mise_visible(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test detecting mise.toml."""
        (temp_monorepo / "mise.toml").write_text("[tools]")
        assert inference.has_environment_config(temp_monorepo) is True

    def test_has_mise_hidden(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test detecting .mise.toml."""
        (temp_monorepo / ".mise.toml").write_text("[tools]")
        assert inference.has_environment_config(temp_monorepo) is True

    def test_has_mamba(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test detecting environment.yml."""
        (temp_monorepo / "environment.yml").write_text("name: test")
        assert inference.has_environment_config(temp_monorepo) is True

    def test_has_none(
        self, inference: MonorepoEnvironmentInference, temp_monorepo: Path
    ) -> None:
        """Test when no environment config exists."""
        assert inference.has_environment_config(temp_monorepo) is False
