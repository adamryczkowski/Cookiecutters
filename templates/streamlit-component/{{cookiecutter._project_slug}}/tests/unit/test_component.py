"""Unit tests for the CounterButton component."""

from __future__ import annotations

from {{ cookiecutter.package_name }} import counter_button


def test_counter_button_import() -> None:
    """Test that counter_button can be imported."""
    assert callable(counter_button)


def test_module_version() -> None:
    """Test that the module has a version."""
    from {{ cookiecutter.package_name }} import __version__

    assert __version__ is not None
    assert isinstance(__version__, str)
