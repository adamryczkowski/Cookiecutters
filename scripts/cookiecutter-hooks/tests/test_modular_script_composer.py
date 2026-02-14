"""Tests for ModularScriptComposer."""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent

import pytest
from cookiecutter_hooks.modular_script_composer import ModularScriptComposer


@pytest.fixture
def templates_dir(tmp_path: Path) -> Path:
    """Create a minimal templates directory for testing."""
    spack_ensure = tmp_path / "spack-ensure"
    spack_ensure.mkdir()

    # Create base template
    base_template = spack_ensure / "base.sh.j2"
    base_template.write_text(
        dedent("""\
        #!/usr/bin/env bash
        # Base script for {{ project_name }}
        {% if toolchain.has_cpp %}
        # C++ toolchain enabled
        {% endif %}

        function log_info() {
            echo "[INFO] $*"
        }

        function find_spack() {
            command -v spack
        }
        """)
    )

    # Create python-validation module
    python_validation = spack_ensure / "python-validation.sh.j2"
    python_validation.write_text(
        dedent("""\
        # Python validation module
        PYTHON_VERSION="{{ cookiecutter._python_version }}"

        function validate_python_version() {
            local version="$1"
            log_info "Validating Python version: $version"
        }
        """)
    )

    # Create cpp-validation module
    cpp_validation = spack_ensure / "cpp-validation.sh.j2"
    cpp_validation.write_text(
        dedent("""\
        # C++ validation module
        GCC_VERSION="{{ cookiecutter._gcc_version }}"
        LLVM_VERSION="{{ cookiecutter._llvm_version }}"

        function validate_gcc_version() {
            local version="$1"
            log_info "Validating GCC version: $version"
        }

        function validate_llvm_version() {
            local version="$1"
            log_info "Validating LLVM version: $version"
        }
        """)
    )

    # Create main_fragments directory
    main_fragments = spack_ensure / "main_fragments"
    main_fragments.mkdir()

    # Create python validation fragment
    python_fragment = main_fragments / "python-validation.sh.j2"
    python_fragment.write_text(
        dedent("""\
        \t# Validate Python version
        \tif [[ -n "$PYTHON_VERSION" ]]; then
        \t\tvalidate_python_version "$PYTHON_VERSION"
        \tfi
        """)
    )

    # Create cpp validation fragment
    cpp_fragment = main_fragments / "cpp-validation.sh.j2"
    cpp_fragment.write_text(
        dedent("""\
        \t# Validate C++ compilers
        \tif [[ -n "$GCC_VERSION" ]]; then
        \t\tvalidate_gcc_version "$GCC_VERSION"
        \tfi
        \tif [[ -n "$LLVM_VERSION" ]]; then
        \t\tvalidate_llvm_version "$LLVM_VERSION"
        \tfi
        """)
    )

    # Create main skeleton
    main_skeleton = spack_ensure / "main_skeleton.sh.j2"
    main_skeleton.write_text(
        dedent("""\
        # Main entry point
        function main() {
        \tlocal spack_location
        {% for fragment in validation_fragments %}
        {{ fragment }}
        {% endfor %}
        \t# Find or install Spack
        \tspack_location=$(find_spack)
        }

        main "$@"
        """)
    )

    return tmp_path


@pytest.fixture
def composer(templates_dir: Path) -> ModularScriptComposer:
    """Create a composer with test templates."""
    return ModularScriptComposer(templates_dir=templates_dir)


class TestModularScriptComposerInit:
    """Tests for ModularScriptComposer initialization."""

    def test_init_with_custom_templates_dir(self, templates_dir: Path) -> None:
        """Test initialization with custom templates directory."""
        composer = ModularScriptComposer(templates_dir=templates_dir)
        assert composer._templates_dir == templates_dir

    def test_init_with_default_templates_dir(self) -> None:
        """Test initialization uses default templates directory."""
        composer = ModularScriptComposer()
        # The default should point to scripts/shared-templates relative to the module
        assert "shared-templates" in str(composer._templates_dir)

    def test_jinja_env_created(self, templates_dir: Path) -> None:
        """Test that Jinja2 environment is created."""
        composer = ModularScriptComposer(templates_dir=templates_dir)
        assert composer._env is not None
        assert composer._env.trim_blocks is True
        assert composer._env.lstrip_blocks is True


class TestComposeBaseOnly:
    """Tests for composing with no validation modules."""

    def test_compose_base_only(self, composer: ModularScriptComposer) -> None:
        """Test composing with no validation modules returns base + main."""
        context = {
            "project_name": "test-project",
            "toolchain": {"has_cpp": False},
        }

        result = composer.compose("spack-ensure", [], context)

        # Should contain base script content
        assert "#!/usr/bin/env bash" in result
        assert "Base script for test-project" in result
        assert "function log_info()" in result
        assert "function find_spack()" in result

        # Should contain main function
        assert "function main()" in result
        assert 'main "$@"' in result

        # Should NOT contain validation modules
        assert "PYTHON_VERSION" not in result
        assert "GCC_VERSION" not in result
        assert "validate_python_version" not in result

    def test_compose_base_only_with_cpp_toolchain(self, composer: ModularScriptComposer) -> None:
        """Test base template with C++ toolchain enabled."""
        context = {
            "project_name": "cpp-project",
            "toolchain": {"has_cpp": True},
        }

        result = composer.compose("spack-ensure", [], context)

        assert "C++ toolchain enabled" in result


