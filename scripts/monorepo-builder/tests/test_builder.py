"""Tests for the MonorepoBuilder orchestrator."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from monorepo_builder.core.builder import (
    BuildProgress,
    BuildResult,
    BuildState,
    MonorepoBuilder,
)
from monorepo_builder.core.exceptions import (
    GenerationError,
    InvalidConfigurationError,
    MonorepoNotFoundError,
    SubprojectExistsError,
)
from monorepo_builder.core.models import (
    MonorepoConfig,
    SubprojectConfig,
)
from monorepo_builder.metadata.schema import MONOREPO_METADATA_FILENAME
from monorepo_builder.templates.generator import GenerationResult


# =============================================================================
# BuildProgress Tests
# =============================================================================


class TestBuildProgress:
    """Tests for BuildProgress dataclass."""

    def test_initial_state(self) -> None:
        """Test initial progress state."""
        progress = BuildProgress()
        assert progress.state == BuildState.INITIALIZED
        assert progress.current_step == 0
        assert progress.total_steps == 0
        assert progress.current_subproject is None
        assert progress.message == ""
        assert progress.errors == []

    def test_update_state(self) -> None:
        """Test updating progress state."""
        progress = BuildProgress()
        progress.update(
            state=BuildState.GENERATING_SUBPROJECTS,
            step=3,
            subproject="lib-core",
            message="Generating...",
        )

        assert progress.state == BuildState.GENERATING_SUBPROJECTS
        assert progress.current_step == 3
        assert progress.current_subproject == "lib-core"
        assert progress.message == "Generating..."

    def test_add_error(self) -> None:
        """Test adding errors to progress."""
        progress = BuildProgress()
        progress.add_error("First error")
        progress.add_error("Second error")

        assert len(progress.errors) == 2
        assert "First error" in progress.errors
        assert "Second error" in progress.errors


class TestBuildResult:
    """Tests for BuildResult dataclass."""

    def test_initial_state(self) -> None:
        """Test initial result state."""
        result = BuildResult(success=False)
        assert result.success is False
        assert result.monorepo_path is None
        assert result.generated_files is None
        assert result.subproject_results == {}
        assert result.errors == []

    def test_successful_result(self, tmp_path: Path) -> None:
        """Test successful build result."""
        result = BuildResult(
            success=True,
            monorepo_path=tmp_path / "my-monorepo",
            errors=[],
        )
        assert result.success is True
        assert result.monorepo_path is not None


# =============================================================================
# MonorepoBuilder Tests
# =============================================================================


class TestMonorepoBuilderInit:
    """Tests for MonorepoBuilder initialization."""

    def test_default_initialization(self) -> None:
        """Test default initialization creates all components."""
        with patch("monorepo_builder.core.builder.TemplateDiscovery") as mock_discovery:
            mock_discovery.return_value = MagicMock()
            builder = MonorepoBuilder()

            assert builder.console is not None
            assert builder.discovery is not None
            assert builder.generator is not None
            assert builder.adapter_registry is not None
            assert builder.root_file_generator is not None
            assert builder.metadata_reader is not None

    def test_custom_console(self) -> None:
        """Test initialization with custom console."""
        from rich.console import Console

        custom_console = Console()

        with patch("monorepo_builder.core.builder.TemplateDiscovery") as mock_discovery:
            mock_discovery.return_value = MagicMock()
            builder = MonorepoBuilder(console=custom_console)

            assert builder.console is custom_console


def _create_mock_template(name: str) -> MagicMock:
    """Create a mock template with proper name attribute."""
    mock = MagicMock()
    mock.name = name
    return mock


class TestMonorepoBuilderValidation:
    """Tests for configuration validation."""

    @pytest.fixture
    def mock_builder(self) -> Any:
        """Create a builder with mocked dependencies."""
        with patch("monorepo_builder.core.builder.TemplateDiscovery") as mock_discovery:
            mock_discovery_instance = MagicMock()
            mock_discovery_instance.discover_templates.return_value = [
                _create_mock_template("simple-python-1"),
                _create_mock_template("mcp-server-python"),
            ]
            mock_discovery.return_value = mock_discovery_instance

            builder = MonorepoBuilder()
            builder.discovery = mock_discovery_instance
            return builder

    def test_validate_config_missing_template(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test validation fails for missing template."""
        config = MonorepoConfig(
            name="test-monorepo",
            path=tmp_path / "test-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="lib-core",
                    template="nonexistent-template",
                    path=Path("lib-core"),
                )
            ],
        )

        with pytest.raises(InvalidConfigurationError) as exc_info:
            mock_builder._validate_config(config)

        assert "nonexistent-template" in str(exc_info.value)

    def test_validate_config_circular_dependencies(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test validation fails for circular dependencies."""
        # Mock templates to exist
        mock_builder.discovery.discover_templates.return_value = [
            _create_mock_template("simple-python-1"),
        ]

        config = MonorepoConfig(
            name="test-monorepo",
            path=tmp_path / "test-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="lib-a",
                    template="simple-python-1",
                    path=Path("lib-a"),
                    dependencies=["lib-b"],
                ),
                SubprojectConfig(
                    name="lib-b",
                    template="simple-python-1",
                    path=Path("lib-b"),
                    dependencies=["lib-a"],
                ),
            ],
        )

        with pytest.raises(InvalidConfigurationError) as exc_info:
            mock_builder._validate_config(config)

        assert "Circular" in str(exc_info.value)


class TestMonorepoBuilderDirectoryCreation:
    """Tests for directory creation."""

    @pytest.fixture
    def mock_builder(self) -> MonorepoBuilder:
        """Create a builder with mocked dependencies."""
        with patch("monorepo_builder.core.builder.TemplateDiscovery") as mock_discovery:
            mock_discovery.return_value = MagicMock()
            return MonorepoBuilder()

    def test_create_directory(self, mock_builder: Any, tmp_path: Path) -> None:
        """Test creating a new directory."""
        new_dir = tmp_path / "new-monorepo"
        mock_builder._create_monorepo_directory(new_dir, overwrite=False)

        assert new_dir.exists()
        assert new_dir.is_dir()

    def test_create_directory_exists_no_overwrite(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test error when directory exists and overwrite is False."""
        existing_dir = tmp_path / "existing"
        existing_dir.mkdir()

        with pytest.raises(InvalidConfigurationError) as exc_info:
            mock_builder._create_monorepo_directory(existing_dir, overwrite=False)

        assert "already exists" in str(exc_info.value)

    def test_create_directory_exists_with_overwrite(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test overwriting existing directory."""
        existing_dir = tmp_path / "existing"
        existing_dir.mkdir()
        (existing_dir / "old-file.txt").write_text("old content")

        mock_builder._create_monorepo_directory(existing_dir, overwrite=True)

        assert existing_dir.exists()
        assert not (existing_dir / "old-file.txt").exists()


class TestMonorepoBuilderDependencyGraph:
    """Tests for dependency graph building."""

    @pytest.fixture
    def mock_builder(self) -> MonorepoBuilder:
        """Create a builder with mocked dependencies."""
        with patch("monorepo_builder.core.builder.TemplateDiscovery") as mock_discovery:
            mock_discovery.return_value = MagicMock()
            return MonorepoBuilder()

    def test_build_dependency_graph(self, mock_builder: Any, tmp_path: Path) -> None:
        """Test building dependency graph from config."""
        config = MonorepoConfig(
            name="test-monorepo",
            path=tmp_path,
            subprojects=[
                SubprojectConfig(
                    name="lib-core",
                    template="simple-python-1",
                    path=Path("lib-core"),
                    dependencies=[],
                ),
                SubprojectConfig(
                    name="app-main",
                    template="simple-python-1",
                    path=Path("app-main"),
                    dependencies=["lib-core"],
                ),
            ],
        )

        graph = mock_builder._build_dependency_graph(config)

        assert "lib-core" in graph
        assert "app-main" in graph
        assert "lib-core" in graph.get_dependencies("app-main")

    def test_get_build_order(self, mock_builder: Any, tmp_path: Path) -> None:
        """Test getting build order from config."""
        config = MonorepoConfig(
            name="test-monorepo",
            path=tmp_path,
            subprojects=[
                SubprojectConfig(
                    name="lib-core",
                    template="simple-python-1",
                    path=Path("lib-core"),
                    dependencies=[],
                ),
                SubprojectConfig(
                    name="lib-utils",
                    template="simple-python-1",
                    path=Path("lib-utils"),
                    dependencies=["lib-core"],
                ),
                SubprojectConfig(
                    name="app-main",
                    template="simple-python-1",
                    path=Path("app-main"),
                    dependencies=["lib-core", "lib-utils"],
                ),
            ],
        )

        build_order = mock_builder.get_build_order(config)

        # lib-core must come before lib-utils and app-main
        assert build_order.index("lib-core") < build_order.index("lib-utils")
        assert build_order.index("lib-core") < build_order.index("app-main")
        # lib-utils must come before app-main
        assert build_order.index("lib-utils") < build_order.index("app-main")


class TestMonorepoBuilderIsMonorepo:
    """Tests for monorepo detection."""

    @pytest.fixture
    def mock_builder(self) -> MonorepoBuilder:
        """Create a builder with mocked dependencies."""
        with patch("monorepo_builder.core.builder.TemplateDiscovery") as mock_discovery:
            mock_discovery.return_value = MagicMock()
            return MonorepoBuilder()

    def test_is_monorepo_true(self, mock_builder: Any, tmp_path: Path) -> None:
        """Test detecting a valid monorepo."""
        monorepo_path = tmp_path / "my-monorepo"
        monorepo_path.mkdir()
        (monorepo_path / MONOREPO_METADATA_FILENAME).write_text("version: '1.0'")

        assert mock_builder.is_monorepo(monorepo_path) is True

    def test_is_monorepo_false(self, mock_builder: Any, tmp_path: Path) -> None:
        """Test detecting a non-monorepo directory."""
        regular_dir = tmp_path / "regular-dir"
        regular_dir.mkdir()

        assert mock_builder.is_monorepo(regular_dir) is False


class TestMonorepoBuilderProgressCallback:
    """Tests for progress callback functionality."""

    @pytest.fixture
    def mock_builder(self) -> MonorepoBuilder:
        """Create a builder with mocked dependencies."""
        with patch("monorepo_builder.core.builder.TemplateDiscovery") as mock_discovery:
            mock_discovery.return_value = MagicMock()
            return MonorepoBuilder()

    def test_set_progress_callback(self, mock_builder: Any) -> None:
        """Test setting a progress callback."""
        callback = MagicMock()
        mock_builder.set_progress_callback(callback)

        assert mock_builder._progress_callback is callback

    def test_progress_callback_called(self, mock_builder: Any) -> None:
        """Test that progress callback is called on updates."""
        callback = MagicMock()
        mock_builder.set_progress_callback(callback)

        mock_builder._report_progress(
            state=BuildState.VALIDATING,
            step=1,
            message="Testing...",
        )

        callback.assert_called_once()
        call_args = callback.call_args[0][0]
        assert isinstance(call_args, BuildProgress)
        assert call_args.state == BuildState.VALIDATING


class TestMonorepoBuilderCreateMonorepo:
    """Tests for the create_monorepo method."""

    @pytest.fixture
    def mock_builder(self) -> MonorepoBuilder:
        """Create a builder with fully mocked dependencies."""
        with patch("monorepo_builder.core.builder.TemplateDiscovery") as mock_discovery:
            mock_discovery_instance = MagicMock()
            mock_discovery_instance.discover_templates.return_value = [
                _create_mock_template("simple-python-1"),
            ]
            mock_discovery.return_value = mock_discovery_instance

            builder = MonorepoBuilder()
            builder.discovery = mock_discovery_instance

            # Mock the generator
            mock_gen_result = GenerationResult(
                success=True,
                output_path=Path("/tmp/test"),
                template_name="simple-python-1",
            )
            builder.generator = MagicMock()
            builder.generator.generate_subproject.return_value = mock_gen_result

            # Mock the adapter registry
            builder.adapter_registry = MagicMock()

            # Mock the root file generator
            builder.root_file_generator = MagicMock()
            builder.root_file_generator.generate_all.return_value = MagicMock()

            return builder

    def test_create_monorepo_success(self, mock_builder: Any, tmp_path: Path) -> None:
        """Test successful monorepo creation."""
        config = MonorepoConfig(
            name="test-monorepo",
            path=tmp_path / "test-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="lib-core",
                    template="simple-python-1",
                    path=Path("lib-core"),
                ),
            ],
        )

        result = mock_builder.create_monorepo(config, show_progress=False)

        assert result.success is True
        assert result.monorepo_path == config.path
        assert "lib-core" in result.subproject_results

    def test_create_monorepo_calls_generator(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test that create_monorepo calls the generator for each subproject."""
        config = MonorepoConfig(
            name="test-monorepo",
            path=tmp_path / "test-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="lib-core",
                    template="simple-python-1",
                    path=Path("lib-core"),
                ),
                SubprojectConfig(
                    name="lib-utils",
                    template="simple-python-1",
                    path=Path("lib-utils"),
                ),
            ],
        )

        mock_builder.create_monorepo(config, show_progress=False)

        assert mock_builder.generator.generate_subproject.call_count == 2

    def test_create_monorepo_calls_adapters(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test that create_monorepo calls adapters for each subproject."""
        config = MonorepoConfig(
            name="test-monorepo",
            path=tmp_path / "test-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="lib-core",
                    template="simple-python-1",
                    path=Path("lib-core"),
                ),
            ],
        )

        mock_builder.create_monorepo(config, show_progress=False)

        mock_builder.adapter_registry.adapt_subproject.assert_called_once()

    def test_create_monorepo_generates_root_files(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test that create_monorepo generates root files."""
        config = MonorepoConfig(
            name="test-monorepo",
            path=tmp_path / "test-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="lib-core",
                    template="simple-python-1",
                    path=Path("lib-core"),
                ),
            ],
        )

        mock_builder.create_monorepo(config, show_progress=False)

        mock_builder.root_file_generator.generate_all.assert_called_once()

    def test_create_monorepo_generation_failure(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test handling of generation failure."""
        # Make generator return failure
        mock_builder.generator.generate_subproject.return_value = GenerationResult(
            success=False,
            output_path=None,
            template_name="simple-python-1",
            error="Template generation failed",
        )

        config = MonorepoConfig(
            name="test-monorepo",
            path=tmp_path / "test-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="lib-core",
                    template="simple-python-1",
                    path=Path("lib-core"),
                ),
            ],
        )

        with pytest.raises(GenerationError):
            mock_builder.create_monorepo(config, show_progress=False)


class TestMonorepoBuilderAddSubproject:
    """Tests for the add_subproject method."""

    @pytest.fixture
    def mock_builder(self) -> MonorepoBuilder:
        """Create a builder with mocked dependencies."""
        with patch("monorepo_builder.core.builder.TemplateDiscovery") as mock_discovery:
            mock_discovery.return_value = MagicMock()

            builder = MonorepoBuilder()

            # Mock the generator
            mock_gen_result = GenerationResult(
                success=True,
                output_path=Path("/tmp/test"),
                template_name="simple-python-1",
            )
            builder.generator = MagicMock()
            builder.generator.generate_subproject.return_value = mock_gen_result

            # Mock the adapter registry
            builder.adapter_registry = MagicMock()

            # Mock the root file generator
            builder.root_file_generator = MagicMock()

            # Mock the metadata reader
            builder.metadata_reader = MagicMock()

            return builder

    def test_add_subproject_monorepo_not_found(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test error when monorepo doesn't exist."""
        subproject = SubprojectConfig(
            name="new-lib",
            template="simple-python-1",
            path=Path("new-lib"),
        )

        with pytest.raises(MonorepoNotFoundError):
            mock_builder.add_subproject(tmp_path / "nonexistent", subproject)

    def test_add_subproject_already_exists(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test error when subproject already exists."""
        # Create monorepo with metadata
        monorepo_path = tmp_path / "my-monorepo"
        monorepo_path.mkdir()
        (monorepo_path / MONOREPO_METADATA_FILENAME).write_text("version: '1.0'")

        # Mock metadata reader to return existing project
        from monorepo_builder.metadata.schema import (
            EnvironmentMetadata,
            MonorepoMetadata,
            ProjectMetadata,
        )

        mock_builder.metadata_reader.read.return_value = MonorepoMetadata(
            name="my-monorepo",
            projects={
                "existing-lib": ProjectMetadata(
                    template="simple-python-1",
                    path="existing-lib",
                )
            },
            environment=EnvironmentMetadata(),
        )

        subproject = SubprojectConfig(
            name="existing-lib",
            template="simple-python-1",
            path=Path("existing-lib"),
        )

        with pytest.raises(SubprojectExistsError):
            mock_builder.add_subproject(monorepo_path, subproject)

    def test_add_subproject_success(self, mock_builder: Any, tmp_path: Path) -> None:
        """Test successful addition of a new subproject."""
        # Create monorepo with metadata
        monorepo_path = tmp_path / "my-monorepo"
        monorepo_path.mkdir()
        (monorepo_path / MONOREPO_METADATA_FILENAME).write_text("version: '1.0'")

        # Mock metadata reader to return existing project
        from monorepo_builder.metadata.schema import (
            EnvironmentMetadata,
            MonorepoMetadata,
            ProjectMetadata,
        )

        mock_builder.metadata_reader.read.return_value = MonorepoMetadata(
            name="my-monorepo",
            projects={
                "existing-lib": ProjectMetadata(
                    template="simple-python-1",
                    path="existing-lib",
                )
            },
            environment=EnvironmentMetadata(),
        )

        subproject = SubprojectConfig(
            name="new-lib",
            template="simple-python-1",
            path=Path("new-lib"),
        )

        result = mock_builder.add_subproject(monorepo_path, subproject)

        assert result.success is True
        assert result.monorepo_path == monorepo_path
        assert "new-lib" in result.subproject_results

    def test_add_subproject_with_dependencies(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test adding a subproject with dependencies on existing projects."""
        # Create monorepo with metadata
        monorepo_path = tmp_path / "my-monorepo"
        monorepo_path.mkdir()
        (monorepo_path / MONOREPO_METADATA_FILENAME).write_text("version: '1.0'")

        # Mock metadata reader to return existing project
        from monorepo_builder.metadata.schema import (
            EnvironmentMetadata,
            MonorepoMetadata,
            ProjectMetadata,
        )

        mock_builder.metadata_reader.read.return_value = MonorepoMetadata(
            name="my-monorepo",
            projects={
                "lib-core": ProjectMetadata(
                    template="simple-python-1",
                    path="lib-core",
                )
            },
            environment=EnvironmentMetadata(),
        )

        subproject = SubprojectConfig(
            name="app-main",
            template="simple-python-1",
            path=Path("app-main"),
            dependencies=["lib-core"],
        )

        result = mock_builder.add_subproject(monorepo_path, subproject)

        assert result.success is True
        assert "app-main" in result.subproject_results
        # Verify that root file generator was called to update root files
        mock_builder.root_file_generator.add_subproject_to_root.assert_called_once()

    def test_add_subproject_calls_adapter(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test that add_subproject calls the adapter for the new subproject."""
        # Create monorepo with metadata
        monorepo_path = tmp_path / "my-monorepo"
        monorepo_path.mkdir()
        (monorepo_path / MONOREPO_METADATA_FILENAME).write_text("version: '1.0'")

        from monorepo_builder.metadata.schema import (
            EnvironmentMetadata,
            MonorepoMetadata,
        )

        mock_builder.metadata_reader.read.return_value = MonorepoMetadata(
            name="my-monorepo",
            projects={},
            environment=EnvironmentMetadata(),
        )

        subproject = SubprojectConfig(
            name="new-lib",
            template="simple-python-1",
            path=Path("new-lib"),
        )

        mock_builder.add_subproject(monorepo_path, subproject)

        # Verify adapter was called
        mock_builder.adapter_registry.adapt_subproject.assert_called_once()

    def test_add_subproject_path_already_exists(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test error when subproject path already exists on disk."""
        # Create monorepo with metadata
        monorepo_path = tmp_path / "my-monorepo"
        monorepo_path.mkdir()
        (monorepo_path / MONOREPO_METADATA_FILENAME).write_text("version: '1.0'")

        # Create the subproject directory
        (monorepo_path / "new-lib").mkdir()

        from monorepo_builder.metadata.schema import (
            EnvironmentMetadata,
            MonorepoMetadata,
        )

        mock_builder.metadata_reader.read.return_value = MonorepoMetadata(
            name="my-monorepo",
            projects={},
            environment=EnvironmentMetadata(),
        )

        subproject = SubprojectConfig(
            name="new-lib",
            template="simple-python-1",
            path=Path("new-lib"),
        )

        with pytest.raises(SubprojectExistsError):
            mock_builder.add_subproject(monorepo_path, subproject)

    def test_add_subproject_with_overwrite(
        self, mock_builder: Any, tmp_path: Path
    ) -> None:
        """Test adding a subproject with overwrite=True when path exists."""
        # Create monorepo with metadata
        monorepo_path = tmp_path / "my-monorepo"
        monorepo_path.mkdir()
        (monorepo_path / MONOREPO_METADATA_FILENAME).write_text("version: '1.0'")

        # Create the subproject directory
        (monorepo_path / "new-lib").mkdir()

        from monorepo_builder.metadata.schema import (
            EnvironmentMetadata,
            MonorepoMetadata,
        )

        mock_builder.metadata_reader.read.return_value = MonorepoMetadata(
            name="my-monorepo",
            projects={},
            environment=EnvironmentMetadata(),
        )

        subproject = SubprojectConfig(
            name="new-lib",
            template="simple-python-1",
            path=Path("new-lib"),
        )

        # Should succeed with overwrite=True
        result = mock_builder.add_subproject(monorepo_path, subproject, overwrite=True)

        assert result.success is True
