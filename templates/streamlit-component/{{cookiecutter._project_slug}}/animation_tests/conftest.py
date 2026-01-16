"""Pytest fixtures for animation tests."""

from __future__ import annotations

from pathlib import Path

import pytest

# Import shared fixtures - pytest will auto-discover them
from e2e_playwright.shared import animation_page, streamlit_app  # noqa: F401

# Animation test specific paths
FRAMES_DIR = Path(__file__).parent / "frames"
REPORTS_DIR = Path(__file__).parent / "reports"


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
