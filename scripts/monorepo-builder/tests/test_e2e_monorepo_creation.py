"""End-to-end tests for monorepo creation and add-subproject.

These tests verify the complete monorepo creation workflow,
including the scenario from the user interaction where:
- A monorepo is created with two subprojects
- One subproject has a path different from its name (e.g., lib at lib/simple)
- Dependencies are configured between subprojects
- The generated justfile should work with `just setup`

Additionally, tests verify the add-subproject workflow:
- Adding subprojects to an existing monorepo
- Template source detection from metadata and fallback
- Environment tool compatibility checking
- Root file updates after adding subprojects
"""

from __future__ import annotations

import subprocess
import tempfile
from collections.abc import Generator
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock

import pytest

from monorepo_builder.config.justfile_processor import JustfileProcessor
from monorepo_builder.core.builder import MonorepoBuilder
from monorepo_builder.core.models import (
    EnvironmentConfig,
    MonorepoConfig,
    SubprojectConfig,
)
from monorepo_builder.templates.generator import GenerationResult

if TYPE_CHECKING:
    pass


class TestE2EMonorepoCreation:
    """End-to-end tests for monorepo creation workflow.

    These tests simulate the user interaction where:
    1. A monorepo named 'my-monorepo' is created
    2. Two subprojects are added:
       - 'lib' at path 'lib/simple' (using simple-python-1 template)
       - 'cli' at path 'cli' (using simple-python-1 template)
    3. 'cli' depends on 'lib'
    4. The generated justfile should have correct module declarations
    """

    @pytest.fixture
    def temp_monorepo_dir(self) -> Generator[Path, None, None]:
        """Create a temporary directory for the monorepo."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def sample_config_with_nested_path(self, temp_monorepo_dir: Path) -> MonorepoConfig:
        """Create a config matching the user's interaction.

        This config has:
        - lib subproject at path lib/simple (path differs from name)
        - cli subproject at path cli (path matches name)
        - cli depends on lib
        """
        return MonorepoConfig(
            name="my-monorepo",
            path=temp_monorepo_dir / "my-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="lib",
                    template="simple-python-1",
                    path=Path("lib/simple"),
                    dependencies=[],
                    template_context={
                        "project_description": "A simple Python project",
                        "author_name": "Adam Ryczkowski",
                        "author_email": "adam@statystyka.net",
                    },
                ),
                SubprojectConfig(
                    name="cli",
                    template="simple-python-1",
                    path=Path("cli"),
                    dependencies=["lib"],
                    template_context={
                        "project_description": "A simple Python project",
                        "author_name": "Adam Ryczkowski",
                        "author_email": "adam@statystyka.net",
                    },
                ),
            ],
            environment=EnvironmentConfig(
                python_version="3.12",
                use_mise=True,
                use_spack=False,
            ),
        )

    def test_justfile_module_declarations_with_nested_path(
        self, sample_config_with_nested_path: MonorepoConfig
    ) -> None:
        """Test that justfile generates correct module declarations for nested paths.

        When a subproject has a path different from its name (e.g., 'lib' at 'lib/simple'),
        the justfile should use the path syntax: mod lib 'lib/simple'

        This test verifies the fix for the error:
        "Could not find source file for module `lib`"
        """
        processor = JustfileProcessor()
        justfile_content = processor.generate_root_justfile(
            sample_config_with_nested_path
        )

        # The justfile should contain module declarations
        # For 'lib' at path 'lib/simple', it should be: mod lib 'lib/simple'
        # For 'cli' at path 'cli', it can be just: mod cli
        assert "mod lib" in justfile_content
        assert "mod cli" in justfile_content

        # Check that the path is specified for the nested subproject
        # The module declaration should include the path when it differs from the name
        lines = justfile_content.split("\n")
        lib_mod_line = next(
            (line for line in lines if line.strip().startswith("mod lib")), None
        )
        cli_mod_line = next(
            (line for line in lines if line.strip().startswith("mod cli")), None
        )

        assert lib_mod_line is not None, "mod lib declaration not found"
        assert cli_mod_line is not None, "mod cli declaration not found"

        # The lib module should have a path since lib/simple != lib
        # Expected: mod lib 'lib/simple'
        # This is the bug we're testing for - currently it generates just "mod lib"
        # which causes "Could not find source file for module `lib`"
        if "lib/simple" not in lib_mod_line:
            pytest.fail(
                f"Expected 'mod lib' to include path 'lib/simple' but got: {lib_mod_line!r}\n"
                "This causes 'Could not find source file for module `lib`' error when running 'just setup'"
            )

    def test_justfile_syntax_validity(
        self, sample_config_with_nested_path: MonorepoConfig, temp_monorepo_dir: Path
    ) -> None:
        """Test that the generated justfile has valid syntax.

        Uses `just --fmt --check` to validate the justfile syntax.
        Note: We create stub files for imports/modules since we're testing
        syntax in isolation.
        """
        processor = JustfileProcessor()
        justfile_content = processor.generate_root_justfile(
            sample_config_with_nested_path
        )

        # Write the justfile to a temporary location
        justfile_path = temp_monorepo_dir / "justfile"
        justfile_path.write_text(justfile_content, encoding="utf-8")

        # Create stub files for imports and modules so just can parse the file
        scripts_dir = temp_monorepo_dir / "scripts"
        scripts_dir.mkdir(exist_ok=True)
        (scripts_dir / "common.just").write_text(
            "# Stub common.just\n", encoding="utf-8"
        )

        # Create stub justfiles for each subproject module
        for subproject in sample_config_with_nested_path.subprojects:
            subproject_dir = temp_monorepo_dir / subproject.path
            subproject_dir.mkdir(parents=True, exist_ok=True)
            (subproject_dir / "justfile").write_text(
                f"# Stub justfile for {subproject.name}\n", encoding="utf-8"
            )

        # Check if just is available
        try:
            result = subprocess.run(
                ["just", "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode != 0:
                pytest.skip("just command not available")
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pytest.skip("just command not available")

        # Validate justfile syntax using --fmt --check
        # Note: --fmt requires --unstable flag
        result = subprocess.run(
            ["just", "--unstable", "--fmt", "--check", "-f", str(justfile_path)],
            capture_output=True,
            text=True,
            timeout=10,
        )

        # Note: --fmt --check returns non-zero if formatting would change,
        # but we're mainly checking for syntax errors.
        # "Formatted justfile differs from original" is not a syntax error.
        # Actual syntax errors contain patterns like "error:" followed by
        # specific error messages (not just formatting differences).
        stderr_lower = result.stderr.lower()
        if "error" in stderr_lower:
            # Ignore formatting difference messages - they're not syntax errors
            if "formatted justfile differs" not in stderr_lower:
                pytest.fail(f"Justfile has syntax errors:\n{result.stderr}")

    def test_full_monorepo_creation_with_mocked_templates(
        self, sample_config_with_nested_path: MonorepoConfig, temp_monorepo_dir: Path
    ) -> None:
        """Test full monorepo creation with mocked template generation.

        This test verifies the complete workflow:
        1. Create monorepo directory structure
        2. Generate subprojects (mocked)
        3. Generate root files
        4. Verify the justfile has correct module declarations
        """
        config = sample_config_with_nested_path

        # Create mock discovery
        mock_discovery = MagicMock()
        mock_template = MagicMock()
        mock_template.name = "simple-python-1"
        mock_discovery.discover_templates.return_value = [mock_template]

        # Create mock generator that creates the subproject directories
        def mock_generate_subproject(
            config: SubprojectConfig,
            monorepo_path: Path,
            overwrite: bool = False,
            accept_hooks: bool = True,
        ) -> GenerationResult:
            # Create the subproject directory with a justfile
            subproject_path = monorepo_path / config.path
            subproject_path.mkdir(parents=True, exist_ok=True)

            # Create a minimal justfile in the subproject
            justfile_content = f"""\