class TestComposePythonValidation:
    """Tests for composing with Python validation module."""

    def test_compose_with_python_validation(self, composer: ModularScriptComposer) -> None:
        """Test composing with Python validation module."""
        context = {
            "project_name": "python-project",
            "toolchain": {"has_cpp": False},
            "cookiecutter": {"_python_version": "3.12"},
        }

        result = composer.compose("spack-ensure", ["python-validation"], context)

        # Should contain base
        assert "#!/usr/bin/env bash" in result
        assert "function log_info()" in result

        # Should contain Python validation
        assert 'PYTHON_VERSION="3.12"' in result
        assert "function validate_python_version()" in result

        # Should contain Python validation in main
        assert "Validate Python version" in result
        assert 'validate_python_version "$PYTHON_VERSION"' in result

        # Should NOT contain C++ validation
        assert "GCC_VERSION" not in result
        assert "validate_gcc_version" not in result


class TestComposeCppValidation:
    """Tests for composing with C++ validation module."""

    def test_compose_with_cpp_validation(self, composer: ModularScriptComposer) -> None:
        """Test composing with C++ validation module."""
        context = {
            "project_name": "cpp-project",
            "toolchain": {"has_cpp": True},
            "cookiecutter": {
                "_gcc_version": "14.2.0",
                "_llvm_version": "18.1.0",
            },
        }

        result = composer.compose("spack-ensure", ["cpp-validation"], context)

        # Should contain base
        assert "#!/usr/bin/env bash" in result
        assert "C++ toolchain enabled" in result

        # Should contain C++ validation
        assert 'GCC_VERSION="14.2.0"' in result
        assert 'LLVM_VERSION="18.1.0"' in result
        assert "function validate_gcc_version()" in result
        assert "function validate_llvm_version()" in result

        # Should contain C++ validation in main
        assert "Validate C++ compilers" in result
        assert 'validate_gcc_version "$GCC_VERSION"' in result
        assert 'validate_llvm_version "$LLVM_VERSION"' in result

        # Should NOT contain Python validation
        assert "PYTHON_VERSION" not in result
        assert "validate_python_version" not in result


class TestComposeBothValidations:
    """Tests for composing with both Python and C++ validation modules."""

    def test_compose_with_both_validations(self, composer: ModularScriptComposer) -> None:
        """Test composing with both Python and C++ validation modules."""
        context = {
            "project_name": "nanobind-project",
            "toolchain": {"has_cpp": True},
            "cookiecutter": {
                "_python_version": "3.12",
                "_gcc_version": "14.2.0",
                "_llvm_version": "18.1.0",
            },
        }

        result = composer.compose("spack-ensure", ["python-validation", "cpp-validation"], context)

        # Should contain base
        assert "#!/usr/bin/env bash" in result
        assert "C++ toolchain enabled" in result

        # Should contain Python validation
        assert 'PYTHON_VERSION="3.12"' in result
        assert "function validate_python_version()" in result

        # Should contain C++ validation
        assert 'GCC_VERSION="14.2.0"' in result
        assert 'LLVM_VERSION="18.1.0"' in result
        assert "function validate_gcc_version()" in result

        # Should contain both validations in main
        assert "Validate Python version" in result
        assert "Validate C++ compilers" in result

    def test_compose_order_is_deterministic(self, composer: ModularScriptComposer) -> None:
        """Test that module order is deterministic regardless of input order."""
        context = {
            "project_name": "test",
            "toolchain": {"has_cpp": True},
            "cookiecutter": {
                "_python_version": "3.12",
                "_gcc_version": "14.2.0",
                "_llvm_version": "18.1.0",
            },
        }

        # Pass modules in reverse order
        result1 = composer.compose("spack-ensure", ["cpp-validation", "python-validation"], context)

        # Pass modules in correct order
        result2 = composer.compose("spack-ensure", ["python-validation", "cpp-validation"], context)

        # Results should be identical
        assert result1 == result2

        # Python validation should come before C++ validation
        python_pos = result1.find("PYTHON_VERSION")
        gcc_pos = result1.find("GCC_VERSION")
        assert python_pos < gcc_pos


