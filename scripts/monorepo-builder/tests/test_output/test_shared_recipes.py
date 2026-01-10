"""Tests for the shared recipes generator."""

from __future__ import annotations

from pathlib import Path

import pytest

from monorepo_builder.core.models import (
    EnvironmentConfig,
    MonorepoConfig,
    SubprojectConfig,
)
from monorepo_builder.output.shared_recipes import SharedRecipesGenerator


@pytest.fixture
def generator() -> SharedRecipesGenerator:
    """Create a SharedRecipesGenerator instance."""
    return SharedRecipesGenerator()


@pytest.fixture
def sample_config() -> MonorepoConfig:
    """Create a sample MonorepoConfig for testing."""
    return MonorepoConfig(
        name="test-monorepo",
        path=Path("/tmp/test-monorepo"),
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


class TestSharedRecipesGenerator:
    """Tests for SharedRecipesGenerator."""

    def test_generate_returns_string(
        self, generator: SharedRecipesGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generate returns a non-empty string."""
        content = generator.generate(sample_config)
        assert isinstance(content, str)
        assert len(content) > 0

    def test_generate_includes_header_comment(
        self, generator: SharedRecipesGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes header comment."""
        content = generator.generate(sample_config)
        assert "# Common recipes shared across all subprojects" in content
        assert "# This file is imported by the root justfile" in content

    def test_generate_includes_monorepo_name(
        self, generator: SharedRecipesGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes monorepo name."""
        content = generator.generate(sample_config)
        assert "test-monorepo" in content

    def test_generate_includes_utility_recipes(
        self, generator: SharedRecipesGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes utility recipes."""
        content = generator.generate(sample_config)
        assert "command-exists" in content
        assert "section-header" in content
        assert "info" in content
        assert "warn" in content
        assert "error" in content

    def test_generate_includes_mise_check_when_enabled(
        self, generator: SharedRecipesGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that mise check is included when use_mise is True."""
        content = generator.generate(sample_config)
        assert "check-mise" in content
        assert "check-mise-activated" in content

    def test_generate_excludes_mise_check_when_disabled(
        self, generator: SharedRecipesGenerator
    ) -> None:
        """Test that mise check is excluded when use_mise is False."""
        config = MonorepoConfig(
            name="test-monorepo",
            path=Path("/tmp/test-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(
                python_version="3.12",
                use_mise=False,
            ),
        )
        content = generator.generate(config)
        assert "check-mise" not in content
        assert "check-mise-activated" not in content

    def test_generate_includes_spack_check_when_enabled(
        self, generator: SharedRecipesGenerator
    ) -> None:
        """Test that Spack check is included when use_spack is True."""
        config = MonorepoConfig(
            name="test-monorepo",
            path=Path("/tmp/test-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(
                python_version="3.12",
                use_spack=True,
            ),
        )
        content = generator.generate(config)
        assert "check-spack" in content
        assert "check-spack-env" in content

    def test_generate_excludes_spack_check_when_disabled(
        self, generator: SharedRecipesGenerator
    ) -> None:
        """Test that Spack check is excluded when use_spack is False."""
        config = MonorepoConfig(
            name="test-monorepo",
            path=Path("/tmp/test-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(
                python_version="3.12",
                use_spack=False,
            ),
        )
        content = generator.generate(config)
        assert "check-spack" not in content
        assert "check-spack-env" not in content

    def test_generate_includes_python_check(
        self, generator: SharedRecipesGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that Python version check is included."""
        content = generator.generate(sample_config)
        assert "check-python" in content
        assert "3.12" in content

    def test_generate_includes_check_env(
        self, generator: SharedRecipesGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that check-env recipe is included."""
        content = generator.generate(sample_config)
        assert "check-env" in content
        assert "Checking environment tools" in content

    def test_generate_includes_for_each_project(
        self, generator: SharedRecipesGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that for-each-project recipe is included."""
        content = generator.generate(sample_config)
        assert "for-each-project" in content

    def test_generate_check_env_includes_mise_when_enabled(
        self, generator: SharedRecipesGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that check-env calls check-mise when mise is enabled."""
        content = generator.generate(sample_config)
        # The check-env recipe should call check-mise
        assert "just check-mise" in content

    def test_generate_check_env_includes_spack_when_enabled(
        self, generator: SharedRecipesGenerator
    ) -> None:
        """Test that check-env calls check-spack when Spack is enabled."""
        config = MonorepoConfig(
            name="test-monorepo",
            path=Path("/tmp/test-monorepo"),
            subprojects=[],
            environment=EnvironmentConfig(
                python_version="3.12",
                use_spack=True,
            ),
        )
        content = generator.generate(config)
        # The check-env recipe should call check-spack
        assert "just check-spack" in content

    def test_generate_to_file_creates_file(
        self,
        generator: SharedRecipesGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that generate_to_file creates the file."""
        output_path = generator.generate_to_file(sample_config, tmp_path)

        assert output_path.exists()
        assert output_path == tmp_path / "scripts" / "common.just"

    def test_generate_to_file_creates_parent_directories(
        self,
        generator: SharedRecipesGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that generate_to_file creates parent directories."""
        output_path = generator.generate_to_file(sample_config, tmp_path)

        assert output_path.parent.exists()
        assert output_path.parent.name == "scripts"

    def test_generate_to_file_content_matches_generate(
        self,
        generator: SharedRecipesGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that file content matches generate output."""
        expected_content = generator.generate(sample_config)
        output_path = generator.generate_to_file(sample_config, tmp_path)

        actual_content = output_path.read_text(encoding="utf-8")
        assert actual_content == expected_content

    def test_get_import_statement(self, generator: SharedRecipesGenerator) -> None:
        """Test that get_import_statement returns correct import."""
        import_stmt = generator.get_import_statement()
        assert import_stmt == "import 'scripts/common.just'"

    def test_default_path_constant(self, generator: SharedRecipesGenerator) -> None:
        """Test that DEFAULT_PATH is set correctly."""
        assert generator.DEFAULT_PATH == "scripts/common.just"