# Justfile for {config.name}

setup:
    @echo "Setting up {config.name}"

test:
    @echo "Testing {config.name}"

clean:
    @echo "Cleaning {config.name}"
"""
            (subproject_path / "justfile").write_text(
                justfile_content, encoding="utf-8"
            )

            return GenerationResult(
                success=True,
                output_path=subproject_path,
                template_name=config.template,
            )

        mock_generator = MagicMock()
        mock_generator.generate_subproject.side_effect = mock_generate_subproject

        # Create the builder with mocked components
        builder = MonorepoBuilder(
            discovery=mock_discovery,
            generator=mock_generator,
        )

        # Create the monorepo
        result = builder.create_monorepo(config, show_progress=False)

        assert result.success, f"Monorepo creation failed: {result.errors}"
        assert result.monorepo_path is not None
        assert result.monorepo_path.exists()

        # Verify the justfile exists and has correct content
        justfile_path = result.monorepo_path / "justfile"
        assert justfile_path.exists(), "Root justfile was not created"

        justfile_content = justfile_path.read_text(encoding="utf-8")

        # Verify module declarations
        assert "mod lib" in justfile_content
        assert "mod cli" in justfile_content

        # The critical check: lib module should have path since lib/simple != lib
        if "lib/simple" not in justfile_content:
            pytest.fail(
                "The justfile does not include the path for 'lib' module.\n"
                "Expected: mod lib 'lib/simple'\n"
                f"Actual justfile content:\n{justfile_content}\n\n"
                "This will cause 'Could not find source file for module `lib`' "
                "when running 'just setup'"
            )

        # Verify subproject directories exist
        lib_path = result.monorepo_path / "lib" / "simple"
        cli_path = result.monorepo_path / "cli"

        assert lib_path.exists(), f"lib subproject not created at {lib_path}"
        assert cli_path.exists(), f"cli subproject not created at {cli_path}"

        # Verify subproject justfiles exist
        assert (lib_path / "justfile").exists(), "lib justfile not created"
        assert (cli_path / "justfile").exists(), "cli justfile not created"

    def test_module_path_when_name_matches_path(self, temp_monorepo_dir: Path) -> None:
        """Test that module declarations don't include path when name matches path.

        When a subproject's path matches its name (e.g., 'cli' at 'cli'),
        the justfile can use the simple form: mod cli
        """
        config = MonorepoConfig(
            name="test-monorepo",
            path=temp_monorepo_dir / "test-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="cli",
                    template="simple-python-1",
                    path=Path("cli"),
                    dependencies=[],
                ),
            ],
        )

        processor = JustfileProcessor()
        justfile_content = processor.generate_root_justfile(config)

        # For 'cli' at path 'cli', either form is acceptable:
        # - mod cli
        # - mod cli 'cli'
        assert "mod cli" in justfile_content

    def test_module_path_with_deeply_nested_subproject(
        self, temp_monorepo_dir: Path
    ) -> None:
        """Test module declarations for deeply nested subproject paths.

        When a subproject has a deeply nested path (e.g., 'core' at 'libs/core/python'),
        the justfile must include the full path.
        """
        config = MonorepoConfig(
            name="test-monorepo",
            path=temp_monorepo_dir / "test-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="core",
                    template="simple-python-1",
                    path=Path("libs/core/python"),
                    dependencies=[],
                ),
            ],
        )

        processor = JustfileProcessor()
        justfile_content = processor.generate_root_justfile(config)

        # The module declaration must include the path
        # Expected: mod core 'libs/core/python'
        if "libs/core/python" not in justfile_content:
            pytest.fail(
                f"Expected 'mod core' to include path 'libs/core/python' but got:\n{justfile_content}"
            )


class TestJustfileModulePathGeneration:
    """Unit tests for justfile module path generation.

    These tests focus specifically on the module declaration generation
    in the JustfileProcessor.
    """

    def test_generate_module_declaration_simple_path(self) -> None:
        """Test module declaration when path matches name."""
        subproject = SubprojectConfig(
            name="mylib",
            template="simple-python-1",
            path=Path("mylib"),
        )

        # The module declaration can be simple when path == name
        # Either "mod mylib" or "mod mylib 'mylib'" is acceptable
        # but "mod mylib" is cleaner
        expected_simple = "mod mylib"
        expected_with_path = "mod mylib 'mylib'"

        # This is what the current implementation generates
        processor = JustfileProcessor()
        config = MonorepoConfig(
            name="test",
            path=Path("/tmp/test"),
            subprojects=[subproject],
        )
        content = processor.generate_root_justfile(config)

        assert expected_simple in content or expected_with_path in content

    def test_generate_module_declaration_nested_path(self) -> None:
        """Test module declaration when path differs from name."""
        subproject = SubprojectConfig(
            name="lib",
            template="simple-python-1",
            path=Path("lib/simple"),
        )

        # The module declaration MUST include the path when path != name
        # Expected: mod lib 'lib/simple'
        expected = "mod lib 'lib/simple'"

        processor = JustfileProcessor()
        config = MonorepoConfig(
            name="test",
            path=Path("/tmp/test"),
            subprojects=[subproject],
        )
        content = processor.generate_root_justfile(config)

        if expected not in content:
            # Find the actual mod lib line
            lines = content.split("\n")
            mod_line = next(
                (line for line in lines if line.strip().startswith("mod lib")),
                "NOT FOUND",
            )
            pytest.fail(
                f"Expected module declaration: {expected!r}\n"
                f"Actual module declaration: {mod_line!r}\n"
                "This is a bug: when subproject path differs from name, "
                "the path must be included in the module declaration."
            )

    def test_generate_module_declaration_multiple_subprojects(self) -> None:
        """Test module declarations for multiple subprojects with mixed paths."""
        config = MonorepoConfig(
            name="test",
            path=Path("/tmp/test"),
            subprojects=[
                SubprojectConfig(
                    name="lib",
                    template="simple-python-1",
                    path=Path("lib/simple"),
                    dependencies=[],
                ),
                SubprojectConfig(
                    name="cli",
                    template="simple-python-1",
                    path=Path("cli"),
                    dependencies=["lib"],
                ),
                SubprojectConfig(
                    name="core",
                    template="simple-python-1",
                    path=Path("libs/core"),
                    dependencies=[],
                ),
            ],
        )

        processor = JustfileProcessor()
        content = processor.generate_root_justfile(config)

        # lib at lib/simple -> mod lib 'lib/simple'
        # cli at cli -> mod cli (or mod cli 'cli')
        # core at libs/core -> mod core 'libs/core'

        if "lib/simple" not in content:
            pytest.fail("Expected 'mod lib' to include path 'lib/simple'")

        if "libs/core" not in content:
            pytest.fail("Expected 'mod core' to include path 'libs/core'")

        assert "mod cli" in content


class TestE2EVersionSelection:
    """End-to-end tests for version selection in monorepo creation.

    These tests verify that:
    1. Version selection prompts are integrated into subproject creation
    2. Each subproject can have its own tool version (e.g., different Python versions)
    3. .project-config files are created with the correct PYTHON_PATH and USE_SPACK
    4. The generated monorepo works with `just setup` using the selected versions
    """

    @pytest.fixture
    def temp_monorepo_dir(self) -> Generator[Path, None, None]:
        """Create a temporary directory for the monorepo."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def config_with_version_selections(self, temp_monorepo_dir: Path) -> MonorepoConfig:
        """Create a config with different Python versions for each subproject.

        This replicates the user scenario:
        - simple subproject: Python 3.14.2 from system path
        - cli subproject: Python 3.13.11 from system path
        """
        return MonorepoConfig(
            name="my-monorepo",
            path=temp_monorepo_dir / "my-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="simple",
                    template="simple-python-1",
                    path=Path("lib/simple"),
                    dependencies=[],
                    template_context={
                        "project_description": "A simple Python project",
                        "author_name": "Adam Ryczkowski",
                        "author_email": "adam@statystyka.net",
                        # Version selection context
                        "__python_path__": "/usr/bin/python3.14",
                        "__python_use_spack__": "false",
                    },
                ),
                SubprojectConfig(
                    name="cli",
                    template="simple-python-1",
                    path=Path("cli"),
                    dependencies=["simple"],
                    template_context={
                        "project_description": "A CLI application",
                        "author_name": "Adam Ryczkowski",
                        "author_email": "adam@statystyka.net",
                        # Different Python version
                        "__python_path__": "/usr/bin/python3.13",
                        "__python_use_spack__": "false",
                    },
                ),
            ],
            environment=EnvironmentConfig(
                python_version="3.12",
                use_mise=True,
                use_spack=False,
            ),
        )

    def test_project_config_created_for_each_subproject(
        self,
        config_with_version_selections: MonorepoConfig,
        temp_monorepo_dir: Path,
    ) -> None:
        """Test that .project-config is created for each subproject.

        Each subproject should have its own .project-config file with
        the Python path and Spack settings from the version selection.
        """
        from monorepo_builder.templates.adapters import AdapterRegistry

        config = config_with_version_selections
        monorepo_path = config.path
        monorepo_path.mkdir(parents=True)

        # Create subproject directories and adapt them
        registry = AdapterRegistry()

        for subproject in config.subprojects:
            subproject_path = monorepo_path / subproject.path
            subproject_path.mkdir(parents=True, exist_ok=True)

            # Adapt the subproject (this should create .project-config)
            registry.adapt_subproject(subproject_path, subproject, monorepo_path)

        # Verify .project-config files exist
        simple_config = monorepo_path / "lib" / "simple" / ".project-config"
        cli_config = monorepo_path / "cli" / ".project-config"

        assert simple_config.exists(), ".project-config not created for simple"
        assert cli_config.exists(), ".project-config not created for cli"

    def test_project_config_has_correct_python_paths(
        self,
        config_with_version_selections: MonorepoConfig,
        temp_monorepo_dir: Path,
    ) -> None:
        """Test that .project-config files have correct Python paths.

        Each subproject should have its own Python path:
        - simple: /usr/bin/python3.14
        - cli: /usr/bin/python3.13
        """
        from monorepo_builder.templates.adapters import AdapterRegistry

        config = config_with_version_selections
        monorepo_path = config.path
        monorepo_path.mkdir(parents=True)

        registry = AdapterRegistry()

        for subproject in config.subprojects:
            subproject_path = monorepo_path / subproject.path
            subproject_path.mkdir(parents=True, exist_ok=True)
            registry.adapt_subproject(subproject_path, subproject, monorepo_path)

        # Read and verify .project-config contents
        simple_content = (
            monorepo_path / "lib" / "simple" / ".project-config"
        ).read_text()
        cli_content = (monorepo_path / "cli" / ".project-config").read_text()

        # Verify different Python paths
        assert 'PYTHON_PATH="/usr/bin/python3.14"' in simple_content
        assert 'PYTHON_PATH="/usr/bin/python3.13"' in cli_content

        # Verify USE_SPACK settings
        assert 'USE_SPACK="false"' in simple_content
        assert 'USE_SPACK="false"' in cli_content

    def test_project_config_with_spack_python(
        self,
        temp_monorepo_dir: Path,
    ) -> None:
        """Test .project-config with Spack-installed Python.

        When a subproject uses Spack Python, USE_SPACK should be "true".
        """
        from monorepo_builder.templates.adapters import AdapterRegistry

        config = MonorepoConfig(
            name="spack-monorepo",
            path=temp_monorepo_dir / "spack-monorepo",
            subprojects=[
                SubprojectConfig(
                    name="lib",
                    template="simple-python-1",
                    path=Path("lib"),
                    template_context={
                        "__python_path__": "/home/user/.spack/opt/python-3.12.12/bin/python",
                        "__python_use_spack__": "true",
                    },
                ),
            ],
        )

        monorepo_path = config.path
        monorepo_path.mkdir(parents=True)

        registry = AdapterRegistry()
        subproject = config.subprojects[0]
        subproject_path = monorepo_path / subproject.path
        subproject_path.mkdir(parents=True)

        registry.adapt_subproject(subproject_path, subproject, monorepo_path)

        # Verify .project-config
        content = (subproject_path / ".project-config").read_text()
        assert (
            'PYTHON_PATH="/home/user/.spack/opt/python-3.12.12/bin/python"' in content
        )
        assert 'USE_SPACK="true"' in content

    def test_full_monorepo_with_version_selections(
        self,
        config_with_version_selections: MonorepoConfig,
        temp_monorepo_dir: Path,
    ) -> None:
        """Test full monorepo creation with version selections.

        This test simulates the complete workflow with mocked template
        generation but real adapter processing.
        """
        from monorepo_builder.templates.adapters import AdapterRegistry

        config = config_with_version_selections

        # Create mock discovery
        mock_discovery = MagicMock()
        mock_template = MagicMock()
        mock_template.name = "simple-python-1"
        mock_discovery.discover_templates.return_value = [mock_template]

        # Create mock generator that creates subproject directories
        # and applies adapters (which create .project-config)
        registry = AdapterRegistry()

        def mock_generate_subproject(
            config: SubprojectConfig | None = None,
            monorepo_path: Path | None = None,
            overwrite: bool = False,
            accept_hooks: bool = True,
            **kwargs: Any,
        ) -> GenerationResult:
            # Handle both positional and keyword arguments
            subproject_config = config
            if subproject_config is None:
                raise ValueError("config is required")
            if monorepo_path is None:
                raise ValueError("monorepo_path is required")
            subproject_path = monorepo_path / subproject_config.path
            subproject_path.mkdir(parents=True, exist_ok=True)

            # Create minimal justfile
            justfile_content = f"""\
# Justfile for {subproject_config.name}

setup:
    @echo "Setting up {subproject_config.name}"
"""
            (subproject_path / "justfile").write_text(justfile_content)

            # Apply adapter (this creates .project-config)
            registry.adapt_subproject(subproject_path, subproject_config, monorepo_path)

            return GenerationResult(
                success=True,
                output_path=subproject_path,
                template_name=subproject_config.template,
            )

        mock_generator = MagicMock()
        mock_generator.generate_subproject.side_effect = mock_generate_subproject

        # Create the builder
        builder = MonorepoBuilder(
            discovery=mock_discovery,
            generator=mock_generator,
        )

        # Create the monorepo
        result = builder.create_monorepo(config, show_progress=False)

        assert result.success, f"Monorepo creation failed: {result.errors}"
        assert result.monorepo_path is not None

        # Verify .project-config files were created with correct content
        simple_config = result.monorepo_path / "lib" / "simple" / ".project-config"
        cli_config = result.monorepo_path / "cli" / ".project-config"

        assert simple_config.exists()
        assert cli_config.exists()

        simple_content = simple_config.read_text()
        cli_content = cli_config.read_text()

        # Different Python versions
        assert "/usr/bin/python3.14" in simple_content
        assert "/usr/bin/python3.13" in cli_content


