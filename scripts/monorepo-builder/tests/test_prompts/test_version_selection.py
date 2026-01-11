"""Tests for version selection prompts."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from rich.console import Console

from monorepo_builder.prompts.version_selection import (
    TemplateVersionSelections,
    VersionSelectionPrompter,
    VersionSelectionResult,
)
from monorepo_builder.templates.discovery import TemplateCategory, TemplateInfo


class TestVersionSelectionResult:
    """Tests for VersionSelectionResult dataclass."""

    def test_default_values(self) -> None:
        """Test default values for VersionSelectionResult."""
        result = VersionSelectionResult(version="3.12")
        assert result.version == "3.12"
        assert result.path == ""
        assert result.source == ""
        assert result.use_spack is False

    def test_with_all_values(self) -> None:
        """Test VersionSelectionResult with all values."""
        result = VersionSelectionResult(
            version="3.14.2",
            path="/usr/bin/python3.14",
            source="system_path",
            use_spack=False,
        )
        assert result.version == "3.14.2"
        assert result.path == "/usr/bin/python3.14"
        assert result.source == "system_path"
        assert result.use_spack is False

    def test_spack_source_sets_use_spack(self) -> None:
        """Test that spack source correctly sets use_spack."""
        result = VersionSelectionResult(
            version="3.12.12",
            path="/home/user/.spack/opt/python-3.12.12/bin/python",
            source="spack_installed",
            use_spack=True,
        )
        assert result.use_spack is True


class TestTemplateVersionSelections:
    """Tests for TemplateVersionSelections dataclass."""

    def test_default_all_none(self) -> None:
        """Test that all selections default to None."""
        selections = TemplateVersionSelections()
        assert selections.python is None
        assert selections.gcc is None
        assert selections.llvm is None
        assert selections.cmake is None
        assert selections.ninja is None
        assert selections.node is None
        assert selections.ruby is None
        assert selections.openjdk is None
        assert selections.graphviz is None
        assert selections.plantuml is None

    def test_to_template_context_empty(self) -> None:
        """Test to_template_context with no selections."""
        selections = TemplateVersionSelections()
        context = selections.to_template_context()
        assert context == {}

    def test_to_template_context_python(self) -> None:
        """Test to_template_context with Python selection."""
        selections = TemplateVersionSelections(
            python=VersionSelectionResult(
                version="3.14.2",
                path="/usr/bin/python3.14",
                source="system_path",
                use_spack=False,
            )
        )
        context = selections.to_template_context()

        assert context["_python_version"] == "3.14.2"
        assert context["__python_path__"] == "/usr/bin/python3.14"
        assert context["__python_use_spack__"] == "false"

    def test_to_template_context_python_with_spack(self) -> None:
        """Test to_template_context with Python from Spack."""
        selections = TemplateVersionSelections(
            python=VersionSelectionResult(
                version="3.12.12",
                path="/home/user/.spack/opt/python-3.12.12/bin/python",
                source="spack_installed",
                use_spack=True,
            )
        )
        context = selections.to_template_context()

        assert context["_python_version"] == "3.12.12"
        assert (
            context["__python_path__"]
            == "/home/user/.spack/opt/python-3.12.12/bin/python"
        )
        assert context["__python_use_spack__"] == "true"

    def test_to_template_context_node(self) -> None:
        """Test to_template_context with Node.js selection."""
        selections = TemplateVersionSelections(
            node=VersionSelectionResult(
                version="20.11.0",
                path="/usr/bin/node",
                source="system_path",
                use_spack=False,
            )
        )
        context = selections.to_template_context()

        assert context["_node_version"] == "20.11.0"
        assert context["__node_path__"] == "/usr/bin/node"
        assert context["__node_use_spack__"] == "false"

    def test_to_template_context_cpp_tools(self) -> None:
        """Test to_template_context with C++ tool selections."""
        selections = TemplateVersionSelections(
            gcc=VersionSelectionResult(version="14.2.0", source="system_path"),
            llvm=VersionSelectionResult(version="18.1.0", source="spack_installed"),
            cmake=VersionSelectionResult(version="3.28.0", source="system_path"),
            ninja=VersionSelectionResult(version="1.11.1", source="system_path"),
        )
        context = selections.to_template_context()

        assert context["_gcc_version"] == "14.2.0"
        assert context["_llvm_version"] == "18.1.0"
        assert context["_cmake_version"] == "3.28.0"
        assert context["_ninja_version"] == "1.11.1"

    def test_use_spack_property_false(self) -> None:
        """Test use_spack property when no Spack selections."""
        selections = TemplateVersionSelections(
            python=VersionSelectionResult(
                version="3.14.2",
                source="system_path",
                use_spack=False,
            )
        )
        assert selections.use_spack is False

    def test_use_spack_property_true(self) -> None:
        """Test use_spack property when any selection uses Spack."""
        selections = TemplateVersionSelections(
            python=VersionSelectionResult(
                version="3.12.12",
                source="spack_installed",
                use_spack=True,
            )
        )
        assert selections.use_spack is True

    def test_use_spack_property_mixed(self) -> None:
        """Test use_spack property with mixed selections."""
        selections = TemplateVersionSelections(
            python=VersionSelectionResult(
                version="3.14.2",
                source="system_path",
                use_spack=False,
            ),
            gcc=VersionSelectionResult(
                version="14.2.0",
                source="spack_installed",
                use_spack=True,
            ),
        )
        assert selections.use_spack is True


class TestVersionSelectionPrompter:
    """Tests for VersionSelectionPrompter class."""

    def test_init_default_console(self) -> None:
        """Test default console is created."""
        prompter = VersionSelectionPrompter()
        assert isinstance(prompter.console, Console)

    def test_init_custom_console(self) -> None:
        """Test custom console is used."""
        console = Console()
        prompter = VersionSelectionPrompter(console=console)
        assert prompter.console is console

    def test_init_finds_version_discovery_path(self) -> None:
        """Test that version_discovery_path is set."""
        prompter = VersionSelectionPrompter()
        # The path should be set (may or may not exist depending on environment)
        assert prompter.version_discovery_path is not None

    def test_init_custom_version_discovery_path(self) -> None:
        """Test custom version_discovery_path is used."""
        custom_path = Path("/custom/path")
        prompter = VersionSelectionPrompter(version_discovery_path=custom_path)
        assert prompter.version_discovery_path == custom_path


class TestVersionSelectionPrompterPromptForTemplate:
    """Tests for VersionSelectionPrompter.prompt_for_template method."""

    @pytest.fixture
    def python_template(self) -> TemplateInfo:
        """Create a simple-python-1 template for testing."""
        return TemplateInfo(
            name="simple-python-1",
            path=Path("/templates/simple-python-1"),
            description="Simple Python project",
            category=TemplateCategory.PYTHON,
            variables={},
        )

    @pytest.fixture
    def cpp_template(self) -> TemplateInfo:
        """Create a simple-cpp23 template for testing."""
        return TemplateInfo(
            name="simple-cpp23",
            path=Path("/templates/simple-cpp23"),
            description="C++23 project",
            category=TemplateCategory.CPP,
            variables={},
        )

    @pytest.fixture
    def slidev_template(self) -> TemplateInfo:
        """Create a slidev-presentation template for testing."""
        return TemplateInfo(
            name="slidev-presentation",
            path=Path("/templates/slidev-presentation"),
            description="Slidev presentation",
            category=TemplateCategory.PRESENTATION,
            variables={},
        )

    @patch.object(
        VersionSelectionPrompter,
        "_run_version_discovery_interactive",
    )
    def test_python_template_prompts_for_python(
        self,
        mock_run: MagicMock,
        python_template: TemplateInfo,
    ) -> None:
        """Test that Python template prompts for Python version."""
        mock_run.return_value = VersionSelectionResult(
            version="3.14.2",
            path="/usr/bin/python3.14",
            source="system_path",
        )

        prompter = VersionSelectionPrompter()
        selections = prompter.prompt_for_template(python_template)

        assert selections.python is not None
        assert selections.python.version == "3.14.2"
        mock_run.assert_called_once()

        # Verify the call was for Python
        call_kwargs = mock_run.call_args[1]
        assert call_kwargs["tool_name"] == "python"
        assert call_kwargs["constraint"] == ">=3.12"

    @patch.object(
        VersionSelectionPrompter,
        "_run_version_discovery_interactive",
    )
    def test_cpp_template_prompts_for_all_cpp_tools(
        self,
        mock_run: MagicMock,
        cpp_template: TemplateInfo,
    ) -> None:
        """Test that C++ template prompts for all C++ tools."""
        mock_run.side_effect = [
            VersionSelectionResult(version="14.2.0", source="system_path"),  # gcc
            VersionSelectionResult(version="18.1.0", source="system_path"),  # llvm
            VersionSelectionResult(version="3.28.0", source="system_path"),  # cmake
            VersionSelectionResult(version="1.11.1", source="system_path"),  # ninja
        ]

        prompter = VersionSelectionPrompter()
        selections = prompter.prompt_for_template(cpp_template)

        assert selections.gcc is not None
        assert selections.llvm is not None
        assert selections.cmake is not None
        assert selections.ninja is not None
        assert mock_run.call_count == 4

    @patch.object(
        VersionSelectionPrompter,
        "_run_version_discovery_interactive",
    )
    def test_slidev_template_prompts_for_node(
        self,
        mock_run: MagicMock,
        slidev_template: TemplateInfo,
    ) -> None:
        """Test that Slidev template prompts for Node.js."""
        mock_run.return_value = VersionSelectionResult(
            version="20.11.0",
            path="/usr/bin/node",
            source="system_path",
        )

        prompter = VersionSelectionPrompter()
        selections = prompter.prompt_for_template(slidev_template)

        assert selections.node is not None
        assert selections.node.version == "20.11.0"
        mock_run.assert_called_once()

        # Verify the call was for Node.js
        call_kwargs = mock_run.call_args[1]
        assert call_kwargs["tool_name"] == "node-js"
        assert call_kwargs["constraint"] == ">=18"

    @patch.object(
        VersionSelectionPrompter,
        "_run_version_discovery_interactive",
    )
    def test_unknown_template_returns_empty_selections(
        self,
        mock_run: MagicMock,
    ) -> None:
        """Test that unknown template returns empty selections."""
        template = TemplateInfo(
            name="unknown-template",
            path=Path("/templates/unknown"),
            description="Unknown",
            category=TemplateCategory.SHELL,
            variables={},
        )

        prompter = VersionSelectionPrompter()
        selections = prompter.prompt_for_template(template)

        # No prompts should be made for unknown templates
        mock_run.assert_not_called()
        assert selections.python is None
        assert selections.node is None


class TestVersionSelectionIntegration:
    """Integration tests for version selection with adapters."""

    def test_python_selections_create_project_config(self, tmp_path: Path) -> None:
        """Test that Python selections result in .project-config creation."""
        from monorepo_builder.core.models import SubprojectConfig
        from monorepo_builder.templates.adapters import PythonTemplateAdapter

        # Create subproject directory
        subproject_path = tmp_path / "lib-core"
        subproject_path.mkdir()

        # Create config with version selection context
        config = SubprojectConfig(
            name="lib-core",
            template="simple-python-1",
            path=Path("lib-core"),
            template_context={
                "__python_path__": "/usr/bin/python3.14",
                "__python_use_spack__": "false",
            },
        )

        # Adapt the subproject
        adapter = PythonTemplateAdapter()
        adapter.adapt(subproject_path, config, tmp_path)

        # Verify .project-config was created
        project_config_path = subproject_path / ".project-config"
        assert project_config_path.exists()

        content = project_config_path.read_text()
        assert 'PYTHON_PATH="/usr/bin/python3.14"' in content
        assert 'USE_SPACK="false"' in content

    def test_python_selections_with_spack(self, tmp_path: Path) -> None:
        """Test that Python selections with Spack create correct .project-config."""
        from monorepo_builder.core.models import SubprojectConfig
        from monorepo_builder.templates.adapters import PythonTemplateAdapter

        subproject_path = tmp_path / "lib-core"
        subproject_path.mkdir()

        config = SubprojectConfig(
            name="lib-core",
            template="simple-python-1",
            path=Path("lib-core"),
            template_context={
                "__python_path__": "/home/user/.spack/opt/python-3.12.12/bin/python",
                "__python_use_spack__": "true",
            },
        )

        adapter = PythonTemplateAdapter()
        adapter.adapt(subproject_path, config, tmp_path)

        project_config_path = subproject_path / ".project-config"
        assert project_config_path.exists()

        content = project_config_path.read_text()
        assert (
            'PYTHON_PATH="/home/user/.spack/opt/python-3.12.12/bin/python"' in content
        )
        assert 'USE_SPACK="true"' in content

    def test_no_version_selection_skips_project_config(self, tmp_path: Path) -> None:
        """Test that missing version selection skips .project-config creation."""
        from monorepo_builder.core.models import SubprojectConfig
        from monorepo_builder.templates.adapters import PythonTemplateAdapter

        subproject_path = tmp_path / "lib-core"
        subproject_path.mkdir()

        # Config without version selection context
        config = SubprojectConfig(
            name="lib-core",
            template="simple-python-1",
            path=Path("lib-core"),
            template_context={},
        )

        adapter = PythonTemplateAdapter()
        adapter.adapt(subproject_path, config, tmp_path)

        # .project-config should NOT be created
        project_config_path = subproject_path / ".project-config"
        assert not project_config_path.exists()

    def test_node_selections_create_project_config(self, tmp_path: Path) -> None:
        """Test that Node.js selections result in .project-config creation."""
        from monorepo_builder.core.models import SubprojectConfig
        from monorepo_builder.templates.adapters import PresentationTemplateAdapter

        subproject_path = tmp_path / "slides"
        subproject_path.mkdir()

        config = SubprojectConfig(
            name="slides",
            template="slidev-presentation",
            path=Path("slides"),
            template_context={
                "__node_path__": "/usr/bin/node",
                "__node_use_spack__": "false",
            },
        )

        adapter = PresentationTemplateAdapter()
        adapter.adapt(subproject_path, config, tmp_path)

        project_config_path = subproject_path / ".project-config"
        assert project_config_path.exists()

        content = project_config_path.read_text()
        assert 'NODE_PATH="/usr/bin/node"' in content
        assert 'USE_SPACK="false"' in content


class TestDifferentVersionsPerSubproject:
    """Tests verifying different subprojects can have different versions.

    This test class specifically addresses the requirement that when adding
    multiple subprojects to a monorepo, each can have its own tool version.
    """

    def test_two_python_subprojects_different_versions(self, tmp_path: Path) -> None:
        """Test that two Python subprojects can have different Python versions.

        This replicates the scenario from the user interaction:
        - simple subproject: Python 3.14.2
        - cli subproject: Python 3.13.11
        """
        from monorepo_builder.core.models import SubprojectConfig
        from monorepo_builder.templates.adapters import PythonTemplateAdapter

        monorepo_path = tmp_path / "my-monorepo"
        monorepo_path.mkdir()

        # Create first subproject with Python 3.14
        simple_path = monorepo_path / "lib" / "simple"
        simple_path.mkdir(parents=True)

        simple_config = SubprojectConfig(
            name="simple",
            template="simple-python-1",
            path=Path("lib/simple"),
            template_context={
                "__python_path__": "/usr/bin/python3.14",
                "__python_use_spack__": "false",
            },
        )

        adapter = PythonTemplateAdapter()
        adapter.adapt(simple_path, simple_config, monorepo_path)

        # Create second subproject with Python 3.13
        cli_path = monorepo_path / "cli"
        cli_path.mkdir()

        cli_config = SubprojectConfig(
            name="cli",
            template="simple-python-1",
            path=Path("cli"),
            template_context={
                "__python_path__": "/usr/bin/python3.13",
                "__python_use_spack__": "false",
            },
        )

        adapter.adapt(cli_path, cli_config, monorepo_path)

        # Verify each subproject has its own .project-config
        simple_config_path = simple_path / ".project-config"
        cli_config_path = cli_path / ".project-config"

        assert simple_config_path.exists()
        assert cli_config_path.exists()

        # Verify different Python paths
        simple_content = simple_config_path.read_text()
        cli_content = cli_config_path.read_text()

        assert 'PYTHON_PATH="/usr/bin/python3.14"' in simple_content
        assert 'PYTHON_PATH="/usr/bin/python3.13"' in cli_content

    def test_mixed_spack_and_system_python(self, tmp_path: Path) -> None:
        """Test that one subproject can use Spack Python and another system Python."""
        from monorepo_builder.core.models import SubprojectConfig
        from monorepo_builder.templates.adapters import PythonTemplateAdapter

        monorepo_path = tmp_path / "my-monorepo"
        monorepo_path.mkdir()

        # First subproject: system Python
        lib_path = monorepo_path / "lib"
        lib_path.mkdir()

        lib_config = SubprojectConfig(
            name="lib",
            template="simple-python-1",
            path=Path("lib"),
            template_context={
                "__python_path__": "/usr/bin/python3.12",
                "__python_use_spack__": "false",
            },
        )

        adapter = PythonTemplateAdapter()
        adapter.adapt(lib_path, lib_config, monorepo_path)

        # Second subproject: Spack Python
        app_path = monorepo_path / "app"
        app_path.mkdir()

        app_config = SubprojectConfig(
            name="app",
            template="simple-python-1",
            path=Path("app"),
            template_context={
                "__python_path__": "/home/user/.spack/opt/python-3.12.12/bin/python",
                "__python_use_spack__": "true",
            },
        )

        adapter.adapt(app_path, app_config, monorepo_path)

        # Verify different USE_SPACK settings
        lib_content = (lib_path / ".project-config").read_text()
        app_content = (app_path / ".project-config").read_text()

        assert 'USE_SPACK="false"' in lib_content
        assert 'USE_SPACK="true"' in app_content
