"""Pytest fixtures for visual regression tests."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from e2e_playwright.shared.streamlit_runner import StreamlitRunner

if TYPE_CHECKING:
    from collections.abc import Generator

    from playwright.sync_api import Page

# Project paths
ROOT_DIR = Path(__file__).parent.parent
EXAMPLE_APP = ROOT_DIR / "example_app" / "app.py"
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


@pytest.fixture(scope="module")
def streamlit_app() -> "Generator[StreamlitRunner, None, None]":
    """Start the Streamlit example app for the test module."""
    with StreamlitRunner(EXAMPLE_APP) as runner:
        yield runner


@pytest.fixture
def visual_page(page: "Page", streamlit_app: StreamlitRunner) -> "Page":
    """Navigate to the Streamlit app with consistent viewport for visual tests."""
    # Set consistent viewport size for reproducible screenshots
    page.set_viewport_size({"width": 1280, "height": 720})
    page.goto(streamlit_app.server_url)
    # Wait for the app to finish loading
    page.wait_for_selector('[data-testid="stAppViewContainer"]', timeout=10000)
    # Wait for fonts and images to load
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)
    return page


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
