"""Pytest fixtures for E2E tests using Playwright."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

# Import shared fixtures - pytest will auto-discover them
from e2e_playwright.shared import app_page as shared_app_page  # noqa: F401
from e2e_playwright.shared import streamlit_app  # noqa: F401

if TYPE_CHECKING:
    from playwright.sync_api import Page

# Re-export the shared fixture with the expected name for pytest discovery
app_page = shared_app_page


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
