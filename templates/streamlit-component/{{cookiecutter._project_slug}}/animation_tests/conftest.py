"""Pytest fixtures for animation tests."""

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
FRAMES_DIR = Path(__file__).parent / "frames"
REPORTS_DIR = Path(__file__).parent / "reports"


@pytest.fixture(scope="module")
def streamlit_app() -> "Generator[StreamlitRunner, None, None]":
    """Start the Streamlit example app for the test module."""
    with StreamlitRunner(EXAMPLE_APP) as runner:
        yield runner


@pytest.fixture
def animation_page(page: "Page", streamlit_app: StreamlitRunner) -> "Page":
    """Navigate to the Streamlit app for animation testing."""
    page.set_viewport_size({"width": 1280, "height": 720})
    page.goto(streamlit_app.server_url)
    page.wait_for_selector('[data-testid="stAppViewContainer"]', timeout=10000)
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(500)
    return page


@pytest.fixture
def frames_dir() -> Path:
    """Get the frames directory, creating it if needed."""
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    return FRAMES_DIR


@pytest.fixture
def reports_dir() -> Path:
    """Get the reports directory, creating it if needed."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    return REPORTS_DIR
