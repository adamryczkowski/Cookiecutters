"""Pytest fixtures for visual regression tests."""

from __future__ import annotations

from pathlib import Path

import pytest

# Import shared fixtures - pytest will auto-discover them
from e2e_playwright.shared import streamlit_app, visual_page  # noqa: F401

# Visual test specific paths
BASELINES_DIR = Path(__file__).parent / "baselines"
SCREENSHOTS_DIR = Path(__file__).parent / "screenshots"


def pytest_addoption(parser: pytest.Parser) -> None:
    """Add custom command line options."""
    parser.addoption(
        "--update-baselines",
        action="store_true",
        default=False,
        help="Update visual test baselines instead of comparing",
    )


@pytest.fixture
def update_baselines(request: pytest.FixtureRequest) -> bool:
    """Check if baselines should be updated."""
    return bool(request.config.getoption("--update-baselines"))


@pytest.fixture
def baselines_dir() -> Path:
    """Get the baselines directory, creating it if needed."""
    BASELINES_DIR.mkdir(parents=True, exist_ok=True)
    return BASELINES_DIR


@pytest.fixture
def screenshots_dir() -> Path:
    """Get the screenshots directory, creating it if needed."""
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    return SCREENSHOTS_DIR
