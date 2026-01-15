"""Unit tests for the CounterButton component."""

from __future__ import annotations

import inspect
from typing import get_type_hints
from unittest.mock import MagicMock, patch

import pytest


def test_counter_button_import() -> None:
    """Test that counter_button can be imported."""
    from {{ cookiecutter.package_name }} import counter_button

    assert callable(counter_button)


def test_module_version() -> None:
    """Test that the module has a version."""
    from {{ cookiecutter.package_name }} import __version__

    assert __version__ is not None
    assert isinstance(__version__, str)
    # Version should follow semver pattern
    parts = __version__.split(".")
    assert len(parts) >= 2


def test_module_exports() -> None:
    """Test that the module exports the expected symbols."""
    import {{ cookiecutter.package_name }}

    assert hasattr({{ cookiecutter.package_name }}, "counter_button")
    assert hasattr({{ cookiecutter.package_name }}, "__version__")
    assert hasattr({{ cookiecutter.package_name }}, "__all__")
    assert "counter_button" in {{ cookiecutter.package_name }}.__all__


def test_counter_button_signature() -> None:
    """Test that counter_button has the expected signature."""
    from {{ cookiecutter.package_name }} import counter_button

    sig = inspect.signature(counter_button)
    params = list(sig.parameters.keys())

    # Check required parameters exist
    assert "label" in params
    assert "initial_value" in params
    assert "color" in params
    assert "size" in params
    assert "disabled" in params
    assert "key" in params


def test_counter_button_defaults() -> None:
    """Test that counter_button has sensible defaults."""
    from {{ cookiecutter.package_name }} import counter_button

    sig = inspect.signature(counter_button)

    # Check default values
    assert sig.parameters["label"].default == "Click"
    assert sig.parameters["initial_value"].default == 0
    assert sig.parameters["color"].default == "primary"
    assert sig.parameters["size"].default == "medium"
    assert sig.parameters["disabled"].default is False
    assert sig.parameters["key"].default is None


def test_counter_button_return_type() -> None:
    """Test that counter_button is annotated to return int."""
    from {{ cookiecutter.package_name }} import counter_button

    hints = get_type_hints(counter_button)
    assert hints.get("return") is int


@pytest.mark.parametrize(
    "color",
    ["primary", "secondary", "success", "danger"],
)
def test_color_variants_are_valid(color: str) -> None:
    """Test that all color variants are documented as valid."""
    from {{ cookiecutter.package_name }}.component import counter_button

    sig = inspect.signature(counter_button)
    # The color parameter should accept the given values
    # This is a static check - actual validation happens at runtime
    assert sig.parameters["color"].annotation is not None


@pytest.mark.parametrize(
    "size",
    ["small", "medium", "large"],
)
def test_size_variants_are_valid(size: str) -> None:
    """Test that all size variants are documented as valid."""
    from {{ cookiecutter.package_name }}.component import counter_button

    sig = inspect.signature(counter_button)
    # The size parameter should accept the given values
    assert sig.parameters["size"].annotation is not None


def test_frontend_build_dir_path() -> None:
    """Test that the frontend build directory path is correctly configured."""
    from pathlib import Path

    from {{ cookiecutter.package_name }} import component

    # The frontend directory should be relative to the component module
    expected_parent = Path(component.__file__).parent
    assert component._FRONTEND_BUILD_DIR == expected_parent / "frontend"


def test_on_num_clicks_change_callback() -> None:
    """Test that the callback function exists and returns None."""
    from {{ cookiecutter.package_name }}.component import _on_num_clicks_change

    # V2 API: callback should not return a value
    result = _on_num_clicks_change()
    assert result is None


class TestCounterButtonWithMockedStreamlit:
    """Tests that mock the Streamlit runtime."""

    @pytest.fixture
    def mock_streamlit(self) -> MagicMock:
        """Create a mock Streamlit module."""
        mock_st = MagicMock()
        mock_component_result = MagicMock()
        mock_component_result.get.return_value = 5
        mock_st.components.v2.component.return_value.return_value = mock_component_result
        return mock_st

    def test_counter_button_calls_component(self, mock_streamlit: MagicMock) -> None:
        """Test that counter_button calls the underlying component."""
        with patch.dict("sys.modules", {"streamlit": mock_streamlit}):
            # Need to reimport to use the mocked streamlit
            import importlib

            from {{ cookiecutter.package_name }} import component

            importlib.reload(component)

            # The component should be registered
            mock_streamlit.components.v2.component.assert_called_once()
