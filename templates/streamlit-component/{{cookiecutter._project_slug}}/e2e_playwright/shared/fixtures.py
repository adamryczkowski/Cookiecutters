"""Shared pytest fixtures for Streamlit component testing.

This module provides common fixtures used across E2E, visual, and animation tests.
Import these fixtures in your conftest.py to avoid duplication.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from .streamlit_runner import StreamlitRunner

if TYPE_CHECKING:
    from collections.abc import Generator

    from playwright.sync_api import Page

# Project paths - these are relative to the project root
PROJECT_ROOT = Path(__file__).parent.parent.parent
EXAMPLE_APP = PROJECT_ROOT / "example_app" / "app.py"


@pytest.fixture(scope="module")
def streamlit_app() -> "Generator[StreamlitRunner, None, None]":
    """Start the Streamlit example app for the test module.

    This fixture starts the Streamlit server once per test module and
    keeps it running until all tests in the module complete.

    Yields
    ------
    StreamlitRunner
        The running Streamlit server instance with server_url property.
    """
    with StreamlitRunner(EXAMPLE_APP) as runner:
        yield runner


def navigate_to_app(
    page: "Page",
    server_url: str,
    *,
    viewport_width: int = 1280,
    viewport_height: int = 720,
    wait_for_network_idle: bool = False,
    extra_wait_ms: int = 500,
) -> "Page":
    """Navigate to the Streamlit app and wait for it to load.

    This is a helper function that can be used to create custom page fixtures
    with different configurations.

    Parameters
    ----------
    page
        The Playwright page object.
    server_url
        The URL of the Streamlit server.
    viewport_width
        Width of the browser viewport.
    viewport_height
        Height of the browser viewport.
    wait_for_network_idle
        If True, wait for network to be idle (useful for visual tests).
    extra_wait_ms
        Additional wait time in milliseconds after the app loads.

    Returns
    -------
    Page
        The configured page object.
    """
    page.set_viewport_size({"width": viewport_width, "height": viewport_height})
    page.goto(server_url)
    page.wait_for_selector('[data-testid="stAppViewContainer"]', timeout=10000)

    if wait_for_network_idle:
        page.wait_for_load_state("networkidle")

    page.wait_for_timeout(extra_wait_ms)
    return page


@pytest.fixture
def app_page(page: "Page", streamlit_app: StreamlitRunner) -> "Page":
    """Navigate to the Streamlit app and wait for it to load.

    This is the standard page fixture for E2E tests. It uses default
    viewport size and minimal wait times for faster test execution.
    """
    return navigate_to_app(
        page,
        streamlit_app.server_url,
        wait_for_network_idle=False,
        extra_wait_ms=500,
    )


@pytest.fixture
def visual_page(page: "Page", streamlit_app: StreamlitRunner) -> "Page":
    """Navigate to the Streamlit app with settings optimized for visual tests.

    This fixture waits for network idle and uses longer wait times to ensure
    fonts and images are fully loaded for consistent screenshots.
    """
    return navigate_to_app(
        page,
        streamlit_app.server_url,
        wait_for_network_idle=True,
        extra_wait_ms=1000,
    )


@pytest.fixture
def animation_page(page: "Page", streamlit_app: StreamlitRunner) -> "Page":
    """Navigate to the Streamlit app with settings optimized for animation tests.

    This fixture waits for network idle to ensure all resources are loaded
    before animation testing begins.
    """
    return navigate_to_app(
        page,
        streamlit_app.server_url,
        wait_for_network_idle=True,
        extra_wait_ms=500,
    )
