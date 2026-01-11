"""Tests for the README generator."""

from __future__ import annotations

from pathlib import Path

import pytest

from monorepo_builder.core.models import (
    EnvironmentConfig,
    MonorepoConfig,
    SubprojectConfig,
)
from monorepo_builder.output.readme import ReadmeGenerator


@pytest.fixture
def generator() -> ReadmeGenerator:
    """Create a ReadmeGenerator instance."""
    return ReadmeGenerator()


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
            SubprojectConfig(
                name="docs",
                template="asciidoc-framework",
                path=Path("docs"),
            ),
        ],
        environment=EnvironmentConfig(
            python_version="3.12",
            use_mise=True,
        ),
    )


class TestReadmeGenerator:
    """Tests for ReadmeGenerator."""

    def test_generate_returns_string(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generate returns a non-empty string."""
        content = generator.generate(sample_config)
        assert isinstance(content, str)
        assert len(content) > 0

    def test_generate_includes_title(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes monorepo title."""
        content = generator.generate(sample_config)
        assert "# test-monorepo" in content

    def test_generate_includes_overview(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes overview section."""
        content = generator.generate(sample_config)
        assert "## Overview" in content
        assert "**3** subprojects" in content

    def test_generate_includes_templates_used(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content lists templates used."""
        content = generator.generate(sample_config)
        assert "simple-python-1" in content
        assert "mcp-server-python" in content
        assert "asciidoc-framework" in content

    def test_generate_includes_directory_structure(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes directory structure."""
        content = generator.generate(sample_config)
        assert "## Directory Structure" in content
        assert ".monorepo.yaml" in content
        assert "justfile" in content
        assert "scripts/" in content

    def test_generate_includes_subprojects_section(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes subprojects section."""
        content = generator.generate(sample_config)
        assert "## Subprojects" in content
        assert "### lib-core" in content
        assert "### app-main" in content
        assert "### docs" in content

    def test_generate_includes_subproject_details(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes subproject details."""
        content = generator.generate(sample_config)
        assert "**Path**: `lib-core/`" in content
        assert "**Template**: `simple-python-1`" in content

    def test_generate_includes_dependencies(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes dependencies."""
        content = generator.generate(sample_config)
        assert "**Dependencies**: `lib-core`" in content

    def test_generate_includes_dependencies_section(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes dependencies section."""
        content = generator.generate(sample_config)
        assert "## Dependencies" in content
        assert "Projects are built in the following order" in content

    def test_generate_includes_dependency_graph(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes dependency graph."""
        content = generator.generate(sample_config)
        assert "### Dependency Graph" in content
        assert "app-main --> lib-core" in content

    def test_generate_includes_commands_section(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes commands section."""
        content = generator.generate(sample_config)
        assert "## Commands" in content
        assert "just setup" in content
        assert "just test" in content
        assert "just validate" in content

    def test_generate_includes_subproject_commands(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes subproject command examples."""
        content = generator.generate(sample_config)
        assert "just <subproject>::<command>" in content
        assert "just lib-core::test" in content

    def test_generate_includes_development_section(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes development section."""
        content = generator.generate(sample_config)
        assert "## Development" in content
        assert "### Prerequisites" in content
        assert "### Getting Started" in content

    def test_generate_includes_python_version(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes Python version."""
        content = generator.generate(sample_config)
        assert "Python 3.12" in content

    def test_generate_includes_mise_when_enabled(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that mise is mentioned when use_mise is True."""
        content = generator.generate(sample_config)
        assert "mise" in content
        assert "mise install" in content

    def test_generate_excludes_mise_when_disabled(
        self, generator: ReadmeGenerator
    ) -> None:
        """Test that mise is not mentioned when use_mise is False."""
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
        assert "mise install" not in content

    def test_generate_includes_footer(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated content includes footer."""
        content = generator.generate(sample_config)
        assert "cookiecutters-monorepo-builder" in content

    def test_generate_to_file_creates_file(
        self,
        generator: ReadmeGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that generate_to_file creates the file."""
        # Update config path to use tmp_path
        config = MonorepoConfig(
            name=sample_config.name,
            path=tmp_path,
            subprojects=sample_config.subprojects,
            environment=sample_config.environment,
        )
        output_path = generator.generate_to_file(config, tmp_path)

        assert output_path.exists()
        assert output_path == tmp_path / "README.md"

    def test_generate_to_file_content_matches_generate(
        self,
        generator: ReadmeGenerator,
        sample_config: MonorepoConfig,
        tmp_path: Path,
    ) -> None:
        """Test that file content matches generate output."""
        config = MonorepoConfig(
            name=sample_config.name,
            path=tmp_path,
            subprojects=sample_config.subprojects,
            environment=sample_config.environment,
        )
        expected_content = generator.generate(config)
        output_path = generator.generate_to_file(config, tmp_path)

        actual_content = output_path.read_text(encoding="utf-8")
        assert actual_content == expected_content

    def test_generate_with_no_subprojects(self, generator: ReadmeGenerator) -> None:
        """Test generation with no subprojects."""
        config = MonorepoConfig(
            name="empty-monorepo",
            path=Path("/tmp/empty-monorepo"),
            subprojects=[],
        )
        content = generator.generate(config)
        assert "# empty-monorepo" in content
        assert "**0** subprojects" in content

    def test_generate_with_no_dependencies(self, generator: ReadmeGenerator) -> None:
        """Test generation with subprojects that have no dependencies."""
        config = MonorepoConfig(
            name="independent-monorepo",
            path=Path("/tmp/independent-monorepo"),
            subprojects=[
                SubprojectConfig(
                    name="project-a",
                    template="simple-python-1",
                    path=Path("project-a"),
                ),
                SubprojectConfig(
                    name="project-b",
                    template="simple-python-1",
                    path=Path("project-b"),
                ),
            ],
        )
        content = generator.generate(config)
        # Should not have dependency graph section when no dependencies
        assert "### Dependency Graph" not in content


class TestReadmeAddSubprojectDocumentation:
    """Tests for add-subproject documentation in README."""

    def test_generate_includes_add_subproject_command(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated README includes add-subproject command."""
        content = generator.generate(sample_config)
        assert "just add-subproject" in content

    def test_generate_includes_add_subproject_description(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that generated README includes add-subproject description."""
        content = generator.generate(sample_config)
        # Should describe what the command does
        assert "add" in content.lower() and "subproject" in content.lower()

    def test_generate_includes_add_subproject_in_commands_section(
        self, generator: ReadmeGenerator, sample_config: MonorepoConfig
    ) -> None:
        """Test that add-subproject is documented in commands section."""
        content = generator.generate(sample_config)
        # Find the Commands section and verify add-subproject is there
        commands_section_start = content.find("## Commands")
        assert commands_section_start != -1
        # Find the next top-level section (## followed by a letter, not ###)
        # by looking for "\n## " pattern after the Commands section
        remaining_content = content[commands_section_start + len("## Commands") :]
        next_section_match = remaining_content.find("\n## ")
        if next_section_match == -1:
            commands_section = content[commands_section_start:]
        else:
            commands_section = content[
                commands_section_start : commands_section_start
                + len("## Commands")
                + next_section_match
            ]
        assert "add-subproject" in commands_section
