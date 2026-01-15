"""Pytest fixtures for E2E tests using Playwright."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from .shared.streamlit_runner import StreamlitRunner

if TYPE_CHECKING:
    from collections.abc import Generator

    from playwright.sync_api import Page

# Project paths
ROOT_DIR = Path(__file__).parent.parent
EXAMPLE_APP = ROOT_DIR / "example_app" / "app.py"


@pytest.fixture(scope="module")
def streamlit_app() -> "Generator[StreamlitRunner, None, None]":
    """Start the Streamlit example app for the test module."""
    with StreamlitRunner(EXAMPLE_APP) as runner:
        yield runner


@pytest.fixture
def app_page(page: "Page", streamlit_app: StreamlitRunner) -> "Page":
    """Navigate to the Streamlit app and wait for it to load."""
    page.goto(streamlit_app.server_url)
    # Wait for the app to finish loading (spinner disappears)
    page.wait_for_selector('[data-testid="stAppViewContainer"]', timeout=10000)
    # Give the component time to mount
    page.wait_for_timeout(500)
    return page


@pytest.fixture
def component_locator(app_page: "Page"):
    """Get a locator factory for CounterButton components.

    V2 components are not sandboxed in iframes, so we can locate them directly.
    """

    def _get_component(key: str | None = None):
        if key:
            return app_page.locator(f'[data-testid="counter-button-{key}"]')
        return app_page.locator('[data-testid="counter-button"]').first

    return _get_component