class TestErrorHandling:
    """Tests for error handling."""

    def test_unknown_validation_module_raises_error(self, composer: ModularScriptComposer) -> None:
        """Test that unknown validation module raises ValueError."""
        context = {"project_name": "test", "toolchain": {"has_cpp": False}}

        with pytest.raises(ValueError, match="Unknown validation module"):
            composer.compose("spack-ensure", ["unknown-validation"], context)

    def test_base_in_validation_modules_raises_error(self, composer: ModularScriptComposer) -> None:
        """Test that 'base' in validation_modules raises ValueError."""
        context = {"project_name": "test", "toolchain": {"has_cpp": False}}

        with pytest.raises(ValueError, match="'base' should not be in"):
            composer.compose("spack-ensure", ["base"], context)

    def test_missing_template_raises_error(self, composer: ModularScriptComposer) -> None:
        """Test that missing template raises ValueError."""
        context = {"project_name": "test", "toolchain": {"has_cpp": False}}

        with pytest.raises(ValueError, match="Template not found"):
            composer.compose("nonexistent-script", [], context)


class TestGetAvailableModules:
    """Tests for get_available_modules method."""

    def test_get_available_modules(self, composer: ModularScriptComposer) -> None:
        """Test getting available validation modules."""
        modules = composer.get_available_modules("spack-ensure")

        assert "python-validation" in modules
        assert "cpp-validation" in modules
        assert len(modules) == 2

    def test_get_available_modules_nonexistent_script(
        self, composer: ModularScriptComposer
    ) -> None:
        """Test getting modules for nonexistent script returns empty list."""
        modules = composer.get_available_modules("nonexistent")

        assert modules == []


class TestComposeSpackEnsure:
    """Tests for compose_spack_ensure convenience method."""

    def test_compose_spack_ensure_no_validation(self, composer: ModularScriptComposer) -> None:
        """Test compose_spack_ensure with no validation."""
        context = {
            "project_name": "test",
            "toolchain": {"has_cpp": False},
        }

        result = composer.compose_spack_ensure([], context)

        assert "#!/usr/bin/env bash" in result
        assert "function main()" in result

    def test_compose_spack_ensure_with_python(self, composer: ModularScriptComposer) -> None:
        """Test compose_spack_ensure with Python validation."""
        context = {
            "project_name": "test",
            "toolchain": {"has_cpp": False},
            "cookiecutter": {"_python_version": "3.12"},
        }

        result = composer.compose_spack_ensure(["python-validation"], context)

        assert 'PYTHON_VERSION="3.12"' in result


class TestTemplateRendering:
    """Tests for template rendering with various context values."""

    def test_render_with_missing_context_key(self, composer: ModularScriptComposer) -> None:
        """Test rendering with missing context key raises error."""
        context = {
            "project_name": "test",
            # Missing 'toolchain' key
        }

        # Jinja2 will raise an error for missing key
        with pytest.raises(Exception):
            composer.compose("spack-ensure", [], context)

    def test_render_with_nested_context(self, composer: ModularScriptComposer) -> None:
        """Test rendering with nested context values."""
        context = {
            "project_name": "nested-test",
            "toolchain": {
                "has_cpp": True,
                "min_gcc_version": 14,
            },
            "cookiecutter": {
                "_python_version": "3.12",
                "_gcc_version": "14.2.0",
                "_llvm_version": "18.1.0",
            },
        }

        result = composer.compose("spack-ensure", ["python-validation", "cpp-validation"], context)

        assert "nested-test" in result
        assert "3.12" in result
        assert "14.2.0" in result


class TestIntegrationWithRealTemplates:
    """Integration tests using real templates from the repository."""

    @pytest.fixture
    def real_composer(self) -> ModularScriptComposer:
        """Create composer with real templates directory."""
        return ModularScriptComposer()

    def test_real_templates_exist(self, real_composer: ModularScriptComposer) -> None:
        """Test that real templates directory exists and has expected files."""
        templates_dir = real_composer._templates_dir
        spack_ensure_dir = templates_dir / "spack-ensure"

        # Skip if templates don't exist (e.g., in CI without full repo)
        if not spack_ensure_dir.exists():
            pytest.skip("Real templates not available")

        assert (spack_ensure_dir / "base.sh.j2").exists()
        assert (spack_ensure_dir / "python-validation.sh.j2").exists()
        assert (spack_ensure_dir / "cpp-validation.sh.j2").exists()
        assert (spack_ensure_dir / "main_skeleton.sh.j2").exists()
        assert (spack_ensure_dir / "main_fragments").is_dir()

    def test_compose_with_real_templates(self, real_composer: ModularScriptComposer) -> None:
        """Test composing with real templates."""
        templates_dir = real_composer._templates_dir
        spack_ensure_dir = templates_dir / "spack-ensure"

        if not spack_ensure_dir.exists():
            pytest.skip("Real templates not available")

        context = {
            "project_name": "integration-test",
            "toolchain": {
                "has_cpp": False,
                "min_python_version": "3.12",
            },
            "cookiecutter": {
                "_python_version": "3.12",
            },
        }

        result = real_composer.compose_spack_ensure(["python-validation"], context)

        # Verify key parts of the real template
        assert "#!/usr/bin/env bash" in result
        assert "spack-ensure" in result.lower() or "spack" in result.lower()
        assert "PYTHON_VERSION" in result
        assert "validate_python_version" in result