class TestE2EAddSubproject:
    """End-to-end tests for adding subprojects to existing monorepos.

    These tests verify the complete add-subproject workflow:
    1. Template source detection from metadata and fallback
    2. Adding a new subproject to an existing monorepo
    3. Root file updates (justfile, pre-commit, metadata)
    4. Environment tool compatibility checking
    """

    @pytest.fixture
    def temp_dir(self) -> Generator[Path, None, None]:
        """Create a temporary directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def existing_monorepo(self, temp_dir: Path) -> Path:
        """Create an existing monorepo with one subproject."""
        import yaml

        monorepo_path = temp_dir / "my-monorepo"
        monorepo_path.mkdir()

        # Create .monorepo.yaml with template_source
        templates_dir = temp_dir / "templates"
        templates_dir.mkdir()

        metadata = {
            "version": "1.1",
            "name": "my-monorepo",
            "created_with": "cookiecutters-monorepo-builder",
            "created_at": "2025-01-09T12:00:00Z",
            "template_source": {
                "type": "local",
                "path": str(templates_dir),
            },
            "projects": {
                "lib-core": {
                    "template": "simple-python-1",
                    "path": "lib-core",
                    "dependencies": [],
                    "environment": {"tools": ["mise"]},
                }
            },
            "environment": {
                "python_version": "3.12",
                "use_spack": False,
                "use_mise": True,
            },
        }

        with open(monorepo_path / ".monorepo.yaml", "w") as f:
            yaml.dump(metadata, f)

        # Create existing subproject
        lib_core = monorepo_path / "lib-core"
        lib_core.mkdir()
        (lib_core / "justfile").write_text(
            "# lib-core justfile\nsetup:\n    @echo setup"
        )

        # Create root justfile
        (monorepo_path / "justfile").write_text(
            "# Root justfile\nmod lib-core 'lib-core'\n"
        )

        # Create scripts directory
        scripts_dir = monorepo_path / "scripts"
        scripts_dir.mkdir()
        (scripts_dir / "common.just").write_text("# Common recipes\n")

        return monorepo_path

    @pytest.fixture
    def mock_templates_dir(self, temp_dir: Path) -> Path:
        """Create a mock templates directory with a simple template."""
        import json

        templates_dir = temp_dir / "templates"
        templates_dir.mkdir(exist_ok=True)

        # Create simple-python-1 template
        template_dir = templates_dir / "simple-python-1"
        template_dir.mkdir()

        cookiecutter_json = {
            "project_name": "my-project",
            "_project_slug": "{{ cookiecutter.project_name|lower|replace(' ', '-') }}",
            "project_description": "A simple Python project",
            "author_name": "Author",
            "author_email": "author@example.com",
        }
        with open(template_dir / "cookiecutter.json", "w") as f:
            json.dump(cookiecutter_json, f)

        # Create template output directory
        output_dir = template_dir / "{{cookiecutter._project_slug}}"
        output_dir.mkdir()
        (output_dir / "README.md").write_text("# {{ cookiecutter.project_name }}")
        (output_dir / "justfile").write_text("# Justfile\nsetup:\n    @echo setup")

        return templates_dir

    def test_template_source_detection_from_metadata(
        self, existing_monorepo: Path
    ) -> None:
        """Test that template source is detected from .monorepo.yaml."""
        from monorepo_builder.metadata.reader import MetadataReader
        from monorepo_builder.templates.source_detector import TemplateSourceDetector

        # Read metadata
        reader = MetadataReader()
        metadata = reader.read(existing_monorepo)

        # Detect template source
        detector = TemplateSourceDetector()
        source = detector.detect(metadata)

        assert source is not None
        assert source.type == "local"
        assert source.path is not None
        assert "templates" in source.path

    def test_template_source_fallback(
        self, temp_dir: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test fallback to standard location when metadata has no source."""

        from monorepo_builder.core.models import MonorepoMetadata
        from monorepo_builder.templates.source_detector import TemplateSourceDetector

        # Create fallback templates directory
        fallback_dir = temp_dir / "fallback" / "templates"
        fallback_dir.mkdir(parents=True)

        monkeypatch.setattr(
            "monorepo_builder.templates.source_detector.FALLBACK_TEMPLATES_PATH",
            fallback_dir,
        )

        # Create metadata without template_source
        metadata = MonorepoMetadata(
            name="test-monorepo",
            projects={},
        )

        # Detect template source - should use fallback
        detector = TemplateSourceDetector()
        source = detector.detect(metadata)

        assert source.type == "local"
        assert source.path == str(fallback_dir)

    def test_add_subproject_updates_metadata(
        self, existing_monorepo: Path, mock_templates_dir: Path
    ) -> None:
        """Test that adding a subproject updates .monorepo.yaml."""
        import yaml

        from monorepo_builder.core.builder import MonorepoBuilder
        from monorepo_builder.core.models import SubprojectConfig
        from monorepo_builder.templates.generator import GenerationResult

        # Create mock discovery and generator
        mock_discovery = MagicMock()
        mock_template = MagicMock()
        mock_template.name = "simple-python-1"
        mock_discovery.discover_templates.return_value = [mock_template]

        def mock_generate(
            config: SubprojectConfig,
            monorepo_path: Path,
            overwrite: bool = False,
            accept_hooks: bool = True,
        ) -> GenerationResult:
            subproject_path = monorepo_path / config.path
            subproject_path.mkdir(parents=True, exist_ok=True)
            (subproject_path / "justfile").write_text(
                "# New subproject\nsetup:\n    @echo setup"
            )
            return GenerationResult(
                success=True,
                output_path=subproject_path,
                template_name=config.template,
            )

        mock_generator = MagicMock()
        mock_generator.generate_subproject.side_effect = mock_generate

        # Create builder and add subproject
        builder = MonorepoBuilder(
            discovery=mock_discovery,
            generator=mock_generator,
        )

        new_subproject = SubprojectConfig(
            name="app-main",
            template="simple-python-1",
            path=Path("app-main"),
            dependencies=["lib-core"],
        )

        result = builder.add_subproject(
            existing_monorepo,
            new_subproject,
        )

        assert result.success, f"Add subproject failed: {result.errors}"

        # Verify metadata was updated
        with open(existing_monorepo / ".monorepo.yaml") as f:
            updated_metadata = yaml.safe_load(f)

        assert "app-main" in updated_metadata["projects"]
        assert updated_metadata["projects"]["app-main"]["template"] == "simple-python-1"
        assert updated_metadata["projects"]["app-main"]["dependencies"] == ["lib-core"]

    def test_add_subproject_updates_justfile(
        self, existing_monorepo: Path, mock_templates_dir: Path
    ) -> None:
        """Test that adding a subproject updates the root justfile."""
        from monorepo_builder.core.builder import MonorepoBuilder
        from monorepo_builder.core.models import SubprojectConfig
        from monorepo_builder.templates.generator import GenerationResult

        # Create mock components
        mock_discovery = MagicMock()
        mock_template = MagicMock()
        mock_template.name = "simple-python-1"
        mock_discovery.discover_templates.return_value = [mock_template]

        def mock_generate(
            config: SubprojectConfig,
            monorepo_path: Path,
            overwrite: bool = False,
            accept_hooks: bool = True,
        ) -> GenerationResult:
            subproject_path = monorepo_path / config.path
            subproject_path.mkdir(parents=True, exist_ok=True)
            (subproject_path / "justfile").write_text(
                "# New subproject\nsetup:\n    @echo setup"
            )
            return GenerationResult(
                success=True,
                output_path=subproject_path,
                template_name=config.template,
            )

        mock_generator = MagicMock()
        mock_generator.generate_subproject.side_effect = mock_generate

        builder = MonorepoBuilder(
            discovery=mock_discovery,
            generator=mock_generator,
        )

        new_subproject = SubprojectConfig(
            name="app-main",
            template="simple-python-1",
            path=Path("app-main"),
            dependencies=[],
        )

        result = builder.add_subproject(
            existing_monorepo,
            new_subproject,
        )

        assert result.success

        # Verify justfile was updated
        justfile_content = (existing_monorepo / "justfile").read_text()
        assert "mod app-main" in justfile_content

    def test_add_subproject_with_nested_path(
        self, existing_monorepo: Path, mock_templates_dir: Path
    ) -> None:
        """Test adding a subproject with a nested path."""
        from monorepo_builder.core.builder import MonorepoBuilder
        from monorepo_builder.core.models import SubprojectConfig
        from monorepo_builder.templates.generator import GenerationResult

        mock_discovery = MagicMock()
        mock_template = MagicMock()
        mock_template.name = "simple-python-1"
        mock_discovery.discover_templates.return_value = [mock_template]

        def mock_generate(
            config: SubprojectConfig,
            monorepo_path: Path,
            overwrite: bool = False,
            accept_hooks: bool = True,
        ) -> GenerationResult:
            subproject_path = monorepo_path / config.path
            subproject_path.mkdir(parents=True, exist_ok=True)
            (subproject_path / "justfile").write_text(
                "# Nested subproject\nsetup:\n    @echo setup"
            )
            return GenerationResult(
                success=True,
                output_path=subproject_path,
                template_name=config.template,
            )

        mock_generator = MagicMock()
        mock_generator.generate_subproject.side_effect = mock_generate

        builder = MonorepoBuilder(
            discovery=mock_discovery,
            generator=mock_generator,
        )

        # Add subproject with nested path
        new_subproject = SubprojectConfig(
            name="utils",
            template="simple-python-1",
            path=Path("libs/utils"),
            dependencies=[],
        )

        result = builder.add_subproject(
            existing_monorepo,
            new_subproject,
        )

        assert result.success

        # Verify justfile has correct module declaration with path
        justfile_content = (existing_monorepo / "justfile").read_text()
        assert "libs/utils" in justfile_content

        # Verify directory was created
        assert (existing_monorepo / "libs" / "utils").exists()

    def test_add_subproject_detects_circular_dependency(
        self, existing_monorepo: Path, mock_templates_dir: Path
    ) -> None:
        """Test that circular dependencies are detected and raise an exception.

        When a circular dependency exists in the monorepo metadata, adding
        a new subproject should raise a CircularDependencyError.
        """
        import yaml

        from monorepo_builder.core.builder import MonorepoBuilder
        from monorepo_builder.core.exceptions import CircularDependencyError
        from monorepo_builder.core.models import SubprojectConfig
        from monorepo_builder.templates.generator import GenerationResult

        # lib-core already exists, we'll add app-main depending on lib-core
        # then try to add another project that creates a cycle

        mock_discovery = MagicMock()
        mock_template = MagicMock()
        mock_template.name = "simple-python-1"
        mock_discovery.discover_templates.return_value = [mock_template]

        def mock_generate(
            config: SubprojectConfig,
            monorepo_path: Path,
            overwrite: bool = False,
            accept_hooks: bool = True,
        ) -> GenerationResult:
            subproject_path = monorepo_path / config.path
            subproject_path.mkdir(parents=True, exist_ok=True)
            (subproject_path / "justfile").write_text(
                "# Subproject\nsetup:\n    @echo setup"
            )
            return GenerationResult(
                success=True,
                output_path=subproject_path,
                template_name=config.template,
            )

        mock_generator = MagicMock()
        mock_generator.generate_subproject.side_effect = mock_generate

        builder = MonorepoBuilder(
            discovery=mock_discovery,
            generator=mock_generator,
        )

        # First add app-main depending on lib-core (should succeed)
        app_main = SubprojectConfig(
            name="app-main",
            template="simple-python-1",
            path=Path("app-main"),
            dependencies=["lib-core"],
        )

        result1 = builder.add_subproject(
            existing_monorepo,
            app_main,
        )
        assert result1.success

        # Now update lib-core to depend on app-main (creating a cycle)
        # This would be done by modifying metadata directly
        with open(existing_monorepo / ".monorepo.yaml") as f:
            metadata = yaml.safe_load(f)

        metadata["projects"]["lib-core"]["dependencies"] = ["app-main"]

        with open(existing_monorepo / ".monorepo.yaml", "w") as f:
            yaml.dump(metadata, f)

        # Try to add another project - the builder should detect the existing cycle
        # when building the dependency graph for README generation
        new_project = SubprojectConfig(
            name="utils",
            template="simple-python-1",
            path=Path("utils"),
            dependencies=[],
        )

        # This should raise CircularDependencyError due to the existing cycle
        with pytest.raises(CircularDependencyError) as exc_info:
            builder.add_subproject(
                existing_monorepo,
                new_project,
            )

        # Verify the error message mentions the cycle
        assert "lib-core" in str(exc_info.value)
        assert "app-main" in str(exc_info.value)
