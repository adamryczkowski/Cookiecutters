"""Shared utilities for E2E tests.

This package provides reusable components for Streamlit component testing:

- StreamlitRunner: Context manager for running Streamlit apps during tests
- Shared fixtures: Common pytest fixtures for E2E, visual, and animation tests
"""

from e2e_playwright.shared.fixtures import (
    EXAMPLE_APP,
    PROJECT_ROOT,
    animation_page,
    app_page,
    navigate_to_app,
    streamlit_app,
    visual_page,
)
from e2e_playwright.shared.streamlit_runner import StreamlitRunner

__all__ = [
    "EXAMPLE_APP",
    "PROJECT_ROOT",
    "StreamlitRunner",
    "animation_page",
    "app_page",
    "navigate_to_app",
    "streamlit_app",
    "visual_page",
]
